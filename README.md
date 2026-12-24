# agent-learning

工业软件工程师的 Agent 学习与项目实验仓库。所有示例均使用公开资料和虚构数据，不包含公司源码、内部文档、客户数据或真实密钥。

> **可视化学习计划**：用浏览器直接打开 [learning-plan.html](learning-plan.html) —— 浅色界面、连续进度轴、D2 可勾选清单与 Python 语法先修。单文件离线，无外部依赖。

> **当前主项目方向（2026-12-23 起）**：Trae 风格 **多 Agent 工作台（C/S）** —— Qt/C++ 客户端 + Python FastAPI/LangGraph 服务端，自动拆任务、派发子 Agent、自动审核、汇总结果。当前已完成 M1 后端、M2 真实 LangGraph 编排、M3 Qt 客户端壳，以及 M4 第一阶段（`ProjectState` 持久化与受控工具接入），详见 [workbench/README.md](workbench/README.md)。D3 的 Tool Calling 与演示页保留为工具调用基础。

> **外部教材资料包（2026-12-24 整理）**：按 4 周路线从 `hello-agents`、`langchain-academy`、`all-in-rag`、`ai-agents-for-beginners`、`12-factor-agents`、`ai-agent-book` 节选下载并分类，配图已本地化，离线可读。入口：[study/README.md](study/README.md)（浏览器可先看 [study/index.html](study/index.html)）。

## Week 1 / Day 1：最小多轮对话

目标不是学习 LangGraph，而是先跑通最小 Python 闭环：

1. 独立虚拟环境与依赖；
2. 从 `.env` 读取 OpenAI 兼容服务配置；
3. 调用一次大模型；
4. 在同一进程内通过 `messages` 完成两轮对话，验证上下文记忆。

### 1. 首次安装

在仓库根目录、VS Code 终端的 Git Bash 中执行：

```bash
py -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -c "import sys, openai, dotenv; print(sys.executable); print(openai.__version__)"
python -m pip check
```

第一条检查命令打印的 `sys.executable` 应位于本仓库 `.venv` 中；`pip check` 应报告没有损坏的依赖。

PowerShell 激活命令为：

```powershell
.venv\Scripts\Activate.ps1
```

### 2. 配置密钥

```bash
cp -n .env.example .env
code .env
```

在 `.env` 中填写真实的 `LLM_API_KEY`、`LLM_MODEL`，并核对 `LLM_BASE_URL`。模型 ID 或接入点 ID 以服务商控制台为准。不要把 `.env` 发给别人或提交到 Git。

### 3. 运行

```bash
python week1/day01_chat.py
```

先输入以下**虚构**项目记录（不要换成公司真实日志）：

```text
项目 Demo-Gateway 已完成 Modbus TCP 周期读取和断线重连。
当前阻塞：现场偶发读取超时，尚缺少请求耗时和异常类型日志。
明日第一步：记录每次请求的 slave_id、寄存器地址、耗时和异常类型。
补充线索：02:00 前后交换机端口无丢包。
请只记录我明确提供的事实，并列出还需要确认的信息。
```

模型回答后，再输入：

```text
仅根据以上记录，按“已完成/当前阻塞/明日第一步/关键线索”四行总结；不要新增事实。
```

如果第二问能准确说出“偶发读取超时”和“02:00”，说明本轮 `messages` 上下文闭环已跑通。输入 `exit` 退出。

## Day 1 的 90 分钟时间盒

| 时间 | 只做这件事 |
| --- | --- |
| 0–10 分钟 | 检查 Git 状态、`.env` 忽略规则和虚拟环境 |
| 10–25 分钟 | 重建/确认 `.venv`，安装依赖，完成导入与 `pip check` |
| 25–35 分钟 | 在 `.env` 填写学习专用 Key、Model/Endpoint ID 和正确的 base URL |
| 35–50 分钟 | 发起第一次真实请求，确认返回非空文本 |
| 50–65 分钟 | 完成第二轮追问，检查历史消息和角色顺序 |
| 65–75 分钟 | 做下面的三个自检问题，并记录实际报错/结果 |
| 75–90 分钟 | 更新 `PROGRESS.md`，检查暂存区，提交并推送；到点硬停 |

如果约 45 分钟仍未打通真实请求，不要改学 LangGraph/RAG。保留**脱敏后的错误类型、HTTP 状态码和简短错误信息**，把真实 API 标为未验证，下一轮先集中排查同一问题。

## 常见错误

- **401**：优先检查 Key、所属项目和权限；不要把 Key 发到聊天或截图中。
- **404 / 模型不存在**：核对 Model ID 或 Endpoint ID，以及 base URL、地域；Key 有效不代表模型已开通。
- **429**：可能是限流，也可能是额度/计费问题，需要看服务商返回的具体错误码。
- **连接超时 / 代理 / SSL**：检查网络、DNS、代理和证书链；不要用关闭 TLS 校验的方式绕过。
- **`ModuleNotFoundError`**：通常是没用 `.venv` 的 Python。VS Code 选择本仓库 `.venv/Scripts/python.exe`，或直接运行 `./.venv/Scripts/python.exe`。

## 官方参考

- [火山方舟：兼容 OpenAI SDK](https://www.volcengine.com/docs/82379/1330626?lang=zh)
- [火山方舟：Base URL 及鉴权](https://ark.volcengine.com/region:cn-beijing/docs/base-url-and-authentication)
- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [python-dotenv](https://github.com/theskumar/python-dotenv)

## 验收标准

- [ ] `python week1/day01_chat.py` 能得到真实模型回复，而不是仅安装成功。
- [ ] 第二轮问题能引用第一轮的事实，且没有编造新的设备结论。
- [ ] 请求超时或鉴权失败时能看到可读错误，程序不打印 API Key。
- [ ] `git status --short` 不会显示 `.env`；密钥没有进入任何待提交文件。
- [ ] 能用自己的话解释：为什么第二次请求需要再次携带历史消息。

## Week 1 / Day 2：结构化输出

目标：把模型输出变成程序可校验的 `ProjectState`，而不是直接信任模型返回的文本。

```bash
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python week1/test_project_state.py -v
python week1/day02_structured.py
```

- [project_state.py](week1/project_state.py)：Pydantic 状态契约与解析函数。
- [day02_structured.py](week1/day02_structured.py)：请求 JSON 模式并做校验。
- [test_project_state.py](week1/test_project_state.py)：离线合法/非法样本测试。
- [week1-day02.md](notes/week1-day02.md)：完整学习计划、概念、自检与实验记录。

验收：

- 6 个离线测试全部通过；
- 真实调用通过校验，`phase` 为“联调”；
- `blockers` 包含“偶发读取超时”和缺少请求日志；
- `open_questions` 包含尚未确认的发生频率，没有编造设备事实；
- 注入非法 JSON、缺失字段、非法阶段或未知字段时，测试能明确拒绝。

## Week 1 / Day 3：Tool Calling —— 给子对话写交接摘要

主线：模型不直接执行代码，只提交 `tool_calls` 工单；程序校验参数和路径后执行白名单工具，再把结果以 `role="tool"` 回传。今天围绕虚构项目 `SodiumTrike-Demo`（嵌入式 / 上位机 / App）完成“查询项目状态 → 生成给下一个子对话的交接摘要 → 写入受控文件”。

```bash
source .venv/Scripts/activate
python week1/test_tools.py -v
python week1/day03_tool_calling.py
cat runtime/outbox/handoff-sodiumtrike.md
```

- [demo_tools.py](week1/demo_tools.py)：两个受控工具与安全边界。
- [day03_tool_calling.py](week1/day03_tool_calling.py)：`tool_calls` 调用回路。
- [test_tools.py](week1/test_tools.py)：8 个离线测试。
- [week1-day03.md](notes/week1-day03.md)：主线、流程、概念与自检。

### D3 浏览器界面

```bash
python week1/day03_web.py
# 浏览器打开 http://127.0.0.1:8765
```

- [day03_web.py](week1/day03_web.py)：本地 HTTP 服务，仅监听 `127.0.0.1`。
- [ui/day03.html](week1/ui/day03.html)：原生 HTML/CSS/JS 界面，展示项目状态、工具日志、最终答复与交接摘要预览。
- 接口：`GET /api/status`、`POST /api/handoff`；后端复用 `run_tool_loop` 与 `execute_tool`。

验收：8 个离线测试通过；真实运行完成“查询状态 → 写交接摘要 → 最终答复”；`runtime/outbox/handoff-sodiumtrike.md` 包含当前阶段、已完成、当前阻塞、下一步、待确认问题；浏览器界面可以查看状态并一键生成摘要；`runtime/outbox/` 生成的文件被 Git 忽略；路径穿越与非法参数被拒绝。

## 目录

```text
CLAUDE.md          导师协作与安全规则
PROGRESS.md        当前进度、阻塞和跨设备接续块
LEARNING_PLAN.md   四周路线与每日拆分
learning-plan.html 浅色可交互学习计划页（浏览器直接打开）
week1/             第 1 周自制练习
study/             外部教材节选与 4 周学习路线（从 study/README.md 开始）
notes/             公开资料笔记与个人总结
conversations/     仅在明确要求时保存脱敏后的对话备份
```

## 跨设备接续

新会话开始前先执行 `git pull`，然后让导师读取 `CLAUDE.md` 和 `PROGRESS.md`。学习结束后，把最新接续块粘贴到 `PROGRESS.md`，再提交并推送。
