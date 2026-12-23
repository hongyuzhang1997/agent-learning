"""Workbench tool functions used by Supervisor / Worker / Reviewer / Aggregator."""

from __future__ import annotations

from pathlib import Path

from week1.project_state import ProjectState
from workbench.server.project_store import ProjectStateStore

HANDOFF_FILENAME = "handoff-sodiumtrike.md"


def get_project_status_tool(store: ProjectStateStore, project_name: str) -> ProjectState:
    """Read the persisted D2 ProjectState snapshot for a project."""
    return store.get(project_name)


def write_handoff_tool(summary: str, outbox_dir: Path | str) -> Path:
    """Write the aggregated handoff summary into the controlled outbox only."""
    content = summary.strip()
    if not content:
        raise ValueError("交接摘要为空，拒绝写入")
    base_dir = Path(outbox_dir).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    target = (base_dir / HANDOFF_FILENAME).resolve()
    if not target.is_relative_to(base_dir):
        raise ValueError("目标路径越出 outbox 目录，已拒绝写入")
    target.write_text(content + ("\n" if not content.endswith("\n") else ""), encoding="utf-8")
    return target
