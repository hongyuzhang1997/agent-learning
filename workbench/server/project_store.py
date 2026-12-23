"""SQLite persistence for the D2 ProjectState contract.

The fixture in week1/fixtures/demo_projects.json is only a seed. Once seeded,
the canonical state lives in SQLite and is read by workbench tools / API.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from week1.project_state import ProjectState

ROOT_DIR = Path(__file__).resolve().parents[2]
FIXTURE_FILE = ROOT_DIR / "week1" / "fixtures" / "demo_projects.json"
DEFAULT_DB_PATH = ROOT_DIR / "runtime" / "workbench" / "workbench.db"


class ProjectNotFoundError(KeyError):
    """Raised when no persisted ProjectState exists for a project name."""


class ProjectStateStore:
    """Small SQLite repository for validated ProjectState snapshots."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH, fixture_path: Path | str = FIXTURE_FILE) -> None:
        self.db_path = Path(db_path)
        self.fixture_path = Path(fixture_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()
        self._seed_from_fixture_if_missing()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS project_states (
                    project_name TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _seed_from_fixture_if_missing(self) -> None:
        if not self.fixture_path.exists():
            return
        try:
            raw = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(raw, dict):
            return
        for _name, payload in raw.items():
            if not isinstance(payload, dict):
                continue
            try:
                state = ProjectState.model_validate(payload)
            except Exception:
                continue
            try:
                self.get(state.project_name)
            except ProjectNotFoundError:
                self.save(state)

    def save(self, state: ProjectState) -> ProjectState:
        """Validate and upsert one ProjectState snapshot."""
        if not isinstance(state, ProjectState):
            state = ProjectState.model_validate(state)
        moment = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(state.model_dump(mode="json"), ensure_ascii=False)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    "INSERT INTO project_states (project_name, state_json, updated_at) "
                    "VALUES (?, ?, ?) "
                    "ON CONFLICT(project_name) DO UPDATE SET state_json = excluded.state_json, "
                    "updated_at = excluded.updated_at",
                    (state.project_name, payload, moment),
                )
                conn.commit()
            finally:
                conn.close()
        return state

    def get(self, project_name: str) -> ProjectState:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT state_json FROM project_states WHERE project_name = ?",
                (project_name,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise ProjectNotFoundError(project_name)
        return ProjectState.model_validate_json(row["state_json"])

    def list(self) -> list[ProjectState]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT state_json FROM project_states ORDER BY project_name ASC"
            ).fetchall()
        finally:
            conn.close()
        return [ProjectState.model_validate_json(row["state_json"]) for row in rows]
