"""Tiny CLI + SSE client for smoke-testing the workbench API.

It avoids the Windows Git Bash / MSYS2 issue where Chinese CLI arguments passed
to curl are not UTF-8. All JSON is serialized in Python as UTF-8.

Usage (server should be running):

    python -m workbench.server.smoke_client
    python -m workbench.server.smoke_client --run-id <existing_run_id>
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

from workbench.server.protocol import RunEvent

DEFAULT_BASE = "http://127.0.0.1:8787"
DEFAULT_PROJECT = "SodiumTrike-Demo"
DEFAULT_TASK = "生成交接摘要"


def create_run(base_url: str, project_name: str, task: str) -> str:
    payload = json.dumps(
        {"project_name": project_name, "task": task}, ensure_ascii=False
    ).encode("utf-8")
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/runs",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    run_id = data["run_id"]
    print(f"run_id: {run_id}")
    print(f"task: {task}")
    return run_id


def _detail(event: RunEvent) -> str:
    payload = event.payload
    kind = event.type.value
    if kind == "plan.created":
        return ", ".join(f"{item['task_id']}->{item['agent']}" for item in payload["tasks"])
    if kind == "agent.started":
        return f"{payload['task_id']} {payload['agent']} attempt={payload['attempt']} {payload.get('note', '')}".rstrip()
    if kind == "agent.output":
        return f"{payload['task_id']} {payload['agent']}: {payload['summary'][:42]}"
    if kind == "review.result":
        changes = f" | changes={payload['required_changes']}" if payload.get("required_changes") else ""
        return f"{payload['task_id']} {payload['decision']} score={payload['score']}{changes}"
    if kind in ("aggregation.completed", "run.completed"):
        return payload["summary"][:90]
    if kind == "run.failed":
        return payload["error"]
    return ""


def stream_events(base_url: str, run_id: str, after: int = 0) -> None:
    url = f"{base_url.rstrip('/')}/api/runs/{run_id}/events?after={after}"
    with urllib.request.urlopen(url, timeout=90) as response:
        for raw in response:
            line = raw.decode("utf-8").rstrip("\r\n")
            if not line.startswith("data: "):
                continue
            event = RunEvent.model_validate_json(line[6:])
            print(f"[{event.seq:02d}] {event.type.value:<23} {_detail(event)}".rstrip())
            if event.type.value == "run.completed":
                print("\n最终汇总：")
                print(event.payload["summary"])
            elif event.type.value == "run.failed":
                print("\n运行失败：", event.payload["error"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a workbench run and stream SSE events.")
    parser.add_argument("--base-url", default=DEFAULT_BASE)
    parser.add_argument("--project", default=DEFAULT_PROJECT)
    parser.add_argument("--task", default=DEFAULT_TASK)
    parser.add_argument("--run-id", default="", help="attach to an existing run instead of creating one")
    parser.add_argument("--after", type=int, default=0, help="replay events with seq > after")
    args = parser.parse_args()

    try:
        run_id = args.run_id or create_run(args.base_url, args.project, args.task)
        stream_events(args.base_url, run_id, after=args.after)
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')}", file=sys.stderr)
        raise SystemExit(1) from exc
    except urllib.error.URLError as exc:
        print(f"无法连接 {args.base_url}：{exc.reason}", file=sys.stderr)
        print("请先启动：python -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
