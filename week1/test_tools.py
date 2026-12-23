"""Offline tests for Day 3 tool handlers and safety boundaries."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from demo_tools import build_tool_definitions, execute_tool
from project_state import ProjectState


def args_json(**kwargs) -> str:
    return json.dumps(kwargs, ensure_ascii=False)


class DemoToolsTests(unittest.TestCase):
    def test_tool_definitions_contain_two_tools(self) -> None:
        names = [tool["function"]["name"] for tool in build_tool_definitions()]
        self.assertEqual(names, ["get_project_status", "write_project_note"])

    def test_get_project_status_returns_valid_state(self) -> None:
        payload = json.loads(
            execute_tool("get_project_status", args_json(project_name="SodiumTrike-Demo"))
        )
        self.assertTrue(payload["ok"])
        state = ProjectState.model_validate(payload["project"])
        self.assertEqual(state.phase, "联调")
        self.assertIn("上位机偶发读取超时（模拟场景）", state.blockers)

    def test_unknown_project_returns_error(self) -> None:
        payload = json.loads(
            execute_tool("get_project_status", args_json(project_name="No-Such-Project"))
        )
        self.assertFalse(payload["ok"])
        self.assertIn("未找到项目", payload["error"])

    def test_unknown_tool_returns_error(self) -> None:
        payload = json.loads(execute_tool("delete_everything", "{}"))
        self.assertFalse(payload["ok"])
        self.assertIn("未知工具", payload["error"])

    def test_invalid_arguments_are_rejected(self) -> None:
        cases = [
            ("get_project_status", "{}"),
            ("get_project_status", '{"project_name": "SodiumTrike-Demo", "extra": 1}'),
            ("get_project_status", "not-json"),
        ]
        for name, raw_args in cases:
            with self.subTest(name=name, raw_args=raw_args):
                payload = json.loads(execute_tool(name, raw_args))
                self.assertFalse(payload["ok"])
                self.assertIn("error", payload)

    def test_write_note_inside_outbox(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw_args = args_json(
                filename="handoff-sodiumtrike.md",
                content="# SodiumTrike-Demo 子对话交接摘要\n- 当前阶段：联调",
            )
            payload = json.loads(
                execute_tool("write_project_note", raw_args, outbox_dir=Path(tmp))
            )
            self.assertTrue(payload["ok"])
            target = Path(tmp) / "handoff-sodiumtrike.md"
            self.assertEqual(
                target.read_text(encoding="utf-8"),
                "# SodiumTrike-Demo 子对话交接摘要\n- 当前阶段：联调",
            )

    def test_write_note_rejects_path_traversal_and_bad_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for filename in ("../evil.md", "sub/evil.md", "/tmp/evil.md", "evil.txt"):
                with self.subTest(filename=filename):
                    raw_args = args_json(filename=filename, content="x")
                    payload = json.loads(
                        execute_tool("write_project_note", raw_args, outbox_dir=Path(tmp))
                    )
                    self.assertFalse(payload["ok"])
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_write_note_rejects_empty_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw_args = args_json(filename="next.md", content="   ")
            payload = json.loads(
                execute_tool("write_project_note", raw_args, outbox_dir=Path(tmp))
            )
            self.assertFalse(payload["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
