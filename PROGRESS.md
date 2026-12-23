# 学习进度

## 当前状态（每次会话先更新这里）

- **当前周/天**：第 1 周 / 方向调整：多 Agent 工作台 M1（协议 + 模拟后端）已就绪，待验收
- **日期**：2026-12-23
- **已完成产物**：D1/D2 已验收；D3 Tool Calling + 交接摘要演示页已就绪；新增 C/S 多 Agent 工作台 M1：事件协议、SQLite 事件日志、FastAPI + SSE、模拟多 Agent 编排（自动派发 / 并行 Worker / 审核退回 / 汇总）与 3 个离线测试；Qt 客户端尚未开始。
- **当前阻塞**：后端无阻塞；本机 PATH 未找到 `cmake/qmake`，Qt 客户端里程碑（M3）前需要安装 Qt 6 + CMake + 编译器或切到有 Qt 的电脑。
- **当前目标**：验收 M1 协议与 mock 后端（测试 + uvicorn + SSE）；确认后再进入 M2 LangGraph 或 M3 Qt 客户端。
- **下一步命令**：`.venv/Scripts/python.exe -m unittest workbench.server.test_workbench -v`；启动：`.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787`

> 只有实际运行并观察到结果后，才能把对应事项改成“已验证”。

## 最新接续块

<!-- 会话结束时用最新内容替换本节；保留历史块到下方。 -->

- **日期与学习时长**：2026-12-23；本次搭建工作台骨架 ____ 分钟（按实际填写）；D2 已记 120 分钟；D3 学习时长待完成后填写。
- **今日完成**：
  - 根据反馈调整主项目方向为 Trae 风格多 Agent 工作台（C/S，Qt/C++ + FastAPI/LangGraph），第一版聚焦多 Agent 工作台，不做完整 IDE；
  - 新增 M1 协议与模拟后端：`workbench/server/protocol.py`、`store.py`、`mock_orchestrator.py`、`app.py`、`test_workbench.py`、`workbench/README.md`；
  - 安装 `fastapi 0.168.4` / `uvicorn 0.58.0` 并写入 `requirements.txt`；更新 README / CLAUDE / PROGRESS；
  - 保留 D3 Tool Calling 与本地网页作为工具调用基础和演示。
- **关键代码/文件路径**：
  - `workbench/server/protocol.py`、`store.py`、`mock_orchestrator.py`、`app.py`、`test_workbench.py`、`workbench/README.md`。
  - `week1/demo_tools.py`、`week1/day03_tool_calling.py`、`week1/day03_web.py`、`week1/ui/day03.html`。
- **已验证/未验证**：
  - 已验证：`python -m unittest workbench.server.test_workbench -v` 3 个测试通过；uvicorn 实测 `POST /api/runs` → SSE 收到 16 个事件（run.started → plan.created → 并行 agent.started → review pass/revise → revise 后 pass → aggregation.completed → run.completed），最终状态 `completed`；D3 的 8 个测试与界面仍通过。
  - 未验证：真实 LangGraph 编排（当前是 mock orchestrator）；Qt/C++ 客户端（尚未开始，本机 PATH 未找到 `cmake/qmake`）；你本人运行 M1 验收。
- **当前阻塞**：后端无阻塞；Qt 客户端前需要安装 Qt 6 + CMake + 编译器，或换到有 Qt 环境的电脑。
- **下次第一步**：先 `git pull --ff-only`，读 `workbench/README.md`；跑 `python -m unittest workbench.server.test_workbench -v`，启动 uvicorn 并观察 SSE 的 16 个事件。之后按选择推进 M2 LangGraph 或确认 Qt 环境做 M3 客户端。
- **面试可讲的 3 个概念**：
  1. C/S 解耦：客户端只消费事件协议（SSE / 快照），不嵌入 Agent 逻辑；服务端可把 mock orchestrator 替换为 LangGraph 而协议不变。
  2. 事件驱动 + `seq` / `Last-Event-ID`：每个事件有 `run_id`、`seq`、`type`、`payload`，支持重连回放与断点续传。
  3. 自动审核回路：Reviewer 输出结构化 `decision / issues / required_changes`；`revise` 退回 Worker（`attempt+1`，有重试上限），`pass` 才进入 Aggregator。

## 历史接续块

### 2026-12-23 D3 交接助手与网页界面

- **今日完成**：D3 改为 `SodiumTrike-Demo` 研发主脑交接摘要；新增 `week1/day03_web.py` + `week1/ui/day03.html` 本地网页界面；8 个测试和界面实测通过。
- **关键路径**：`week1/demo_tools.py`、`week1/day03_tool_calling.py`、`week1/day03_web.py`、`week1/ui/day03.html`、`notes/week1-day03.md`。
- **未验证**：本人执行 D3；后续方向被调整为多 Agent 工作台 M1。

### 2026-12-21 D2 完成

- **日期与学习时长**：2026-12-21；D2 学习 120 分钟（2 小时）。
- **今日完成**：完成 D2 结构化输出；新增 `test_empty_lists_are_valid`，7 个离线测试全部通过；真实调用通过 `ProjectState` 校验；填写实验记录；提交并推送 `6965dcc`。
- **关键代码/文件路径**：`week1/project_state.py`、`week1/day02_structured.py`、`week1/test_project_state.py`、`notes/week1-day02.md`、`learning-plan.html`。
- **已验证/未验证**：7 个测试通过（`Ran 7 tests in 0.001s` / `OK`）；真实调用 `phase=联调`；非法 JSON、缺失字段、非法 phase、未知字段、空 project_name 均被拒绝。未验证其他模型/服务商兼容性、自动重试策略。
- **当前阻塞**：无。
- **明日第一步**：进入 D3：Tool Calling。
- **面试可讲的 3 个概念**：JSON 模式不等于 schema 校验；模型输出按不可信输入做边界校验、失败不写状态；契约优先并用 `open_questions` 表达不确定性。

### 2026-12-19 D2 准备

- **日期与学习时长**：2026-12-19；D1 学习 30 分钟；D2 时长待完成后填写。
- **今日完成**：D1 验收、提交并推送完成；D2 的 90 分钟学习计划已保存到 `notes/week1-day02.md`，起始代码、测试和笔记已准备，D2 尚未执行。
- **关键代码/文件路径**：`notes/week1-day02.md`、`week1/project_state.py`、`week1/day02_structured.py`、`week1/test_project_state.py`、`README.md`、`requirements.txt`。
- **已验证/未验证**：D2 离线 Pydantic 测试 6 个通过；JSON 模式探针可用；导师侧真实调用通过校验。未验证：本人运行 D2 测试并新增第 7 个测试、运行 `day02_structured.py`、实验记录和进度更新。
- **当前阻塞**：无。
- **下次第一步**：先 `git pull --ff-only`，打开 `notes/week1-day02.md`，从“0–10 分钟：确认环境”开始。
- **面试可讲的 3 个概念**：JSON 模式不等于 schema 校验；模型输出按不可信输入做边界校验；契约优先并用 `open_questions` 表达不确定性。

### 2026-12-19 D1

- **日期与学习时长**：2026-12-19；学习 30 分钟。
- **今日完成**：建立 `agent-learning` 学习档案；完成 D1 多轮对话脚本、依赖安装、真实 API 单轮和两轮上下文验证；记录实验与自检；完成提交推送（`5bf9481`、`6e364ed`）。
- **关键代码/文件路径**：`week1/day01_chat.py`、`notes/week1-day01.md`、`CLAUDE.md`、`LEARNING_PLAN.md`、`README.md`。
- **已验证/未验证**：真实 API 单轮返回“连接成功”，两轮对话正确引用“偶发读取超时”和“02:00”；`pip check`、脚本语法和离线假客户端测试通过；跨设备重建尚未验证。
- **当前阻塞**：无。
- **明日第一步**：进入 D2：JSON/Pydantic 结构化输出。
- **面试可讲的 3 个概念**：venv 与依赖隔离；配置和密钥边界；无状态 Chat API 与显式 messages 历史。
