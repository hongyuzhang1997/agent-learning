"""Offline validation tests for the Day 2 ProjectState contract."""

from __future__ import annotations

import json
import unittest

from pydantic import ValidationError

from project_state import parse_project_state

VALID_PAYLOAD = {
    "project_name": "Demo-Gateway",
    "phase": "联调",
    "completed": ["Modbus TCP 周期读取", "断线重连"],
    "blockers": ["偶发读取超时"],
    "next_steps": ["补充请求耗时和异常类型日志"],
    "open_questions": ["超时发生频率"],
}


def as_json(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


class ProjectStateTests(unittest.TestCase):
    def test_valid_payload_is_parsed(self) -> None:
        state = parse_project_state(as_json(VALID_PAYLOAD))
        self.assertEqual(state.project_name, "Demo-Gateway")
        self.assertEqual(state.phase, "联调")
        self.assertEqual(state.completed, ["Modbus TCP 周期读取", "断线重连"])

    def test_unknown_field_is_rejected(self) -> None:
        payload = {**VALID_PAYLOAD, "risk_level": "高"}
        with self.assertRaises(ValidationError):
            parse_project_state(as_json(payload))

    def test_missing_field_is_rejected(self) -> None:
        payload = dict(VALID_PAYLOAD)
        payload.pop("blockers")
        with self.assertRaises(ValidationError):
            parse_project_state(as_json(payload))

    def test_invalid_phase_is_rejected(self) -> None:
        payload = {**VALID_PAYLOAD, "phase": "联调中"}
        with self.assertRaises(ValidationError):
            parse_project_state(as_json(payload))

    def test_empty_project_name_is_rejected(self) -> None:
        payload = {**VALID_PAYLOAD, "project_name": "   "}
        with self.assertRaises(ValidationError):
            parse_project_state(as_json(payload))

    def test_malformed_json_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            parse_project_state("{not-json")

    def test_empty_lists_are_valid(self) -> None:
        payload = {
        **VALID_PAYLOAD,
        "completed": [],
        "blockers": [],
        "next_steps": [],
        "open_questions": [],
        }
        state = parse_project_state(as_json(payload))
        self.assertEqual(state.blockers, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
