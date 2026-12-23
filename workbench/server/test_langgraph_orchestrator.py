"""Offline tests for the M2 LangGraph orchestrator (deterministic fake runtime)."""

from __future__ import annotations

import asyncio
import tempfile
import threading
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from workbench.server.app import create_app
from workbench.server.langgraph_orchestrator import (
    AggregationResult,
    PlanResult,
    PlannedTask,
    ReviewDecision,
    WorkerOutput,
    run_langgraph,
)
from workbench.server.protocol import EventType, RunStatus
from workbench.server.store import EventStore


class FakeRuntime:
    """Deterministic stand-in for LangChainRuntime; task-2 needs one revision."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.active = 0
        self.max_active = 0
        self.work_calls: list[tuple[str, int]] = []
        self.review_calls: list[tuple[str, int, str]] = []
        self.seen_project_states: list[dict] = []
        self.aggregate_calls = 0

    def plan(self, project_name: str, project_state: dict, user_task: str) -> PlanResult:
        self.seen_project_states.append(project_state)
        return PlanResult(
            objective="查询项目状态并生成子对话交接摘要",
            tasks=[
                PlannedTask(
                    task_id="task-1",
                    title="梳理嵌入式线状态",
                    agent="worker-a",
                    instruction="依据项目状态梳理嵌入式线已完成和阻塞。",
                ),
                PlannedTask(
                    task_id="task-2",
                    title="梳理上位机与 App 线状态",
                    agent="worker-b",
                    instruction="依据项目状态梳理上位机与 App 的阻塞和待确认项。",
                ),
            ],
        )

    def work(self, project_name, project_state, user_task, subtask, attempt, feedback) -> WorkerOutput:
        with self._lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            self.work_calls.append((subtask["task_id"], attempt))
        time.sleep(0.05)
        with self._lock:
            self.active -= 1
        return WorkerOutput(
            summary=f"{subtask['task_id']} 第 {attempt} 次输出；收到反馈：{feedback or '无'}"
        )

    def review(self, project_name, project_state, subtask, result, attempt, max_attempts) -> ReviewDecision:
        self.review_calls.append((subtask["task_id"], attempt, result["summary"]))
        if subtask["task_id"] == "task-2" and attempt == 1:
            return ReviewDecision(
                decision="revise",
                score=0.65,
                issues=["遗漏“子对话交接缺少统一摘要”的阻塞"],
                required_changes=["补充阻塞项：子对话交接缺少统一摘要，上下文压缩后细节易丢失"],
            )
        return ReviewDecision(decision="pass", score=0.92)

    def aggregate(self, project_name, project_state, user_task, accepted_results) -> AggregationResult:
        self.aggregate_calls += 1
        parts = [f"{item['task_id']}={item['summary']}" for item in accepted_results]
        return AggregationResult(summary="汇总：" + "；".join(parts))


class RejectRuntime(FakeRuntime):
    def review(self, project_name, project_state, subtask, result, attempt, max_attempts) -> ReviewDecision:
        self.review_calls.append((subtask["task_id"], attempt, result["summary"]))
        if subtask["task_id"] == "task-1":
            return ReviewDecision(decision="reject", score=0.1, issues=["完全跑题"])
        return ReviewDecision(decision="pass", score=0.9)


class LangGraphOrchestratorTests(unittest.TestCase):
    def test_parallel_workers_review_revision_and_aggregation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = EventStore(Path(tmp) / "workbench.db")
            store.create_run("run-1", "SodiumTrike-Demo", "生成交接摘要")
            runtime = FakeRuntime()
            outbox = Path(tmp) / "outbox"

            result = asyncio.run(
                run_langgraph(
                    store,
                    "run-1",
                    "SodiumTrike-Demo",
                    "生成交接摘要",
                    runtime=runtime,
                    outbox_dir=outbox,
                )
            )

            self.assertFalse(result.get("error"))
            self.assertGreaterEqual(runtime.max_active, 2, "worker-a and worker-b should run in parallel")
            self.assertEqual(runtime.aggregate_calls, 1)
            self.assertTrue(runtime.seen_project_states)
            self.assertEqual(runtime.seen_project_states[0]["phase"], "联调")
            self.assertIn("上位机偶发读取超时（模拟场景）", runtime.seen_project_states[0]["blockers"])

            events = store.list_events("run-1")
            types = [event.type for event in events]
            self.assertEqual(types[0], EventType.RUN_STARTED)
            self.assertIn(EventType.PLAN_CREATED, types)
            self.assertIn(EventType.AGGREGATION_COMPLETED, types)
            self.assertEqual(types[-1], EventType.RUN_COMPLETED)

            review_pairs = sorted(
                (event.payload["task_id"], event.payload["decision"])
                for event in events
                if event.type == EventType.REVIEW_RESULT
            )
            self.assertEqual(
                review_pairs,
                [("task-1", "pass"), ("task-2", "pass"), ("task-2", "revise")],
            )

            task2_starts = [
                event for event in events
                if event.type == EventType.AGENT_STARTED and event.payload["task_id"] == "task-2"
            ]
            self.assertEqual([event.payload["attempt"] for event in task2_starts], [1, 2])

            completed = next(event for event in events if event.type == EventType.RUN_COMPLETED)
            self.assertEqual(completed.payload["tasks_total"], 2)
            self.assertEqual(completed.payload["attempts_total"], 3)
            self.assertEqual(completed.payload["revisions"], 1)
            aggregation = next(event for event in events if event.type == EventType.AGGREGATION_COMPLETED)
            self.assertEqual(sorted(aggregation.payload["accepted_task_ids"]), ["task-1", "task-2"])

            handoff = outbox / "handoff-sodiumtrike.md"
            self.assertEqual(
                handoff.read_text(encoding="utf-8").strip(),
                completed.payload["summary"].strip(),
            )
            self.assertTrue(completed.payload["summary"].startswith("汇总："))
            self.assertEqual(store.get_run("run-1").status, RunStatus.COMPLETED)

    def test_rejected_task_fails_run_and_skips_aggregation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = EventStore(Path(tmp) / "workbench.db")
            store.create_run("run-2", "SodiumTrike-Demo", "生成交接摘要")
            outbox = Path(tmp) / "outbox"

            result = asyncio.run(
                run_langgraph(
                    store,
                    "run-2",
                    "SodiumTrike-Demo",
                    "生成交接摘要",
                    runtime=RejectRuntime(),
                    outbox_dir=outbox,
                )
            )

            self.assertTrue(result.get("error"))
            events = store.list_events("run-2")
            types = [event.type for event in events]
            self.assertIn(EventType.RUN_FAILED, types)
            self.assertNotIn(EventType.AGGREGATION_COMPLETED, types)
            self.assertNotIn(EventType.RUN_COMPLETED, types)
            self.assertEqual(store.get_run("run-2").status, RunStatus.FAILED)
            self.assertFalse((outbox / "handoff-sodiumtrike.md").exists())

    def test_api_uses_langgraph_orchestrator(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outbox = Path(tmp) / "outbox"
            app = create_app(
                db_path=Path(tmp) / "api.db",
                orchestrator="langgraph",
                runtime=FakeRuntime(),
                outbox_dir=outbox,
            )
            with TestClient(app) as client:
                health = client.get("/api/health").json()
                self.assertEqual(health["mode"], "langgraph")

                project_response = client.get("/api/projects/SodiumTrike-Demo")
                self.assertEqual(project_response.status_code, 200)
                self.assertEqual(project_response.json()["project"]["phase"], "联调")
                self.assertEqual(client.get("/api/projects/No-Such-Project").status_code, 404)

                created = client.post(
                    "/api/runs",
                    json={"project_name": "SodiumTrike-Demo", "task": "生成交接摘要"},
                )
                self.assertEqual(created.status_code, 201)
                run_id = created.json()["run_id"]

                snapshot = None
                deadline = time.time() + 8
                while time.time() < deadline:
                    snapshot = client.get(f"/api/runs/{run_id}").json()
                    if snapshot["run"]["status"] == "completed":
                        break
                    time.sleep(0.05)

                self.assertIsNotNone(snapshot)
                self.assertEqual(snapshot["run"]["status"], "completed")
                types = [event["type"] for event in snapshot["events"]]
                self.assertIn("plan.created", types)
                self.assertIn("review.result", types)
                self.assertIn("aggregation.completed", types)
                self.assertEqual(types[-1], "run.completed")

                stream = client.get(f"/api/runs/{run_id}/events?after=0")
                self.assertEqual(stream.status_code, 200)
                self.assertIn("event: run.completed", stream.text)
                self.assertTrue((outbox / "handoff-sodiumtrike.md").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
