# 学习进度

## 当前状态（每次会话先更新这里）

- **当前周/天**：第 1 周 / 多 Agent 工作台 + 外部教材学习路线（`study/`）已就绪
- **日期**：2026-12-24
- **已完成产物**：D1/D2 已验收；D3 Tool Calling 与交接摘要演示保留；C/S 多 Agent 工作台 **M1 后端**（协议 / SQLite 事件日志 / FastAPI+SSE / mock）、**M2 真实 LangGraph 编排**（Supervisor → 并行 Workers → Reviewer 审核退回/通过 → Aggregator，默认编排器）、**M3 Qt/C++ 客户端壳**（三栏工作台 + SSE 实时刷新 + 自动审核面板）和 **M4 第一阶段**（`ProjectStateStore` SQLite 持久化、`get_project_status_tool` / `write_handoff_tool`、图节点接入、`/api/projects` 接口）均已完成并验证；`check_env.py --smoke --client-build` 全部 PASS（9 个工作台后端测试 + 8 个 D3 测试）；**外部教材资料包 `study/`** 已按 4 周路线节选下载、分类并本地化配图（hello-agents、langchain-academy、all-in-rag、ai-agents-for-beginners、12-factor-agents、ai-agent-book），索引入口 `study/README.md`、`study/index.html`。
- **当前阻塞**：本机无；另一台电脑需运行 `workbench/scripts/setup_windows.ps1` 并让 `check_env.py --smoke --client-build` 全部 PASS；Qt 客户端的桌面手动运行（非 offscreen）待你本机打开确认。
- **当前目标**：按 `study/README.md` 的 4 周路线学习：主教材 `hello-agents` + 官方 `langchain-academy`，第 3 周 RAG 查 `all-in-rag`，第 4 周用微软课 / 12-factor / ai-agent-book 补概念与面试；旧的 D1–D3 与 `workbench/` 作为辅助实验场。
- **下一步命令**：学习入口：打开 `study/index.html` 或 `study/README.md`（第 1 周从 hello-agents 前言 + 第 4 章开始）；后端：`.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787`；客户端：`PATH="/d/Qt/6.8.3/msvc2022_64/bin:$PATH" ./runtime/workbench_client_build/Release/workbench_client.exe`；检查：`.venv/Scripts/python.exe workbench/scripts/check_env.py --smoke --client-build`

> 只有实际运行并观察到结果后，才能把对应事项改成“已验证”。

## 最新接续块

<!-- 会话结束时用最新内容替换本节；保留历史块到下方。 -->

### 2026-12-24 外部教材资料包（study/）

- **日期与学习时长**：2026-12-24；资料整理（非学习计时）____ 分钟（按实际填写）。
- **今日完成**：
  - 按确定的“主教材 + 技术主线 + 概念词典”路线，从 6 个开源仓库节选下载到 `study/` 并分类：
    - `study/hello-agents/`：中文前言、第 1–4 / 6–10 / 12 / 16 章、配图、对应 `code/`、Extra01/02；
    - `study/langchain-academy/`：官方 LangGraph 课程全部 module-0 ~ module-6；
    - `study/all-in-rag/`：第 2–4 章 + 代码 C2–C4；
    - `study/ai-agents-for-beginners/`：中文翻译全量 + 英文原课 02/04/05/07/08/10/11/12/13/18；
    - `study/12-factor-agents/`：README、content、正文配图；
    - `study/ai-agent-book/`：第 1、10 章 + 配图 + 学习建议；
  - 新增 `study/README.md`（总索引 + 4 周路线 + 勾选进度）、`study/index.html`（浅色离线路线页）、`study/SOURCES.md`（来源/commit/许可），以及各来源目录的 `README.md`；
  - `hello-agents` 与 `12-factor-agents` 的正文图片地址改写为本地相对路径，离线可读；根 `README.md` 增加资料包入口；`.gitignore` 忽略 `*.part`、`.tmp_*/`。
- **关键代码/文件路径**：
  - `study/README.md`、`study/index.html`、`study/SOURCES.md`；
  - `study/hello-agents/`、`study/langchain-academy/`、`study/all-in-rag/`、`study/ai-agents-for-beginners/`、`study/12-factor-agents/`、`study/ai-agent-book/`；
  - 根 `README.md`、`.gitignore`。
- **已验证/未验证**：
  - 已验证：资料包共 828 个文件、约 115 MB；自动检查本地链接（自建索引/README/HTML 链接全部存在）；扫描无真实密钥模式（只有上游 `.env.example` 占位文件）；配图引用已在 `hello-agents` 与 `12-factor-agents` 中本地化且目标存在；已提交并推送 GitHub。
  - 未验证：没有逐门运行课程代码；上游未收录章节的链接（如微软其他英文课、hello-agents 第 5/11/13–15 章）会指向缺失文件，需要时回上游看；课程代码默认模型配置（OpenAI/Anthropic/Azure）尚未适配到本地火山/DeepSeek 接口。
- **当前阻塞**：无。
- **下次第一步**：在另一台电脑 `git pull --ff-only`，打开 `study/index.html` 或 `study/README.md`；第 1 周从 `study/hello-agents/docs/前言.md` 和 `study/hello-agents/docs/chapter4/第四章 智能体经典范式构建.md` 开始，跑 `study/hello-agents/code/chapter4/ReAct.py`，把 3 个没懂的点发来验收。
- **面试可讲的 3 个概念**：
  1. `Agent = Model + Harness`：模型是驾驶者，Harness（上下文、工具、控制流、状态）是载具；工作台的 Supervisor/Worker/Reviewer/Aggregator 就是自建 Harness。
  2. ReAct 循环：Thought → Action（`tool_calls`）→ Observation（`role="tool"` 回传）；对应 D3 的工具回调和 `week1/day03_tool_calling.py`。
  3. LangGraph State / Reducer / `Send`：状态契约 + 归并函数 + 并行分发；对应 `WorkbenchState`、`operator.add`、并行 Worker 与 Reviewer 退回回路。

### 2026-12-24 资料包生成前（2026-12-23 M4 第一阶段）

- **日期与学习时长**：2026-12-23；M4 第一阶段搭建 ____ 分钟（按实际填写）；D2 已记 120 分钟；D3 学习时长待完成后填写。
- **今日完成**：
  - **M4 第一阶段：接入 D2 `ProjectState` 持久化与受控工具**：
    - 新增 `workbench/server/project_store.py`：SQLite `project_states` 表，首次从 `week1/fixtures/demo_projects.json` 校验并种子化，提供 `save/get/list`，未知项目抛 `ProjectNotFoundError`；
    - 新增 `workbench/server/tools.py`：`get_project_status_tool` 与 `write_handoff_tool`（限制在 `runtime/outbox`，拒绝空摘要与路径穿越）；
    - 改造 `workbench/server/langgraph_orchestrator.py`：Supervisor/Worker/Reviewer/Aggregator 都通过工具读取项目状态，Aggregator 通过 `write_handoff_tool` 写 `handoff-sodiumtrike.md`；`run_langgraph` 启动前校验项目存在；
    - 改造 `workbench/server/app.py`：新增 `GET /api/projects`、`GET /api/projects/{project_name}`，创建运行时传入 `ProjectStateStore`；
    - 新增 `test_project_store.py`，更新 `test_langgraph_orchestrator.py` 与 `check_env.py`；
  - （前序同日）M1 协议与模拟后端、M2 真实 LangGraph 编排、M3 Qt/C++ 客户端壳；安装 `langgraph 1.3.6` / `langchain-openai 1.8.11`、`fastapi 0.168.4` / `uvicorn 0.58.0`；安装 Qt 6.8.3 MSVC 2022 64-bit 到 `D:\Qt\6.8.3\msvc2022_64`；新增 `smoke_client.py`、`workbench/README.md`、`qt_smoke/`、`check_env.py`、`setup_windows.ps1`。
- **关键代码/文件路径**：
  - `workbench/server/project_store.py`、`tools.py`、`test_project_store.py`。
  - `workbench/server/langgraph_orchestrator.py`、`test_langgraph_orchestrator.py`、`app.py`。
  - `workbench/server/protocol.py`、`store.py`、`mock_orchestrator.py`、`test_workbench.py`、`smoke_client.py`。
  - `workbench/client-qt/CMakeLists.txt`、`main.cpp`、`mainwindow.h`、`mainwindow.cpp`。
  - `workbench/qt_smoke/`、`workbench/scripts/check_env.py`、`setup_windows.ps1`、`workbench/README.md`、`requirements.txt`、`.env.example`。
- **已验证/未验证**：
  - 已验证：`python -m unittest workbench.server.test_workbench workbench.server.test_langgraph_orchestrator workbench.server.test_project_store -q` → 9 tests OK；`check_env.py --smoke --client-build` 本机全部 PASS（9 个工作台测试 + 8 个 D3 测试 + Qt smoke + Qt client 构建）；真实后端（`WORKBENCH_DB_PATH=runtime/workbench/m4-real.db`，端口 8790）`GET /api/projects/SodiumTrike-Demo` 返回 `phase=联调`、2 个阻塞项，`smoke_client` 真实运行完成（3 个任务并行、全部一次 pass、聚合完成并写入 `runtime/outbox/handoff-sodiumtrike.md`）；离线测试覆盖并行 Worker、revise 退回与二次通过、reject 失败、项目种子/跨实例持久化、未知项目 404、工具路径与空摘要拒绝。
  - 未验证：真实模型下的 revise 分支（当前真实运行 3 个任务一次全 pass；revise/reject 由 fake runtime 离线测试覆盖）；Qt 客户端在正常桌面窗口下的手动操作；另一台电脑环境（运行 `setup_windows.ps1` 并贴 `check_env.py --smoke --client-build` 输出）；项目状态写回/更新接口与按需 RAG 尚未实现。
- **当前阻塞**：本机无；另一台电脑环境待按 README 安装并验证。
- **下次第一步**：先 `git pull --ff-only`；启动后端 `python -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787` 和 Qt 客户端手动开界面确认；然后继续 M4：按需加 RAG、项目状态更新写回、真实工具扩展、打包与面试材料。
- **面试可讲的 3 个概念**：
  1. 状态契约与持久化：D2 的 `ProjectState` 用 Pydantic 校验后落 SQLite，所有 Agent 节点通过受控工具读取，避免“模型自由发挥”的状态漂移。
  2. 受控工具边界：工具是白名单函数，参数经校验；写文件工具限制在 `runtime/outbox`，拒绝空内容和路径穿越（对应 D3 Tool Calling 原则）。
  3. C/S + 事件驱动：Qt 客户端只消费 SSE 事件协议（`seq` / `Last-Event-ID` 断点续传），服务端替换编排器（mock ↔ LangGraph）而协议不变；Reviewer 结构化审核 + `revise` 退回形成自动质量回路。

## 历史接续块

### 2026-12-23 M1–M3 工作台骨架

- **日期与学习时长**：2026-12-23；本次搭建工作台骨架 ____ 分钟（按实际填写）；D2 已记 120 分钟；D3 学习时长待完成后填写。
- **今日完成**：
  - 根据反馈调整主项目方向为 Trae 风格多 Agent 工作台（C/S，Qt/C++ + FastAPI/LangGraph），第一版聚焦多 Agent 工作台，不做完整 IDE；
  - 新增 M1 协议与模拟后端：`workbench/server/protocol.py`、`store.py`、`mock_orchestrator.py`、`app.py`、`test_workbench.py`、`smoke_client.py`、`workbench/README.md`；
  - 安装 `fastapi 0.168.4` / `uvicorn 0.58.0`；修复 Git Bash 下 curl 中文编码问题，新增 `smoke_client` 并验证 16 个 SSE 事件；
  - 安装 Qt 6.8.3 MSVC 2022 64-bit 到 `D:\Qt\6.8.3\msvc2022_64`（`qtbase` + `qttools`）；新增 `workbench/qt_smoke/`、`workbench/scripts/check_env.py`、`setup_windows.ps1`；
  - 新增 M3 Qt/C++ 客户端壳：`workbench/client-qt/`（CMake + Qt Widgets + Qt Network），左中右三栏工作台，SSE 实时刷新，支持 `--api-base`/`--auto-run`/`--screenshot`；
  - 完成 M2 真实 LangGraph 编排：`workbench/server/langgraph_orchestrator.py`（`StateGraph`: supervisor_plan → `Send` 并行 worker → reviewer → revise 退回 / pass 汇总 / reject 失败；`operator.add` 归并结果；`MAX_ATTEMPTS=2`；`LangChainRuntime` 用 `ChatOpenAI.with_structured_output` 调 `.env` 模型；Aggregator 写 `runtime/outbox/handoff-sodiumtrike.md`），并新增 `test_langgraph_orchestrator.py`；
  - 安装 `langgraph 1.3.6` / `langchain-openai 1.8.11` 并写入 `requirements.txt`；`app.py` 默认 `langgraph`，`WORKBENCH_ORCHESTRATOR=mock` 可切 mock；新增 `WORKBENCH_LLM_TIMEOUT_SECONDS`（默认 120 秒）；
  - 更新 README / CLAUDE / PROGRESS；保留 D3 Tool Calling 与本地网页作为工具调用基础和演示。
- **关键代码/文件路径**：
  - `workbench/server/langgraph_orchestrator.py`、`test_langgraph_orchestrator.py`。
  - `workbench/client-qt/CMakeLists.txt`、`main.cpp`、`mainwindow.h`、`mainwindow.cpp`。
  - `workbench/server/protocol.py`、`store.py`、`mock_orchestrator.py`、`app.py`、`test_workbench.py`、`smoke_client.py`、`workbench/README.md`。
  - `workbench/qt_smoke/`、`workbench/scripts/check_env.py`、`setup_windows.ps1`、`requirements.txt`、`.env.example`。
- **已验证/未验证**：
  - 已验证：`check_env.py --smoke --client-build` 本机全部 PASS（含 langgraph 依赖、6 个后端测试、8 个 D3 测试、Qt smoke、Qt client）；离线 LangGraph 测试覆盖并行 Worker、revise 退回与二次通过、reject 失败、API 集成；真实模型 LangGraph 端到端 40.9 秒完成（3 个子任务并行、3 次自动审核、聚合完成并生成交接摘要）；Qt 客户端 `--auto-run --screenshot` 对接真实 LangGraph 后端（8789）退出码 0，截图显示真实计划/时间线/审核/汇总。
  - 未验证：真实模型下的 revise 分支（当前真实运行 3 个任务一次全 pass；revise/reject 由 fake runtime 离线测试覆盖）；Qt 客户端在正常桌面窗口下的手动操作；另一台电脑环境（运行 `setup_windows.ps1` 并贴 `check_env.py --smoke --client-build` 输出）；`setup_windows.ps1` 未在本机直接执行（自动模式禁止 `-ExecutionPolicy Bypass`，等价手动检查已全部通过）。
- **当前阻塞**：本机无；另一台电脑环境待按 README 安装并验证。
- **下次第一步**：先 `git pull --ff-only`；启动后端 `python -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787` 和 Qt 客户端手动开界面确认；然后进入 M4：接入真实项目工具、`ProjectState` 持久化、按需 RAG、打包与面试材料。
- **面试可讲的 3 个概念**：
  1. C/S 解耦：客户端只消费事件协议（SSE / 快照），不嵌入 Agent 逻辑；服务端可把 mock orchestrator 替换为 LangGraph 而协议不变。
  2. 事件驱动 + `seq` / `Last-Event-ID`：每个事件有 `run_id`、`seq`、`type`、`payload`，支持重连回放与断点续传。
  3. 自动审核回路：Reviewer 输出结构化 `decision / issues / required_changes`；`revise` 退回 Worker（`attempt+1`，有重试上限），`pass` 才进入 Aggregator。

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
