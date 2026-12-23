"""Day 3: two local tools exposed to the model via tool calling.

The model never executes code itself. It only returns a tool name and JSON
arguments; this module validates those arguments and runs allowlisted handlers.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from project_state import ProjectState

ROOT_DIR = Path(__file__).resolve().parents[1]
PROJECTS_FILE = Path(__file__).resolve().parent / "fixtures" / "demo_projects.json"
OUTBOX_DIR = ROOT_DIR / "runtime" / "outbox"


class ToolError(ValueError):
    """Raised when a tool request is unknown or outside the allowed boundary."""


class GetProjectStatusArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    project_name: str = Field(min_length=1, max_length=64)


class WriteProjectNoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    filename: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,60}\.md$")
    content: str = Field(min_length=1, max_length=4000)


def _load_projects() -> dict[str, ProjectState]:
    """Load fictional project fixtures and validate them with D2's contract."""
    raw = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
    return {name: ProjectState.model_validate(payload) for name, payload in raw.items()}


def get_project_status(args: GetProjectStatusArgs) -> ProjectState:
    """Read-only tool: return one fictional project's validated state."""
    projects = _load_projects()
    if args.project_name not in projects:
        raise ToolError(f"未找到项目：{args.project_name}")
    return projects[args.project_name]


def write_project_note(
    args: WriteProjectNoteArgs,
    outbox_dir: Path | None = None,
) -> str:
    """Write a note only inside runtime/outbox (or a test-provided directory)."""
    base_dir = (outbox_dir or OUTBOX_DIR).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)

    target = (base_dir / args.filename).resolve()
    if not target.is_relative_to(base_dir):
        raise ToolError("目标路径越出 outbox 目录，已拒绝写入")

    target.write_text(args.content, encoding="utf-8")
    if outbox_dir is None:
        return target.relative_to(ROOT_DIR.resolve()).as_posix()
    return str(target)


def build_tool_definitions() -> list[dict]:
    """Describe the allowlisted tools to the model using JSON Schema."""
    return [
        {
            "type": "function",
            "function": {
                "name": "get_project_status",
                "description": "只读查询虚构研发项目（如 SodiumTrike-Demo）的当前状态，返回 ProjectState 字段。",
                "parameters": GetProjectStatusArgs.model_json_schema(),
            },
        },
        {
            "type": "function",
            "function": {
                "name": "write_project_note",
                "description": "把 Markdown 交接摘要写入受控目录 runtime/outbox。",
                "parameters": WriteProjectNoteArgs.model_json_schema(),
            },
        },
    ]


def _format_error(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(
            f"{'.'.join(str(part) for part in error['loc']) or '<root>'}: {error['msg']}"
            for error in exc.errors()
        )
    return str(exc)


def execute_tool(
    name: str,
    arguments_json: str,
    outbox_dir: Path | None = None,
) -> str:
    """Validate one model-requested tool call and return a JSON string result.

    Errors are returned as {"ok": false, "error": ...} so the model can react,
    instead of crashing the whole loop.
    """
    try:
        if name == "get_project_status":
            args = GetProjectStatusArgs.model_validate_json(arguments_json)
            state = get_project_status(args)
            payload = {"ok": True, "project": state.model_dump()}
        elif name == "write_project_note":
            args = WriteProjectNoteArgs.model_validate_json(arguments_json)
            saved_path = write_project_note(args, outbox_dir=outbox_dir)
            payload = {"ok": True, "saved_path": saved_path}
        else:
            raise ToolError(f"未知工具：{name}")
    except (ValidationError, ToolError, OSError) as exc:
        payload = {"ok": False, "error": _format_error(exc)}
    return json.dumps(payload, ensure_ascii=False)
