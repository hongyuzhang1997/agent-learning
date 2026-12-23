# Multi-Agent Workbench（Trae 风格 C/S 工作台）

目标：做一个 **Qt/C++ 桌面客户端 + Python FastAPI/LangGraph 服务端** 的多 Agent 工作台：

- 主对话提交任务；
- Supervisor 自动拆解子任务并派发给多个 Worker；
- Reviewer 自动审核每个子任务的输出，不通过就带反馈退回 Worker 修订；
- Aggregator 汇总通过审核的结果；
- 客户端实时看到计划、子 Agent 状态、审核结果和最终汇总。

第一版聚焦“多 Agent 工作台”，不做完整 IDE（文件树/编辑器/终端后续再加）。

> 所有示例均为虚构数据（`SodiumTrike-Demo`），不使用公司源码、内部文档、客户数据或密钥。
> D3 的 `week1/day03_web.py` 只是工具调用演示页；本目录开始才是主项目。

## 环境与两台电脑同步（Qt / C++ 客户端前置）

当前这台电脑已验证可用：

| 组件 | 当前版本 / 路径 |
| --- | --- |
| Python | 3.13.9（仓库 `.venv`） |
| Visual Studio | Visual Studio 18 Community（含 C++ 工具链，MSVC 14.51.36231） |
| CMake / Ninja | VS 自带 CMake 4.3.1 / Ninja 1.13.2（由 `vswhere` 自动发现） |
| Qt | Qt 6.8.3 MSVC 2022 64-bit，`D:\Qt\6.8.3\msvc2022_64`（`qtbase` + `qttools`） |
| Python 依赖 | `pip install -r requirements.txt`；`fastapi 0.168.4`、`uvicorn 0.58.0` 等 |

### 在任意一台 Windows 电脑上一键检查

从仓库根目录运行（PowerShell 或 Git Bash 都可以）：

```powershell
.\.venv\Scripts\python.exe .\workbench\scripts\check_env.py --smoke --client-build
```

它会依次检查 Python/依赖、Visual Studio MSVC、CMake/Ninja、Qt 6、后端测试和 D3 测试，编译运行 `workbench/qt_smoke`，并编译 `workbench/client-qt`。全部 PASS 才算这台电脑具备测试环境；退出码 0。

### 另一台电脑首次安装

前置条件：已安装 Python 3.11+；已安装 Visual Studio 2022/2026 的“使用 C++ 的桌面开发”工作负载（或 Build Tools）。CMake/Ninja 使用 VS 自带的，不需要单独装。

在仓库根目录、普通 PowerShell 中运行（会自动创建 `.venv`、安装依赖，缺少 Qt 时用 `aqtinstall` 下载 Qt 6.8.3 到 `D:\Qt`，然后跑完整检查）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\workbench\scripts\setup_windows.ps1 -QtRoot D:\Qt
```

- 没有 D 盘时改成 `-QtRoot C:\Qt`。
- 如果 PowerShell 执行策略不允许，也可以先运行 `Set-ExecutionPolicy -Scope Process Bypass`，再执行脚本；或者按下面手动命令安装。
- 如果电脑没有 Visual Studio C++ 工具链，脚本会停下并提示；可先执行 `winget install Microsoft.VisualStudio.2022.BuildTools` 并勾选 C++ 工作负载。

手动等价命令：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt aqtinstall
.\.venv\Scripts\python.exe -m aqt install-qt windows desktop 6.8.3 win64_msvc2022_64 -O D:\Qt --archives qtbase qttools
.\.venv\Scripts\python.exe .\workbench\scripts\check_env.py --qt-root D:\Qt\6.8.3\msvc2022_64 --smoke --client-build
```

> Qt 约 375 MB，安装在仓库外（`D:\Qt` 或 `C:\Qt`），不进 Git。
> 可选环境变量：`QT_ROOT`（Qt 目录）、`WORKBENCH_DB_PATH`、`WORKBENCH_MOCK_DELAY_SECONDS`。
> 换电脑后先 `git pull --ff-only`，重建 `.venv` 和 `.env`，再跑 `check_env.py --smoke --client-build`；只有全部 PASS 才继续写客户端。

### Qt 冒烟工程

`workbench/qt_smoke/` 是最小 Qt Widgets + Qt Network 工程，用来证明工具链真的能编译、链接、运行：

```bash
cmake -S workbench/qt_smoke -B runtime/qt_smoke_build \
  -G "Visual Studio 18 2026" -A x64 \
  -DCMAKE_PREFIX_PATH="D:/Qt/6.8.3/msvc2022_64"
cmake --build runtime/qt_smoke_build --config Release
PATH="/d/Qt/6.8.3/msvc2022_64/bin:$PATH" QT_QPA_PLATFORM=offscreen \
  ./runtime/qt_smoke_build/Release/workbench_qt_smoke.exe
```

其他电脑如果是 VS 2022，把生成器改为 `"Visual Studio 17 2022"`；直接跑 `check_env.py --smoke --client-build` 会自动选择本机最新的 VS 生成器。

## 当前进度（M1 后端 + M2 LangGraph + M3 Qt 客户端壳 + M4 第一阶段）

已完成：

- [server/protocol.py](server/protocol.py)：事件类型、Payload Pydantic 模型、Run 请求/记录模型。
- [server/store.py](server/store.py)：SQLite 运行表 + 事件日志（按 `seq` 严格递增、支持断点续传）。
- [server/mock_orchestrator.py](server/mock_orchestrator.py)：M1 脚本化事件流（快速确定性演示；`WORKBENCH_ORCHESTRATOR=mock`）。
- [server/project_store.py](server/project_store.py)：**M4 项目状态持久化**——SQLite `project_states` 表，首次从 `week1/fixtures/demo_projects.json` 校验并种子化；按项目名 `get/save/list`，复用 D2 的 `ProjectState` 契约。
- [server/tools.py](server/tools.py)：**M4 受控工具**——`get_project_status_tool`（读取项目状态）、`write_handoff_tool`（只允许写入 `runtime/outbox`，拒绝空摘要与路径穿越）。
- [server/langgraph_orchestrator.py](server/langgraph_orchestrator.py)：**M2/M4 真实 LangGraph 编排（默认）**——Supervisor 规划 → `Send` 并行 Workers → Reviewer 结构化审核（`revise` 退回、`reject` 失败）→ Aggregator 汇总并写 `handoff-sodiumtrike.md`；Supervisor/Worker/Reviewer/Aggregator 均通过工具读取 `ProjectState`，Aggregator 通过 `write_handoff_tool` 落盘。
- [server/app.py](server/app.py)：FastAPI 路由 + SSE 流；`WORKBENCH_ORCHESTRATOR=langgraph|mock` 选择编排器；新增项目状态查询接口。
- 离线测试 9 个：`test_workbench.py`（3 个：协议/存储/mock API）、`test_langgraph_orchestrator.py`（3 个：并行/修订/聚合、reject 失败、API + `/api/projects`）、`test_project_store.py`（3 个：种子与持久化、未知项目、工具路径与空摘要拒绝）。

实测记录：

- M2 真实模型：3 个子任务并行 → 3 次自动审核 → 汇总完成（约 40.9 秒），`runtime/outbox/handoff-sodiumtrike.md` 已生成。
- M4 真实后端（`WORKBENCH_DB_PATH=runtime/workbench/m4-real.db`）：`GET /api/projects/SodiumTrike-Demo` 返回 `phase=联调` 和 2 个阻塞项；`smoke_client` 完成一次真实 LangGraph 运行（3 任务并行、全部一次 pass、聚合完成并写 handoff 文件）。
- 默认模型超时 `WORKBENCH_LLM_TIMEOUT_SECONDS=120`（与 D3 的 30 秒分开）。

```bash
.venv/Scripts/python.exe -m unittest workbench.server.test_workbench workbench.server.test_langgraph_orchestrator workbench.server.test_project_store -v
.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787
```

## 当前进度（M3：Qt/C++ 客户端壳）

已实现，直接对接同一套事件协议（默认 M2 LangGraph；可切 mock），Qt Widgets + Qt Network，C++17：

- [client-qt/main.cpp](client-qt/main.cpp)、[client-qt/mainwindow.h](client-qt/mainwindow.h)、[client-qt/mainwindow.cpp](client-qt/mainwindow.cpp)、[client-qt/CMakeLists.txt](client-qt/CMakeLists.txt)
- 三栏工作台布局：
  - 左侧：运行记录列表 + 刷新
  - 中间：主任务输入、`开始运行`、计划与子任务表（任务/标题/Agent/依赖/状态）、汇总结果
  - 右侧：子 Agent 时间线（SSE 实时刷新，带颜色区分）+ 自动审核面板（PASS / REVISE / REJECT、score、问题与修改要求）
- `--auto-run --screenshot <path>`：无头冒烟模式，自动创建一次运行、接收 SSE、完成后截图并退出。

### 构建 Qt 客户端

```bash
cmake -S workbench/client-qt -B runtime/workbench_client_build \
  -G "Visual Studio 18 2026" -A x64 \
  -DCMAKE_PREFIX_PATH="D:/Qt/6.8.3/msvc2022_64"
cmake --build runtime/workbench_client_build --config Release
```

### 运行客户端

终端 A 启动后端：

```bash
.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787
```

终端 B（Git Bash，需要把 Qt 的 bin 加入 PATH）：

```bash
PATH="/d/Qt/6.8.3/msvc2022_64/bin:$PATH" \
  ./runtime/workbench_client_build/Release/workbench_client.exe
```

PowerShell：

```powershell
$env:PATH = "D:\Qt\6.8.3\msvc2022_64\bin;" + $env:PATH
.\runtime\workbench_client_build\Release\workbench_client.exe
```

无头自动冒烟（不需要桌面窗口）：

```bash
PATH="/d/Qt/6.8.3/msvc2022_64/bin:$PATH" QT_QPA_PLATFORM=offscreen \
  ./runtime/workbench_client_build/Release/workbench_client.exe \
  --api-base http://127.0.0.1:8787 --auto-run \
  --screenshot runtime/workbench/client-smoke.png
```

> 独立分发前可执行 `windeployqt` 把 Qt DLL 拷到 exe 旁边；开发阶段直接把 Qt `bin` 加进 PATH 即可。

## 架构

```text
Qt/C++ 客户端（workbench/client-qt，M3 壳已实现）
   │  REST + SSE（/api/runs, /api/runs/{id}/events）
   ▼
FastAPI 服务端（workbench.server.app）
   │
   ├─ EventStore（SQLite：runtime/workbench/workbench.db）
   ├─ ProjectStateStore（同库 project_states 表；D2 ProjectState 契约；/api/projects）
   ├─ tools.py（get_project_status_tool / write_handoff_tool，受控落盘 runtime/outbox）
   └─ Orchestrator
        M1：mock_orchestrator（WORKBENCH_ORCHESTRATOR=mock，快速确定性演示）
        M2/M4：langgraph_orchestrator（默认）：Supervisor → Workers → Reviewer → Aggregator
```

## 事件协议（SSE 的 `event:` 与 `data.type` 一致）

| 事件 | 作用 | 关键字段 |
| --- | --- | --- |
| `run.started` | 运行开始 | `project_name`, `task` |
| `plan.created` | Supervisor 自动拆解任务 | `tasks[{task_id,title,agent,depends_on}]` |
| `agent.started` | 子 Agent 开始执行 | `task_id`, `agent`, `attempt`, `note` |
| `agent.output` | 子 Agent 产出 | `task_id`, `agent`, `attempt`, `summary` |
| `review.result` | 自动审核结论 | `task_id`, `decision: pass/revise/reject`, `score`, `issues`, `required_changes` |
| `aggregation.completed` | 汇总完成 | `summary`, `accepted_task_ids`, `artifacts` |
| `run.completed` | 运行结束 | `summary`, `tasks_total`, `attempts_total`, `revisions`, `artifacts` |
| `run.failed` | 运行失败 | `error` |

每个 SSE 帧包含 `id: {seq}`，客户端重连时可带 `Last-Event-ID` 或 `?after=seq` 续传；也可以用 `GET /api/runs/{run_id}` 获取完整快照。

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/projects` | 已持久化项目状态列表 |
| GET | `/api/projects/{project_name}` | 读取单个项目的 `ProjectState`（未知项目 404） |
| GET | `/api/runs?limit=20` | 最近运行列表 |
| POST | `/api/runs` | 创建运行，body：`{"project_name":"SodiumTrike-Demo","task":"生成交接摘要"}` |
| GET | `/api/runs/{run_id}` | 运行快照：`run` + 全部 `events` |
| GET | `/api/runs/{run_id}/events` | SSE 实时事件流，支持 `?after=seq` / `Last-Event-ID` |

### 快速验证（推荐）

Windows Git Bash / MSYS2 下不要直接把中文放进 `curl -d` 参数（命令行编码可能不是 UTF-8，FastAPI 会报 `There was an error parsing the body`）。用自带的小客户端最稳，它会用 Python 以 UTF-8 发送 JSON 并实时打印 SSE：

```bash
# 终端 A：启动服务（默认使用 M2 LangGraph + .env 中的大模型）
.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787

# 终端 B：创建运行 + 实时打印事件（真实模型约 40 秒）
.venv/Scripts/python.exe -m workbench.server.smoke_client
```

想快速看 16 个固定事件（不调用大模型），用 mock：

```bash
WORKBENCH_ORCHESTRATOR=mock .venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787
```

指定已有运行或重新看事件：

```bash
.venv/Scripts/python.exe -m workbench.server.smoke_client --run-id <真实run_id>
.venv/Scripts/python.exe -m workbench.server.smoke_client --run-id <真实run_id> --after 10
```

### curl 写法（备选）

如果需要用 curl，先把 UTF-8 JSON 写进文件，或使用 `\uXXXX` 转义（不要在 Git Bash 命令行里直接写中文）：

```bash
# 方式 1：Unicode 转义（ASCII-only 参数）
curl -sS -X POST http://127.0.0.1:8787/api/runs \
  -H "Content-Type: application/json" \
  -d '{"project_name":"SodiumTrike-Demo","task":"\u751f\u6210\u4ea4\u63a5\u6458\u8981"}'

# 方式 2：Python 写 UTF-8 文件，再 --data-binary
.venv/Scripts/python.exe -c "import json,pathlib; pathlib.Path('runtime/workbench/payload.json').write_text(json.dumps({'project_name':'SodiumTrike-Demo','task':'\u751f\u6210\u4ea4\u63a5\u6458\u8981'}, ensure_ascii=False), encoding='utf-8')"
curl -sS -X POST http://127.0.0.1:8787/api/runs \
  -H "Content-Type: application/json" \
  --data-binary @runtime/workbench/payload.json
```

拿到真实 `run_id` 后（不要保留 `<run_id>` 尖括号，bash 会把它当成输入重定向）：

```bash
curl -N "http://127.0.0.1:8787/api/runs/<真实run_id>/events"
```

## 里程碑

- **M1（完成）**：事件协议 + SQLite 事件日志 + FastAPI + 模拟多 Agent 后端。
- **M2（完成）**：真实 LangGraph StateGraph：Supervisor 规划、`Send` 并行 Workers、Reviewer 结构化审核（revise 退回 / reject 失败，最多 2 次）、Aggregator 汇总；`LangChainRuntime` 调用 `.env` 中的 OpenAI 兼容模型；事件协议不变。
- **M3（壳完成）**：Qt/C++ 桌面客户端（运行记录、任务输入、计划表、子 Agent 时间线、自动审核、汇总）；已用 mock 和 offscreen 自动冒烟联调。
- **M4（进行中）**：第一阶段已完成——D2 `ProjectState` SQLite 持久化（`project_store.py`）、受控工具（`tools.py`）、图节点接入与 `/api/projects` 接口；下一步按需加 RAG、项目状态更新写入、打包与面试材料。

## 状态机（M2 已实现，见 server/langgraph_orchestrator.py）

```text
START → supervisor_plan
             │ Send(subtasks)
             ▼
        worker agents（可并行）
             │
             ▼
        reviewer（Pydantic 结构化审核结论）
          ├─ pass   → aggregator → END
          ├─ revise → 带 required_changes 退回 worker（attempt+1，最多 N 次）
          └─ reject → run.failed / 人工介入
```
