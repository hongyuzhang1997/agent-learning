"""Validated project-state contract for Week 1 structured-output practice."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Phase = Literal["启动", "联调", "验收", "暂停"]


class ProjectState(BaseModel):
    """The only project-state shape the program accepts from model output."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    project_name: str = Field(min_length=1)
    phase: Phase
    completed: list[str]
    blockers: list[str]
    next_steps: list[str]
    open_questions: list[str]


def parse_project_state(raw_text: str) -> ProjectState:
    """Parse JSON text and validate it against ProjectState.

    Raises pydantic.ValidationError when JSON is malformed, a required field is
    missing, a field has the wrong type/value, or an unknown field is present.
    """
    return ProjectState.model_validate_json(raw_text)
