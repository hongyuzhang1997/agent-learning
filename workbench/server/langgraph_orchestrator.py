"""M2: real LangGraph multi-agent orchestrator.

Graph shape:

    START -> supervisor_plan
                 |  Send(worker-a / worker-b, 并行)
                 v
              worker (每个子任务一次，可并行)
                 v
              reviewer (自动审核)
                 |-- revise --> Send(worker, attempt+1)  (最多 MAX_ATTEMPTS 次)
                 |-- pass   --> aggregator -> END
                 `-- reject / 超限 --> fail_run -> END

Events emitted to EventStore use the SAME protocol as the M1 mock orchestrator,
so the FastAPI endpoints and Qt/C++ client stay unchanged.
"""

from __future__ import annotations

import json
import operator
import os
from pathlib import Path
from typing import Annotated, Any, Literal, Protocol, TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, ConfigDict, Field

from workbench.server.protocol import (
    AgentOutputPayload,
    AgentStartedPayload,
    AggregationCompletedPayload,
    EventType,
    PlanCreatedPayload,
    ReviewResultPayload,
    RunCompletedPayload,
    RunFailedPayload,
    RunStartedPayload,
    RunStatus,
    SubTask,
)
from workbench.server.project_store import ProjectStateStore
from workbench.server.store import EventStore
from workbench.server.tools import HANDOFF_FILENAME, get_project_status_tool, write_handoff_tool

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_OUTBOX_DIR = ROOT_DIR / "runtime" / "outbox"
MAX_ATTEMPTS = 2


# ---------------------------------------------------------------------------
# Structured outputs (validated by Pydantic / provider JSON Schema)
# ---------------------------------------------------------------------------


class PlannedTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    agent: Literal["worker-a", "worker-b"]
    instruction: str = Field(min_length=1)


class PlanResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective: str = Field(min_length=1)
    tasks: list[PlannedTask] = Field(min_length=1, max_length=4)


class WorkerOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)


class ReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["pass", "revise", "reject"]
    score: float = Field(ge=0, le=1)
    issues: list[str] = Field(default_factory=list)
    required_changes: list[str] = Field(default_factory=list)


class AggregationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)


# ---------------------------------------------------------------------------
# Runtime abstraction (real LLM or deterministic fake for tests)
# ---------------------------------------------------------------------------


class WorkbenchRuntime(Protocol):
    def plan(self, project_name: str, project_state: dict, user_task: str) -> PlanResult: ...

    def work(
        self,
        project_name: str,
        project_state: dict,
        user_task: str,
        subtask: dict,
        attempt: int,
        feedback: str,
    ) -> WorkerOutput: ...

    def review(
        self,
        project_name: str,
        project_state: dict,
        subtask: dict,
        result: dict,
        attempt: int,
        max_attempts: int,
    ) -> ReviewDecision: ...

    def aggregate(
        self,
        project_name: str,
        project_state: dict,
        user_task: str,
        accepted_results: list[dict],
    ) -> AggregationResult: ...


def _project_json(project_state: dict) -> str:
    return json.dumps(project_state, ensure_ascii=False, indent=2)


class LangChainRuntime:
    """Real runtime backed by ChatOpenAI (OpenAI-compatible Ark endpoint)."""

    def __init__(self, llm: ChatOpenAI) -> None:
        self._plan_llm = llm.with_structured_output(PlanResult)
        self._work_llm = llm.with_structured_output(WorkerOutput)
        self._review_llm = llm.with_structured_output(ReviewDecision)
        self._aggregate_llm = llm.with_structured_output(AggregationResult)

    @classmethod
    def from_env(cls) -> "LangChainRuntime":
        load_dotenv(ROOT_DIR / ".env")
        api_key = os.getenv("LLM_API_KEY", "").strip()
        base_url = os.getenv("LLM_BASE_URL", "").strip()
        model = os.getenv("LLM_MODEL", "").strip()
        missing = [name for name, value in (("LLM_API_KEY", api_key), ("LLM_BASE_URL", base_url), ("LLM_MODEL", model)) if not value]
        if missing:
            raise RuntimeError("缺少 .env 配置：" + ", ".join(missing))
        # Multi-agent runs make several sequential LLM calls; use a separate
        # timeout so D3's short CLI timeout does not abort a revision call.
        timeout = float(os.getenv("WORKBENCH_LLM_TIMEOUT_SECONDS", "120") or 120)
        llm = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=1,
        )
        return cls(llm)

    def plan(self, project_name: str, project_state: dict, user_task: str) -> PlanResult:
        system = (
            "你是工业软件研发主脑（Supervisor）。请根据项目状态和用户任务，拆解出 2 到 3 个相互独立的子任务，"
            "分配给 worker-a 或 worker-b。不要创建相互依赖的任务。"
            "每个任务要有唯一的 task_id（如 task-1）、简短 title、agent 和给执行者的具体 instruction。"
            "只输出符合 schema 的结构化结果。"
        )
        human = (
            f"项目：{project_name}\n"
            f"用户任务：{user_task}\n\n"
            f"项目状态（只能依据其中的事实）：\n{_project_json(project_state)}"
        )
        return self._plan_llm.invoke([("system", system), ("human", human)])

    def work(
        self,
        project_name: str,
        project_state: dict,
        user_task: str,
        subtask: dict,
        attempt: int,
        feedback: str,
    ) -> WorkerOutput:
        system = (
            f"你是子 Agent {subtask.get('agent', 'worker')}。请根据项目状态完成分配到的子任务，用简洁中文输出结果。"
            "只使用项目状态中的事实，不要编造数据；信息不足时明确写“待确认”。"
            "只输出符合 schema 的结构化结果。"
        )
        human = (
            f"项目：{project_name}\n"
            f"总任务：{user_task}\n"
            f"你的子任务：{subtask.get('title', '')}\n"
            f"任务说明：{subtask.get('instruction', '')}\n"
            f"当前是第 {attempt} 次尝试。\n"
            f"上次审核反馈：{feedback or '无'}\n\n"
            f"项目状态（只能依据其中的事实）：\n{_project_json(project_state)}"
        )
        return self._work_llm.invoke([("system", system), ("human", human)])

    def review(
        self,
        project_name: str,
        project_state: dict,
        subtask: dict,
        result: dict,
        attempt: int,
        max_attempts: int,
    ) -> ReviewDecision:
        system = (
            "你是自动审核 Reviewer。判断子 Agent 的输出是否完成了子任务、是否忠于项目状态、是否结构清晰。"
            "判定规则："
            "pass = 完整且基于事实，可以直接进入汇总；"
            "revise = 有可修复的问题或遗漏，在 required_changes 中给出具体修改要求；"
            "reject = 输出为空、严重跑题或无法修复。"
            "只输出符合 schema 的结构化结果。"
        )
        human = (
            f"项目：{project_name}\n"
            f"子任务：{subtask.get('title', '')}\n"
            f"任务说明：{subtask.get('instruction', '')}\n"
            f"当前是第 {attempt}/{max_attempts} 次尝试；若已是最后一次且基本可用，请倾向 pass。\n\n"
            f"子 Agent 输出：\n{result.get('summary', '')}\n\n"
            f"项目状态（事实依据）：\n{_project_json(project_state)}"
        )
        return self._review_llm.invoke([("system", system), ("human", human)])

    def aggregate(
        self,
        project_name: str,
        project_state: dict,
        user_task: str,
        accepted_results: list[dict],
    ) -> AggregationResult:
        lines = [
            f"- {item['task_id']}《{item.get('title', '')}》：{item.get('summary', '')}"
            for item in accepted_results
        ]
        system = (
            "你是 Aggregator。把通过审核的子任务结果汇总成给下一个子对话的交接摘要。"
            "只使用给定的事实，不要编造；用简洁中文，包含：当前阶段、已完成、当前阻塞、下一步、待确认问题；"
            "若某项没有信息，写“无”。只输出符合 schema 的结构化结果。"
        )
        human = (
            f"项目：{project_name}\n"
            f"用户任务：{user_task}\n\n"
            f"通过的子任务结果：\n{chr(10).join(lines) if lines else '（无）'}\n\n"
            f"项目状态：\n{_project_json(project_state)}"
        )
        return self._aggregate_llm.invoke([("system", system), ("human", human)])


# ---------------------------------------------------------------------------
# LangGraph state
# ---------------------------------------------------------------------------


class WorkbenchState(TypedDict, total=False):
    project_name: str
    user_task: str
    plan: list[dict[str, Any]]
    wave: int
    results: Annotated[list[dict[str, Any]], operator.add]
    reviews: Annotated[list[dict[str, Any]], operator.add]
    accepted: list[dict[str, Any]]
    pending: list[dict[str, Any]]
    summary: str
    error: str


def build_workbench_graph(
    store: EventStore,
    run_id: str,
    runtime: WorkbenchRuntime,
    project_store: ProjectStateStore,
    *,
    max_attempts: int = MAX_ATTEMPTS,
    outbox_dir: Path | str | None = None,
):
    """Build and compile the real LangGraph multi-agent graph for one run."""
    outbox = Path(outbox_dir) if outbox_dir is not None else DEFAULT_OUTBOX_DIR

    def emit(event_type: EventType, payload: BaseModel) -> None:
        store.append_event(run_id, event_type, payload)

    # ---- Nodes -----------------------------------------------------------

    def supervisor_plan(state: WorkbenchState) -> dict[str, Any]:
        project_name = state["project_name"]
        user_task = state["user_task"]
        project_state = get_project_status_tool(project_store, project_name).model_dump(mode="json")

        plan = runtime.plan(project_name, project_state, user_task)
        tasks: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for index, item in enumerate(plan.tasks, start=1):
            task_id = item.task_id.strip()
            if not task_id or task_id in seen_ids:
                task_id = f"task-{index}"
            seen_ids.add(task_id)
            tasks.append(
                {
                    "task_id": task_id,
                    "title": item.title,
                    "agent": item.agent,
                    "instruction": item.instruction,
                }
            )

        emit(
            EventType.PLAN_CREATED,
            PlanCreatedPayload(
                objective=plan.objective,
                tasks=[
                    SubTask(
                        task_id=task["task_id"],
                        title=task["title"],
                        agent=task["agent"],
                        depends_on=[],
                    )
                    for task in tasks
                ],
            ),
        )
        return {"plan": tasks, "wave": 1, "pending": []}

    def route_after_plan(state: WorkbenchState):
        wave = int(state.get("wave", 1))
        return [
            Send(
                "worker",
                {
                    "project_name": state["project_name"],
                    "user_task": state["user_task"],
                    "subtask": task,
                    "attempt": 1,
                    "feedback": "",
                    "wave": wave,
                },
            )
            for task in state.get("plan", [])
        ]

    def worker(state: WorkbenchState) -> dict[str, Any]:
        subtask = state["subtask"]  # type: ignore[typeddict-item]
        attempt = int(state.get("attempt", 1))  # type: ignore[typeddict-item]
        wave = int(state.get("wave", 1))
        task_id = str(subtask["task_id"])
        agent = str(subtask["agent"])
        note = "根据自动审核意见修订" if attempt > 1 else "Supervisor 自动派发"
        emit(
            EventType.AGENT_STARTED,
            AgentStartedPayload(task_id=task_id, agent=agent, attempt=attempt, note=note),
        )

        project_state = get_project_status_tool(
            project_store, state["project_name"]
        ).model_dump(mode="json")
        output = runtime.work(
            state["project_name"],
            project_state,
            state["user_task"],
            subtask,
            attempt,
            state.get("feedback", ""),  # type: ignore[typeddict-item]
        )
        summary = output.summary.strip() or "（空输出）"
        emit(
            EventType.AGENT_OUTPUT,
            AgentOutputPayload(task_id=task_id, agent=agent, attempt=attempt, summary=summary),
        )
        return {
            "results": [
                {
                    "task_id": task_id,
                    "title": str(subtask.get("title", "")),
                    "instruction": str(subtask.get("instruction", "")),
                    "agent": agent,
                    "attempt": attempt,
                    "wave": wave,
                    "summary": summary,
                }
            ]
        }

    def route_worker_to_reviewer(state: WorkbenchState) -> str:
        return "reviewer"

    def reviewer(state: WorkbenchState) -> dict[str, Any]:
        wave = int(state.get("wave", 1))
        current_results = [item for item in state.get("results", []) if int(item.get("wave", 0)) == wave]
        if not current_results:
            return {"error": f"第 {wave} 轮没有收到任何子 Agent 输出", "pending": []}

        project_state = get_project_status_tool(
            project_store, state["project_name"]
        ).model_dump(mode="json")
        accepted = list(state.get("accepted", []))
        new_reviews: list[dict[str, Any]] = []
        pending: list[dict[str, Any]] = []
        errors: list[str] = []

        for result in current_results:
            task_id = str(result["task_id"])
            attempt = int(result.get("attempt", 1))
            subtask = {
                "task_id": task_id,
                "title": result.get("title", ""),
                "instruction": result.get("instruction", ""),
                "agent": result.get("agent", ""),
            }
            decision = runtime.review(
                state["project_name"],
                project_state,
                subtask,
                result,
                attempt,
                max_attempts,
            )
            review_payload = {
                "task_id": task_id,
                "attempt": attempt,
                "decision": decision.decision,
                "score": decision.score,
                "issues": list(decision.issues),
                "required_changes": list(decision.required_changes),
            }
            new_reviews.append(review_payload)
            emit(
                EventType.REVIEW_RESULT,
                ReviewResultPayload(
                    task_id=task_id,
                    reviewer="reviewer-auto",
                    decision=decision.decision,
                    score=decision.score,
                    issues=list(decision.issues),
                    required_changes=list(decision.required_changes),
                ),
            )

            if decision.decision == "pass":
                accepted.append({**result, "score": decision.score})
            elif decision.decision == "revise":
                if attempt < max_attempts:
                    feedback_parts = decision.required_changes or decision.issues
                    feedback = "；".join(feedback_parts) or "请根据审核意见完善输出。"
                    pending.append(
                        {
                            "subtask": subtask,
                            "attempt": attempt + 1,
                            "feedback": feedback,
                        }
                    )
                else:
                    errors.append(f"{task_id} 在 {attempt} 次尝试后仍需修订")
            else:
                errors.append(f"{task_id} 被自动审核拒绝")

        if errors:
            return {
                "reviews": new_reviews,
                "accepted": accepted,
                "pending": [],
                "error": "；".join(errors),
            }
        if pending:
            return {
                "reviews": new_reviews,
                "accepted": accepted,
                "pending": pending,
                "wave": wave + 1,
            }
        return {"reviews": new_reviews, "accepted": accepted, "pending": []}

    def route_after_review(state: WorkbenchState):
        if state.get("error"):
            return "fail_run"
        pending = state.get("pending") or []
        if not pending:
            return "aggregator"
        return [
            Send(
                "worker",
                {
                    "project_name": state["project_name"],
                    "user_task": state["user_task"],
                    "subtask": item["subtask"],
                    "attempt": item["attempt"],
                    "feedback": item["feedback"],
                    "wave": int(state.get("wave", 1)),
                },
            )
            for item in pending
        ]

    def aggregator(state: WorkbenchState) -> dict[str, Any]:
        accepted = state.get("accepted", [])
        project_state = get_project_status_tool(
            project_store, state["project_name"]
        ).model_dump(mode="json")
        result = runtime.aggregate(
            state["project_name"],
            project_state,
            state["user_task"],
            accepted,
        )
        summary = result.summary.strip()
        write_handoff_tool(summary, outbox)
        artifact = f"runtime/outbox/{HANDOFF_FILENAME}"

        emit(
            EventType.AGGREGATION_COMPLETED,
            AggregationCompletedPayload(
                summary=summary,
                accepted_task_ids=[str(item["task_id"]) for item in accepted],
                artifacts=[artifact],
            ),
        )
        reviews = state.get("reviews", [])
        revisions = sum(1 for item in reviews if item.get("decision") == "revise")
        emit(
            EventType.RUN_COMPLETED,
            RunCompletedPayload(
                summary=summary,
                tasks_total=len(state.get("plan", [])),
                attempts_total=len(state.get("results", [])),
                revisions=revisions,
                artifacts=[artifact],
            ),
        )
        return {"summary": summary}

    def fail_run(state: WorkbenchState) -> dict[str, Any]:
        error = state.get("error") or "运行失败"
        emit(EventType.RUN_FAILED, RunFailedPayload(error=error))
        return {"summary": error}

    # ---- Graph wiring ----------------------------------------------------

    graph = StateGraph(WorkbenchState)
    graph.add_node("supervisor_plan", supervisor_plan)
    graph.add_node("worker", worker)
    graph.add_node("reviewer", reviewer)
    graph.add_node("aggregator", aggregator)
    graph.add_node("fail_run", fail_run)

    graph.add_edge(START, "supervisor_plan")
    graph.add_conditional_edges("supervisor_plan", route_after_plan, ["worker"])
    graph.add_conditional_edges("worker", route_worker_to_reviewer, ["reviewer"])
    graph.add_conditional_edges("reviewer", route_after_review, ["worker", "aggregator", "fail_run"])
    graph.add_edge("aggregator", END)
    graph.add_edge("fail_run", END)
    return graph.compile()


async def run_langgraph(
    store: EventStore,
    run_id: str,
    project_name: str,
    user_task: str,
    *,
    runtime: WorkbenchRuntime | None = None,
    max_attempts: int = MAX_ATTEMPTS,
    outbox_dir: Path | str | None = None,
    project_store: ProjectStateStore | None = None,
) -> dict[str, Any]:
    """Run one M2 LangGraph execution and keep the EventStore status in sync."""
    if not user_task.strip():
        _fail(store, run_id, ValueError("task must not be empty"))
        return {"error": "task must not be empty"}

    try:
        runtime = runtime or LangChainRuntime.from_env()
    except Exception as exc:  # missing .env, bad config, etc.
        _fail(store, run_id, exc)
        return {"error": f"{type(exc).__name__}: {exc}"}

    try:
        if project_store is None:
            project_store = ProjectStateStore(store.db_path)
        get_project_status_tool(project_store, project_name)
        store.append_event(
            run_id,
            EventType.RUN_STARTED,
            RunStartedPayload(project_name=project_name, task=user_task),
        )
        graph = build_workbench_graph(
            store,
            run_id,
            runtime,
            project_store,
            max_attempts=max_attempts,
            outbox_dir=outbox_dir,
        )
        initial: WorkbenchState = {
            "project_name": project_name,
            "user_task": user_task,
            "plan": [],
            "wave": 1,
            "results": [],
            "reviews": [],
            "accepted": [],
            "pending": [],
            "summary": "",
            "error": "",
        }
        final_state = await graph.ainvoke(initial)
        if final_state.get("error"):
            store.set_status(run_id, RunStatus.FAILED)
        else:
            store.set_status(run_id, RunStatus.COMPLETED)
        return final_state
    except Exception as exc:
        _fail(store, run_id, exc)
        return {"error": f"{type(exc).__name__}: {exc}"}


def _fail(store: EventStore, run_id: str, exc: Exception) -> None:
    error = f"{type(exc).__name__}: {exc}"
    try:
        store.append_event(run_id, EventType.RUN_FAILED, RunFailedPayload(error=error))
    except Exception:
        pass
    finally:
        store.set_status(run_id, RunStatus.FAILED)
