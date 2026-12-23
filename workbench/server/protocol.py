"""Event protocol shared by the workbench server and desktop clients.

The protocol is intentionally explicit: every SSE event has a stable `type` and
a validated payload, so a Qt/C++ client can switch on `type` and deserialize
the matching fields without guessing.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class EventType(str, Enum):
    RUN_STARTED = "run.started"
    PLAN_CREATED = "plan.created"
    AGENT_STARTED = "agent.started"
    AGENT_OUTPUT = "agent.output"
    REVIEW_RESULT = "review.result"
    AGGREGATION_COMPLETED = "aggregation.completed"
    RUN_COMPLETED = "run.completed"
    RUN_FAILED = "run.failed"


class RunStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_STATUSES = {RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED}


class CreateRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    project_name: str = Field(default="SodiumTrike-Demo", min_length=1, max_length=64)
    task: str = Field(min_length=1, max_length=2000)


class BasePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RunStartedPayload(BasePayload):
    project_name: str = Field(min_length=1)
    task: str = Field(min_length=1)


class SubTask(BasePayload):
    task_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    agent: str = Field(min_length=1)
    depends_on: list[str] = Field(default_factory=list)


class PlanCreatedPayload(BasePayload):
    objective: str = Field(min_length=1)
    tasks: list[SubTask] = Field(min_length=1)


class AgentStartedPayload(BasePayload):
    task_id: str = Field(min_length=1)
    agent: str = Field(min_length=1)
    attempt: int = Field(ge=1)
    note: str = ""


class AgentOutputPayload(BasePayload):
    task_id: str = Field(min_length=1)
    agent: str = Field(min_length=1)
    attempt: int = Field(ge=1)
    summary: str = Field(min_length=1)


class ReviewResultPayload(BasePayload):
    task_id: str = Field(min_length=1)
    reviewer: str = Field(min_length=1)
    decision: Literal["pass", "revise", "reject"]
    score: float = Field(ge=0, le=1)
    issues: list[str] = Field(default_factory=list)
    required_changes: list[str] = Field(default_factory=list)


class AggregationCompletedPayload(BasePayload):
    summary: str = Field(min_length=1)
    accepted_task_ids: list[str] = Field(default_factory=list)
    artifacts: list[str] = Field(default_factory=list)


class RunCompletedPayload(BasePayload):
    summary: str = Field(min_length=1)
    tasks_total: int = Field(ge=0)
    attempts_total: int = Field(ge=0)
    revisions: int = Field(ge=0)
    artifacts: list[str] = Field(default_factory=list)


class RunFailedPayload(BasePayload):
    error: str = Field(min_length=1)


PAYLOAD_MODELS: dict[EventType, type[BasePayload]] = {
    EventType.RUN_STARTED: RunStartedPayload,
    EventType.PLAN_CREATED: PlanCreatedPayload,
    EventType.AGENT_STARTED: AgentStartedPayload,
    EventType.AGENT_OUTPUT: AgentOutputPayload,
    EventType.REVIEW_RESULT: ReviewResultPayload,
    EventType.AGGREGATION_COMPLETED: AggregationCompletedPayload,
    EventType.RUN_COMPLETED: RunCompletedPayload,
    EventType.RUN_FAILED: RunFailedPayload,
}


def validate_payload(event_type: EventType, payload: dict[str, Any]) -> BasePayload:
    """Validate a payload dict against the model registered for event_type."""
    return PAYLOAD_MODELS[event_type].model_validate(payload)


class RunEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    seq: int = Field(ge=1)
    type: EventType
    timestamp: datetime
    payload: dict[str, Any]


class RunRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    project_name: str
    task: str
    status: RunStatus
    created_at: datetime
    updated_at: datetime
    last_seq: int = 0
