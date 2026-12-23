"""Day 3: query fictional project state and write a sub-conversation handoff."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from demo_tools import OUTBOX_DIR, build_tool_definitions, execute_tool

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

MAX_ROUNDS = 6

SYSTEM_PROMPT = """你是“钠电三轮车研发主脑（Demo）”的交接助手，可以调用两个本地工具：
- get_project_status：只读查询虚构项目（如 SodiumTrike-Demo）的当前状态；
- write_project_note：把 Markdown 交接摘要写入受控目录 runtime/outbox。

规则：
1. 需要项目事实时先调用 get_project_status，不要凭记忆编造。
2. 拿到状态后，给“下一个子对话”写一份交接摘要；摘要必须包含：当前阶段、已完成、当前阻塞、下一步、待确认问题。只能使用查询结果中的事实。
3. 调用 write_project_note 保存摘要；filename 只能是字母、数字、下划线和连字符组成的 .md 文件名。
4. 工具返回 JSON；如果 ok=false，说明参数或路径不合法，应据错误修正或停止，不能假装成功。
5. 完成后用简洁中文总结：查到了什么、写入了哪个文件。"""

DEMO_TASK = (
    "请先查询 SodiumTrike-Demo 的当前状态，再生成一份给下一个子对话的交接摘要，"
    "写入文件 handoff-sodiumtrike.md。摘要必须包含：当前阶段、已完成、当前阻塞、"
    "下一步、待确认问题；不要编造状态中没有的事实。"
)


def required_env(name: str) -> str:
    """Read a required setting without ever printing its value."""
    value = os.getenv(name, "").strip()
    placeholder_prefixes = ("your-", "replace-with")
    if not value or value.startswith(placeholder_prefixes):
        raise RuntimeError(
            f"缺少有效配置 {name}。请检查本机 .env；不要把真实密钥写入源码。"
        )
    return value


def to_assistant_message(message) -> dict:
    """Convert the SDK assistant message into a plain message dict."""
    tool_calls = message.tool_calls or []
    return {
        "role": "assistant",
        "content": message.content or "",
        "tool_calls": [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in tool_calls
        ],
    }


def run_tool_loop(
    client: OpenAI,
    model: str,
    task: str,
    log: Callable[[str], None] = print,
) -> str:
    """Run model -> tool calls -> tool results -> model until final answer."""
    tools = build_tool_definitions()
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": task},
    ]

    for round_no in range(1, MAX_ROUNDS + 1):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        message = response.choices[0].message
        tool_calls = message.tool_calls or []
        log(f"[round {round_no}] finish_reason={response.choices[0].finish_reason}, "
            f"tool_calls={len(tool_calls)}")

        if not tool_calls:
            final = (message.content or "").strip()
            if not final:
                raise RuntimeError("模型既没有调用工具，也没有返回文本。")
            return final

        messages.append(to_assistant_message(message))
        for call in tool_calls:
            log(f"  [tool_call] {call.function.name}({call.function.arguments})")
            result = execute_tool(call.function.name, call.function.arguments)
            preview = result if len(result) <= 240 else result[:240] + "..."
            log(f"  [tool_result] {preview}")
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result}
            )

    raise RuntimeError(f"超过最大工具调用轮数 {MAX_ROUNDS}，已停止，避免死循环。")


def main() -> None:
    try:
        api_key = required_env("LLM_API_KEY")
        base_url = required_env("LLM_BASE_URL")
        model = required_env("LLM_MODEL")
        timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
        if timeout <= 0:
            raise ValueError("timeout must be positive")
    except (RuntimeError, ValueError) as exc:
        raise SystemExit(f"配置错误：{exc}") from exc

    print(f"任务：{DEMO_TASK}")
    try:
        with OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=0,
        ) as client:
            final = run_tool_loop(client, model, DEMO_TASK)
    except (OpenAIError, RuntimeError) as exc:
        print(f"运行失败（{type(exc).__name__}）：{exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    print("\n最终答复：")
    print(final)
    print(f"\n本地输出目录：{OUTBOX_DIR.relative_to(ROOT_DIR).as_posix()}/")


if __name__ == "__main__":
    main()
