"""FastAPI server for the SodiumTrike Multi-Agent Workbench (mock orchestrator).

Run from the repository root:

    .venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787

The first milestone uses a scripted mock orchestrator; the event protocol and
endpoints stay the same when LangGraph is wired in later.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from workbench.server.mock_orchestrator import play_mock_run
from workbench.server.protocol import (
    TERMINAL_STATUSES,
    CreateRunRequest,
    RunRecord,
)
from workbench.server.store import DEFAULT_DB_PATH, EventStore

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8787


def create_app(
    db_path: Path | str | None = None,
    mock_delay: float | None = None,
) -> FastAPI:
    app = FastAPI(
        title="SodiumTrike Multi-Agent Workbench API",
        version="0.1.0",
        description="C/S workbench protocol: runs, SSE events, auto-review, aggregation (mock milestone).",
    )
    store = EventStore(db_path or os.getenv("WORKBENCH_DB_PATH") or DEFAULT_DB_PATH)
    app.state.store = store
    app.state.mock_delay = (
        float(os.getenv("WORKBENCH_MOCK_DELAY_SECONDS", "0.45"))
        if mock_delay is None
        else mock_delay
    )
    app.state.tasks = set()

    def run_json(record: RunRecord) -> dict:
        return record.model_dump(mode="json")

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True, "service": "workbench", "mode": "mock", "version": app.version}

    @app.get("/api/runs")
    def list_runs(limit: int = Query(20, ge=1, le=100)) -> dict:
        return {"ok": True, "runs": [run_json(run) for run in store.list_runs(limit)]}

    @app.post("/api/runs", status_code=201)
    async def create_run(request: CreateRunRequest) -> dict:
        run_id = uuid.uuid4().hex[:12]
        run = store.create_run(run_id, request.project_name, request.task)
        task = asyncio.create_task(
            play_mock_run(
                store,
                run_id,
                request.project_name,
                request.task,
                delay=app.state.mock_delay,
            )
        )
        app.state.tasks.add(task)
        task.add_done_callback(app.state.tasks.discard)
        return {"ok": True, "run_id": run_id, "run": run_json(run)}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict:
        snapshot = store.snapshot(run_id)
        if snapshot is None:
            raise HTTPException(status_code=404, detail="run not found")
        return {"ok": True, **snapshot}

    @app.get("/api/runs/{run_id}/events")
    async def stream_events(
        run_id: str,
        request: Request,
        after: int = Query(0, ge=0),
    ) -> StreamingResponse:
        if store.get_run(run_id) is None:
            raise HTTPException(status_code=404, detail="run not found")

        last_event_id = request.headers.get("last-event-id", "").strip()
        cursor = max(after, int(last_event_id)) if last_event_id.isdigit() else after

        async def event_stream() -> AsyncIterator[str]:
            nonlocal cursor
            while True:
                if await request.is_disconnected():
                    return
                events = store.list_events(run_id, after_seq=cursor)
                for event in events:
                    cursor = event.seq
                    yield (
                        f"id: {event.seq}\n"
                        f"event: {event.type.value}\n"
                        f"data: {event.model_dump_json()}\n\n"
                    )
                current = store.get_run(run_id)
                if current is None or (
                    current.status in TERMINAL_STATUSES and cursor >= current.last_seq
                ):
                    return
                await asyncio.sleep(0.15)

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return app


app = create_app()


if __name__ == "__main__":  # python -m workbench.server.app
    import uvicorn

    uvicorn.run(app, host=DEFAULT_HOST, port=DEFAULT_PORT)
