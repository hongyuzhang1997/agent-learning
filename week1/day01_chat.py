"""Day 1: one minimal OpenAI-compatible chat loop.

The script has no tools and does not read local project files besides .env.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

SYSTEM_PROMPT = (
    "你是工业软件项目助理。只依据用户明确提供的事实回答；"
    "把推测和待确认项分开，不要编造设备状态、测试结论或客户信息。"
)

EXIT_COMMANDS = {"exit", "quit", "q"}


def required_env(name: str) -> str:
    """Read a required setting without ever printing its value."""
    value = os.getenv(name, "").strip()
    placeholder_prefixes = ("your-", "replace-with")
    if not value or value.startswith(placeholder_prefixes):
        raise RuntimeError(
            f"缺少有效配置 {name}。请复制 .env.example 为 .env 并填写；"
            "不要把真实密钥写入源码。"
        )
    return value


def ask_model(
    client: OpenAI,
    model: str,
    messages: list[dict[str, str]],
    user_text: str,
) -> str:
    """Append one user turn, call the API, then append the assistant turn."""
    messages.append({"role": "user", "content": user_text})
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
        )
        answer = response.choices[0].message.content
        if not answer:
            raise RuntimeError("模型返回了空文本，请重试。")
    except Exception:
        # A failed user request should not leave a misleading history entry.
        messages.pop()
        raise

    messages.append({"role": "assistant", "content": answer})
    return answer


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

    messages: list[dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    with OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        max_retries=0,
    ) as client:
        print("多轮对话已启动；输入 exit 退出。当前没有启用任何工具。")
        while True:
            try:
                user_text = input("\n你> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n已退出。")
                break

            if user_text.lower() in EXIT_COMMANDS:
                print("已退出。")
                break
            if not user_text:
                continue

            try:
                answer = ask_model(client, model, messages, user_text)
            except (OpenAIError, RuntimeError) as exc:
                # Do not print request headers or environment variables.
                print(f"调用失败（{type(exc).__name__}）：{exc}")
                print("请检查网络、base_url、模型 ID、账户状态和 API Key。")
                continue

            print(f"\n助手> {answer}")


if __name__ == "__main__":
    main()
