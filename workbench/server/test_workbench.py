"""Offline tests for the workbench event protocol, store, and API."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from workbench.server.app import create_app
from workbench.server.mock_orchestrator import build_mock_events
from workbench.server.protocol import EventType, RunStatus, validate_payload
from workbench.server.store import EventStore


class MockScriptTests(unittest.TestCase):
    def test_script_covers_plan_parallel_workers_review_revise_and_aggregation(self) -> None:
        events = build_mock_events("SodiumTrike-Demo", "生成交接摘要")
        types = [event_type for event_type, _ in events]

        self.assertEqual(types[0], EventType.RUN_STARTED)
        self.assertEqual(types[-1], EventType.RUN_COMPLETED)
        self.assertIn(EventType.PLAN_CREATED, types)
        self.assertIn(EventType.REVIEW_RESULT, types)
        self.assertIn(EventType.AGGREGATION_COMPLETED, types)

        reviews = [payload for event_type, payload in events if event_type == EventType.REVIEW_RESULT]
        decisions = [getattr(review, "decision") for review in reviews]
        self.assertIn("revise", decisions)
        self.assertIn("pass", decisions)

        workers = [
            payload.agent
            for event_type, payload in events
            if event_type == EventType.AGENT_STARTED
        ]
        self.assertIn("worker-a", workers)
        self.assertIn("worker-b", workers)
        self.assertLess(
            types.index(EventType.AGGREGATION_COMPLETED),
            types.index(EventType.RUN_COMPLETED),
        )

        for event_type, payload in events:
            validate_payload(event_type, payload.model_dump(mode="json"))


class EventStoreTests(unittest.TestCase):
    def test_append_assigns_seq_and_replay_after_cursor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = EventStore(Path(tmp) / "workbench.db")
            store.create_run("run-1", "SodiumTrike-Demo", "生成交接摘要")
            script = build_mock_events("SodiumTrike-Demo", "生成交接摘要")

            first = store.append_event("run-1", *script[0])
            second = store.append_event("run-1", *script[1])
            self.assertEqual((first.seq, second.seq), (1, 2))

            all_events = store.list_events("run-1")
            self.assertEqual([event.seq for event in all_events], [1, 2])

            later = store.list_events("run-1", after_seq=1)
            self.assertEqual([event.seq for event in later], [2])

            run = store.get_run("run-1")
            self.assertIsNotNone(run)
            self.assertEqual(run.last_seq, 2)
            self.assertEqual(run.status, RunStatus.RUNNING)

            store.set_status("run-1", RunStatus.COMPLETED)
            self.assertEqual(store.get_run("run-1").status, RunStatus.COMPLETED)


class ApiTests(unittest.TestCase):
    def test_create_run_and_stream_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(db_path=Path(tmp) / "api.db", mock_delay=0.0, orchestrator="mock")
            with TestClient(app) as client:
                health = client.get("/api/health")
                self.assertEqual(health.status_code, 200)
                self.assertTrue(health.json()["ok"])

                created = client.post(
                    "/api/runs",
                    json={"project_name": "SodiumTrike-Demo", "task": "生成交接摘要"},
                )
                self.assertEqual(created.status_code, 201)
                run_id = created.json()["run_id"]

                snapshot = None
                deadline = time.time() + 5
                while time.time() < deadline:
                    snapshot = client.get(f"/api/runs/{run_id}").json()
                    if snapshot["run"]["status"] == "completed":
                        break
                    time.sleep(0.05)

                self.assertIsNotNone(snapshot)
                self.assertEqual(snapshot["run"]["status"], "completed")
                types = [event["type"] for event in snapshot["events"]]
                self.assertIn("review.result", types)
                self.assertIn("aggregation.completed", types)
                self.assertEqual(types[-1], "run.completed")
                self.assertEqual(snapshot["run"]["last_seq"], len(snapshot["events"]))

                stream = client.get(f"/api/runs/{run_id}/events?after=0")
                self.assertEqual(stream.status_code, 200)
                self.assertIn("text/event-stream", stream.headers["content-type"])
                self.assertIn("event: run.completed", stream.text)
                self.assertIn("id: 1\n", stream.text)

                tail = client.get(f"/api/runs/{run_id}/events?after=10")
                self.assertEqual(tail.status_code, 200)
                self.assertNotIn("id: 1\n", tail.text)
                self.assertIn("event: run.completed", tail.text)

                self.assertEqual(client.get("/api/runs/does-not-exist").status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
