"""FastAPI server for the SodiumTrike Multi-Agent Workbench.

Run from the repository root:

    .venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787

M2 default orchestrator: LangGraph (Supervisor -> Workers -> Reviewer -> Aggregator).
Set WORKBENCH_ORCHESTRATOR=mock for the deterministic M1 mock event stream.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from workbench.server.langgraph_orchestrator import run_langgraph
from workbench.server.mock_orchestrator import play_mock_run
from workbench.server.project_store import ProjectNotFoundError, ProjectStateStore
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
    orchestrator: str | None = None,
    runtime: object | None = None,
    outbox_dir: Path | str | None = None,
) -> FastAPI:
    app = FastAPI(
        title="SodiumTrike Multi-Agent Workbench API",
        version="0.2.0",
        description="C/S workbench protocol: LangGraph multi-agent, auto-review, aggregation, SSE events.",
    )
    selected = (orchestrator or os.getenv("WORKBENCH_ORCHESTRATOR", "langgraph")).strip().lower()
    if selected not in {"langgraph", "mock"}:
        raise ValueError("WORKBENCH_ORCHESTRATOR must be 'langgraph' or 'mock'")
    store = EventStore(db_path or os.getenv("WORKBENCH_DB_PATH") or DEFAULT_DB_PATH)
    project_store = ProjectStateStore(store.db_path)
    app.state.store = store
    app.state.project_store = project_store
    app.state.orchestrator = selected
    app.state.runtime = runtime
    app.state.outbox_dir = outbox_dir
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
        return {
            "ok": True,
            "service": "workbench",
            "mode": app.state.orchestrator,
            "version": app.version,
        }

    @app.get("/api/runs")
    def list_runs(limit: int = Query(20, ge=1, le=100)) -> dict:
        return {"ok": True, "runs": [run_json(run) for run in store.list_runs(limit)]}

    @app.get("/api/projects")
    def list_projects() -> dict:
        return {
            "ok": True,
            "projects": [state.model_dump(mode="json") for state in project_store.list()],
        }

    @app.get("/api/projects/{project_name}")
    def get_project(project_name: str) -> dict:
        try:
            state = project_store.get(project_name)
        except ProjectNotFoundError as exc:
            raise HTTPException(status_code=404, detail="project not found") from exc
        return {"ok": True, "project": state.model_dump(mode="json")}

    @app.post("/api/runs", status_code=201)
    async def create_run(request: CreateRunRequest) -> dict:
        run_id = uuid.uuid4().hex[:12]
        run = store.create_run(run_id, request.project_name, request.task)
        if app.state.orchestrator == "mock":
            coro = play_mock_run(
                store,
                run_id,
                request.project_name,
                request.task,
                delay=app.state.mock_delay,
            )
        else:
            coro = run_langgraph(
                store,
                run_id,
                request.project_name,
                request.task,
                runtime=app.state.runtime,  # type: ignore[arg-type]
                outbox_dir=app.state.outbox_dir,
                project_store=app.state.project_store,
            )
        task = asyncio.create_task(coro)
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
