"""Tests for ProjectState SQLite persistence and workbench tools."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from week1.project_state import ProjectState
from workbench.server.project_store import ProjectNotFoundError, ProjectStateStore
from workbench.server.tools import HANDOFF_FILENAME, get_project_status_tool, write_handoff_tool


class ProjectStateStoreTests(unittest.TestCase):
    def test_seed_from_fixture_and_persist_across_instances(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "workbench.db"
            store = ProjectStateStore(db)
            state = store.get("SodiumTrike-Demo")
            self.assertIsInstance(state, ProjectState)
            self.assertEqual(state.phase, "联调")
            self.assertIn("上位机偶发读取超时（模拟场景）", state.blockers)

            store.save(state.model_copy(update={"phase": "验收"}))
            reopened = ProjectStateStore(db)
            self.assertEqual(reopened.get("SodiumTrike-Demo").phase, "验收")
            self.assertEqual(len(reopened.list()), 1)

            via_tool = get_project_status_tool(reopened, "SodiumTrike-Demo")
            self.assertIsInstance(via_tool, ProjectState)
            self.assertEqual(via_tool.phase, "验收")

    def test_unknown_project_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ProjectStateStore(Path(tmp) / "workbench.db")
            with self.assertRaises(ProjectNotFoundError):
                store.get("Unknown-Project")

    def test_write_handoff_tool_stays_in_outbox_and_rejects_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outbox = Path(tmp) / "outbox"
            target = write_handoff_tool("交接摘要内容", outbox)
            self.assertEqual(target, (outbox / HANDOFF_FILENAME).resolve())
            self.assertEqual(target.read_text(encoding="utf-8"), "交接摘要内容\n")
            with self.assertRaises(ValueError):
                write_handoff_tool("   ", outbox)


if __name__ == "__main__":
    unittest.main(verbosity=2)
