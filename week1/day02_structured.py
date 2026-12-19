"""Day 2: request JSON from the model and validate it into ProjectState."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from project_state import ProjectState, parse_project_state

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

PROJECT_UPDATE = """项目 Demo-Gateway 已完成 Modbus TCP 周期读取和断线重连。
当前处于联调阶段。
当前阻塞：现场偶发读取超时，尚缺少请求耗时和异常类型日志。
明日第一步：记录每次请求的 slave_id、寄存器地址、耗时和异常类型。
补充线索：02:00 前后交换机端口无丢包；尚不清楚偶发读取超时的发生频率。"""

SYSTEM_PROMPT = """你是工业软件项目状态抽取器。
只依据用户提供的项目更新抽取事实，不要补充未提供的信息。
只输出一个合法的 JSON 对象，不要输出 Markdown 代码块或额外解释。
JSON 必须包含且只能包含以下字段：
- project_name: 字符串
- phase: "启动" | "联调" | "验收" | "暂停" 中的一个
- completed: 字符串数组，表示已经完成的事项
- blockers: 字符串数组，表示当前阻塞
- next_steps: 字符串数组，表示下一步行动
- open_questions: 字符串数组，表示尚未确认或需要进一步核实的信息
如果某类没有内容，返回空数组 []。"""


def required_env(name: str) -> str:
    """Read a required setting without ever printing its value."""
    value = os.getenv(name, "").strip()
    placeholder_prefixes = ("your-", "replace-with")
    if not value or value.startswith(placeholder_prefixes):
        raise RuntimeError(
            f"缺少有效配置 {name}。请检查本机 .env；不要把真实密钥写入源码。"
        )
    return value


def request_state_json(client: OpenAI, model: str, update_text: str) -> str:
    """Ask the model for JSON text; validation is a separate step."""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": update_text},
        ],
        response_format={"type": "json_object"},
    )
    raw_text = response.choices[0].message.content
    if not raw_text:
        raise RuntimeError("模型返回了空文本，无法解析项目状态。")
    return raw_text


def print_validation_errors(exc: ValidationError) -> None:
    """Print field-level errors without writing any partial state."""
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"]) or "<root>"
        print(f"- {location}: {error['msg']}", file=sys.stderr)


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

    with OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        max_retries=0,
    ) as client:
        try:
            raw_text = request_state_json(client, model, PROJECT_UPDATE)
        except (OpenAIError, RuntimeError) as exc:
            print(f"模型调用失败（{type(exc).__name__}）：{exc}", file=sys.stderr)
            raise SystemExit(1) from exc

    try:
        state: ProjectState = parse_project_state(raw_text)
    except ValidationError as exc:
        print("模型输出未通过 ProjectState 校验，不会写入项目状态。", file=sys.stderr)
        print_validation_errors(exc)
        print(f"原始输出（仅供本地排查）：{raw_text}", file=sys.stderr)
        raise SystemExit(1) from exc

    print("校验通过，结构化项目状态：")
    print(json.dumps(state.model_dump(), ensure_ascii=False, indent=2))
    print("\n字段摘要：")
    print(f"- 项目：{state.project_name}")
    print(f"- 阶段：{state.phase}")
    print(f"- 已完成 {len(state.completed)} 项，阻塞 {len(state.blockers)} 项，"
          f"下一步 {len(state.next_steps)} 项，待确认 {len(state.open_questions)} 项")


if __name__ == "__main__":
    main()
