"""Deterministic mock multi-agent run used to exercise the C/S event protocol.

This is NOT the real LLM orchestration yet. It emits the same event sequence a
future LangGraph Supervisor -> Workers -> Reviewer -> Aggregator will emit, so
the Qt client and the API can be built and tested against a stable contract.
"""

from __future__ import annotations

import asyncio

from workbench.server.protocol import (
    AgentOutputPayload,
    AgentStartedPayload,
    AggregationCompletedPayload,
    BasePayload,
    EventType,
    PlanCreatedPayload,
    ReviewResultPayload,
    RunCompletedPayload,
    RunFailedPayload,
    RunStartedPayload,
    RunStatus,
    SubTask,
)
from workbench.server.store import EventStore

FINAL_SUMMARY = (
    "SodiumTrike-Demo 当前处于联调阶段：嵌入式 CAN 报文周期采集 Demo、上位机 Modbus TCP "
    "模拟器连通、App 任务列表接口 Mock 已完成；当前阻塞为“上位机偶发读取超时（模拟场景）”和"
    "“子对话交接缺少统一摘要，上下文压缩后细节易丢失”；下一步先落盘交接摘要并补充请求耗时/异常类型日志；"
    "待确认“偶发超时与网络抖动的关联尚不清楚”。"
)
ARTIFACT = "runtime/outbox/handoff-sodiumtrike.md"


def build_mock_events(project_name: str, task: str) -> list[tuple[EventType, BasePayload]]:
    """Return the scripted event sequence for one mock run."""
    return [
        (
            EventType.RUN_STARTED,
            RunStartedPayload(project_name=project_name, task=task),
        ),
        (
            EventType.PLAN_CREATED,
            PlanCreatedPayload(
                objective="查询项目状态，拆分子任务并自动审核，最后汇总交接摘要。",
                tasks=[
                    SubTask(
                        task_id="task-1",
                        title="梳理嵌入式线状态",
                        agent="worker-a",
                    ),
                    SubTask(
                        task_id="task-2",
                        title="梳理上位机与 App 线状态",
                        agent="worker-b",
                    ),
                    SubTask(
                        task_id="task-3",
                        title="生成并核对交接摘要",
                        agent="worker-a",
                        depends_on=["task-1", "task-2"],
                    ),
                ],
            ),
        ),
        (
            EventType.AGENT_STARTED,
            AgentStartedPayload(
                task_id="task-1", agent="worker-a", attempt=1, note="Supervisor 自动派发"
            ),
        ),
        (
            EventType.AGENT_STARTED,
            AgentStartedPayload(
                task_id="task-2", agent="worker-b", attempt=1, note="Supervisor 自动派发（与 task-1 并行）"
            ),
        ),
        (
            EventType.AGENT_OUTPUT,
            AgentOutputPayload(
                task_id="task-1",
                agent="worker-a",
                attempt=1,
                summary="嵌入式线：CAN 报文周期采集 Demo 已完成；暂未发现独立阻塞。",
            ),
        ),
        (
            EventType.AGENT_OUTPUT,
            AgentOutputPayload(
                task_id="task-2",
                agent="worker-b",
                attempt=1,
                summary="上位机 Modbus TCP 模拟器连通但偶发读取超时（模拟场景）；App 任务列表接口 Mock 已完成。",
            ),
        ),
        (
            EventType.REVIEW_RESULT,
            ReviewResultPayload(
                task_id="task-1",
                reviewer="reviewer-auto",
                decision="pass",
                score=0.92,
                issues=[],
                required_changes=[],
            ),
        ),
        (
            EventType.REVIEW_RESULT,
            ReviewResultPayload(
                task_id="task-2",
                reviewer="reviewer-auto",
                decision="revise",
                score=0.68,
                issues=["遗漏了“子对话交接缺少统一摘要”的阻塞项"],
                required_changes=["补充阻塞项：子对话交接缺少统一摘要，上下文压缩后细节易丢失"],
            ),
        ),
        (
            EventType.AGENT_STARTED,
            AgentStartedPayload(
                task_id="task-2", agent="worker-b", attempt=2, note="根据自动审核意见修订"
            ),
        ),
        (
            EventType.AGENT_OUTPUT,
            AgentOutputPayload(
                task_id="task-2",
                agent="worker-b",
                attempt=2,
                summary="已补充阻塞项：上位机偶发读取超时（模拟场景）；子对话交接缺少统一摘要，上下文压缩后细节易丢失。",
            ),
        ),
        (
            EventType.REVIEW_RESULT,
            ReviewResultPayload(
                task_id="task-2",
                reviewer="reviewer-auto",
                decision="pass",
                score=0.90,
                issues=[],
                required_changes=[],
            ),
        ),
        (
            EventType.AGENT_STARTED,
            AgentStartedPayload(
                task_id="task-3", agent="worker-a", attempt=1, note="依赖任务已通过审核"
            ),
        ),
        (
            EventType.AGENT_OUTPUT,
            AgentOutputPayload(
                task_id="task-3",
                agent="worker-a",
                attempt=1,
                summary="汇总两条线状态并生成交接摘要草稿；所有事实均来自前序任务输出，没有额外推测。",
            ),
        ),
        (
            EventType.REVIEW_RESULT,
            ReviewResultPayload(
                task_id="task-3",
                reviewer="reviewer-auto",
                decision="pass",
                score=0.96,
                issues=[],
                required_changes=[],
            ),
        ),
        (
            EventType.AGGREGATION_COMPLETED,
            AggregationCompletedPayload(
                summary=FINAL_SUMMARY,
                accepted_task_ids=["task-1", "task-2", "task-3"],
                artifacts=[ARTIFACT],
            ),
        ),
        (
            EventType.RUN_COMPLETED,
            RunCompletedPayload(
                summary=FINAL_SUMMARY,
                tasks_total=3,
                attempts_total=4,
                revisions=1,
                artifacts=[ARTIFACT],
            ),
        ),
    ]


async def play_mock_run(
    store: EventStore,
    run_id: str,
    project_name: str,
    task: str,
    delay: float = 0.45,
) -> None:
    """Emit the scripted events with a small delay, then mark the run complete."""
    try:
        events = build_mock_events(project_name, task)
        for index, (event_type, payload) in enumerate(events):
            store.append_event(run_id, event_type, payload)
            # Do not delay after the final event: set COMPLETED immediately so
            # clients that refresh on run.completed see the terminal status.
            if delay > 0 and index < len(events) - 1:
                await asyncio.sleep(delay)
        store.set_status(run_id, RunStatus.COMPLETED)
    except Exception as exc:  # keep the run observable even if mock emission fails
        try:
            store.append_event(
                run_id,
                EventType.RUN_FAILED,
                RunFailedPayload(error=f"{type(exc).__name__}: {exc}"),
            )
        finally:
            store.set_status(run_id, RunStatus.FAILED)
