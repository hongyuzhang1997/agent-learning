"""Day 3 local web UI: browser front end for the handoff tool-calling loop."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from openai import OpenAI

from day03_tool_calling import DEMO_TASK, required_env, run_tool_loop
from demo_tools import OUTBOX_DIR, execute_tool

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

UI_FILE = Path(__file__).resolve().parent / "ui" / "day03.html"
PROJECT_NAME = "SodiumTrike-Demo"
HANDOFF_FILENAME = "handoff-sodiumtrike.md"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


def load_llm_config() -> tuple[str, str, str, float]:
    api_key = required_env("LLM_API_KEY")
    base_url = required_env("LLM_BASE_URL")
    model = required_env("LLM_MODEL")
    timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    return api_key, base_url, model, timeout


def collect_status() -> dict:
    """Return the fictional project status as the API payload."""
    raw = execute_tool(
        "get_project_status",
        json.dumps({"project_name": PROJECT_NAME}, ensure_ascii=False),
    )
    return json.loads(raw)


def run_handoff() -> dict:
    """Run the real tool-calling loop and collect logs plus the written summary."""
    api_key, base_url, model, timeout = load_llm_config()
    logs: list[str] = []
    with OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        max_retries=0,
    ) as client:
        final = run_tool_loop(client, model, DEMO_TASK, log=logs.append)

    handoff_path = OUTBOX_DIR / HANDOFF_FILENAME
    if not handoff_path.exists():
        raise RuntimeError(f"模型没有生成 {handoff_path.name}，请查看工具日志。")

    return {
        "ok": True,
        "project": PROJECT_NAME,
        "task": DEMO_TASK,
        "final": final,
        "logs": logs,
        "handoff": handoff_path.read_text(encoding="utf-8"),
        "saved_path": f"runtime/outbox/{HANDOFF_FILENAME}",
    }


class Day03Handler(BaseHTTPRequestHandler):
    server_version = "Day03HandoffUI/1.0"

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_ui(self) -> None:
        try:
            body = UI_FILE.read_bytes()
        except OSError as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
            return
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (stdlib hook name)
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._serve_ui()
        elif path == "/api/status":
            try:
                result = collect_status()
                payload = {
                    **result,
                    "task": DEMO_TASK,
                    "handoff_filename": HANDOFF_FILENAME,
                    "saved_path": f"runtime/outbox/{HANDOFF_FILENAME}",
                }
                self._send_json(HTTPStatus.OK, payload)
            except Exception as exc:  # keep the UI alive and show a readable error
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})
        elif path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802 (stdlib hook name)
        path = urlparse(self.path).path
        if path != "/api/handoff":
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
            return
        try:
            self._send_json(HTTPStatus.OK, run_handoff())
        except Exception as exc:  # surface the failure in the UI
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})


def main() -> None:
    host = os.getenv("DAY03_UI_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    port = int(os.getenv("DAY03_UI_PORT", str(DEFAULT_PORT)))
    server = ThreadingHTTPServer((host, port), Day03Handler)
    print(f"Day 3 UI 已启动：http://{host}:{port}")
    print("按 Ctrl+C 停止。仅监听本机，页面只使用虚构数据。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
