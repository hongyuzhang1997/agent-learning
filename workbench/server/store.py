"""SQLite-backed run and event store for the workbench protocol."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from workbench.server.protocol import (
    BasePayload,
    EventType,
    RunEvent,
    RunRecord,
    RunStatus,
    validate_payload,
)

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "runtime" / "workbench" / "workbench.db"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EventStore:
    """Append-only per-run event log plus a small runs table."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        conn = self._connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    task TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS run_events (
                    run_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    PRIMARY KEY (run_id, seq),
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    def create_run(self, run_id: str, project_name: str, task: str) -> RunRecord:
        now = _utc_now().isoformat()
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO runs (run_id, project_name, task, status, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (run_id, project_name, task, RunStatus.RUNNING.value, now, now),
            )
            conn.commit()
        finally:
            conn.close()
        record = self.get_run(run_id)
        if record is None:  # pragma: no cover - defensive guard
            raise RuntimeError("run was not stored")
        return record

    def get_run(self, run_id: str) -> RunRecord | None:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            if row is None:
                return None
            last_seq = conn.execute(
                "SELECT COALESCE(MAX(seq), 0) AS last_seq FROM run_events WHERE run_id = ?",
                (run_id,),
            ).fetchone()["last_seq"]
            return RunRecord(
                run_id=row["run_id"],
                project_name=row["project_name"],
                task=row["task"],
                status=RunStatus(row["status"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                last_seq=last_seq,
            )
        finally:
            conn.close()

    def list_runs(self, limit: int = 20) -> list[RunRecord]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT r.*, (SELECT COALESCE(MAX(e.seq), 0) FROM run_events e "
                "WHERE e.run_id = r.run_id) AS last_seq "
                "FROM runs r ORDER BY r.created_at DESC, r.rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                RunRecord(
                    run_id=row["run_id"],
                    project_name=row["project_name"],
                    task=row["task"],
                    status=RunStatus(row["status"]),
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                    last_seq=row["last_seq"],
                )
                for row in rows
            ]
        finally:
            conn.close()

    def set_status(self, run_id: str, status: RunStatus) -> bool:
        now = _utc_now().isoformat()
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "UPDATE runs SET status = ?, updated_at = ? WHERE run_id = ?",
                    (status.value, now, run_id),
                )
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def append_event(
        self,
        run_id: str,
        event_type: EventType,
        payload: BasePayload,
        timestamp: datetime | None = None,
    ) -> RunEvent:
        """Validate and append one event, assigning the next per-run seq."""
        # Validate against the model registered for event_type, even when the
        # caller passed a payload model of the wrong type.
        validated = validate_payload(event_type, payload.model_dump(mode="json"))
        moment = timestamp or _utc_now()
        moment_iso = moment.isoformat()
        payload_json = json.dumps(validated.model_dump(mode="json"), ensure_ascii=False)

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT COALESCE(MAX(seq), 0) AS last_seq FROM run_events WHERE run_id = ?",
                    (run_id,),
                ).fetchone()
                seq = int(row["last_seq"]) + 1
                conn.execute(
                    "INSERT INTO run_events (run_id, seq, type, timestamp, payload_json) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (run_id, seq, event_type.value, moment_iso, payload_json),
                )
                conn.execute(
                    "UPDATE runs SET updated_at = ? WHERE run_id = ?", (moment_iso, run_id)
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

        return RunEvent(
            run_id=run_id,
            seq=seq,
            type=event_type,
            timestamp=moment,
            payload=validated.model_dump(mode="json"),
        )

    def list_events(self, run_id: str, after_seq: int = 0) -> list[RunEvent]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM run_events WHERE run_id = ? AND seq > ? ORDER BY seq ASC",
                (run_id, after_seq),
            ).fetchall()
            return [
                RunEvent(
                    run_id=row["run_id"],
                    seq=row["seq"],
                    type=EventType(row["type"]),
                    timestamp=row["timestamp"],
                    payload=json.loads(row["payload_json"]),
                )
                for row in rows
            ]
        finally:
            conn.close()

    def snapshot(self, run_id: str) -> dict | None:
        """Full snapshot for reconnect / late joiners."""
        run = self.get_run(run_id)
        if run is None:
            return None
        return {
            "run": run.model_dump(mode="json"),
            "events": [event.model_dump(mode="json") for event in self.list_events(run_id)],
        }
