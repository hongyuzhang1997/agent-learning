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

## 当前进度（M1：协议 + 模拟后端）

已完成，尚未接真实大模型：

- [server/protocol.py](server/protocol.py)：事件类型、Payload Pydantic 模型、Run 请求/记录模型。
- [server/store.py](server/store.py)：SQLite 运行表 + 事件日志（按 `seq` 严格递增、支持断点续传）。
- [server/mock_orchestrator.py](server/mock_orchestrator.py)：脚本化多 Agent 事件流（自动派发 / 并行 Worker / 审核退回 / 汇总）。
- [server/app.py](server/app.py)：FastAPI 路由 + SSE 流。
- [server/test_workbench.py](server/test_workbench.py)：3 个离线测试。

```bash
.venv/Scripts/python.exe -m unittest workbench.server.test_workbench -v
.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787
```

## 架构

```text
Qt/C++ 客户端（后续里程碑）
   │  REST + SSE（/api/runs, /api/runs/{id}/events）
   ▼
FastAPI 服务端（workbench.server.app）
   │
   ├─ EventStore（SQLite：runtime/workbench/workbench.db）
   └─ Orchestrator
        M1：mock_orchestrator（当前，固定事件流）
        M2：LangGraph Supervisor → Workers → Reviewer → Aggregator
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
| GET | `/api/runs?limit=20` | 最近运行列表 |
| POST | `/api/runs` | 创建运行，body：`{"project_name":"SodiumTrike-Demo","task":"生成交接摘要"}` |
| GET | `/api/runs/{run_id}` | 运行快照：`run` + 全部 `events` |
| GET | `/api/runs/{run_id}/events` | SSE 实时事件流，支持 `?after=seq` / `Last-Event-ID` |

### 快速验证（推荐）

Windows Git Bash / MSYS2 下不要直接把中文放进 `curl -d` 参数（命令行编码可能不是 UTF-8，FastAPI 会报 `There was an error parsing the body`）。用自带的小客户端最稳，它会用 Python 以 UTF-8 发送 JSON 并实时打印 SSE：

```bash
# 终端 A：启动服务
.venv/Scripts/python.exe -m uvicorn workbench.server.app:app --host 127.0.0.1 --port 8787

# 终端 B：创建运行 + 实时打印 16 个事件
.venv/Scripts/python.exe -m workbench.server.smoke_client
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

- **M1（当前）**：事件协议 + SQLite 事件日志 + FastAPI + 模拟多 Agent 后端。
- **M2**：用 LangGraph 实现真实 Supervisor → Workers → Reviewer → Aggregator，替换 mock，事件协议保持不变。
- **M3**：Qt/C++ 桌面客户端（左侧任务列表、中间主对话/计划、右侧子 Agent 时间线、审核与汇总）；需要安装 Qt 6 + CMake + 编译器（当前电脑 PATH 中没有 `cmake/qmake`）。
- **M4**：接入真实工具与状态（复用 D2 `ProjectState` / D3 tool calling）、按需加 RAG、打包与面试材料。

## 状态机（M2 目标）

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
