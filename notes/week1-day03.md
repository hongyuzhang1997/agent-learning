# Week 1 / Day 3：Tool Calling —— 让研发主脑给子对话写交接摘要

> **阅读顺序**：一、今天的主线 → 二、完整流程 → 三、核心概念 → 四、代码怎么读 → 五、动手与验收。  
> 页面版（含全部内联代码和预期输出）：`learning-plan.html#d3`。

## 一、今天的主线（先看这 300 字）

- **你的现状**：VS Code + Claude Code + 火山引擎 key，主对话拆任务、子对话执行、人工转接结果，上下文由 Claude Code 自动压缩。
- **痛点**：压缩后细节易丢；交接靠复制；子任务结果没有统一状态和校验。
- **D1 已会**：`messages` 保存多轮上下文；**D2 已会**：用 `ProjectState` 校验模型返回的 JSON。
- **D3 要做的第一块自动化**：让主脑用两个受控工具，为虚构项目 `SodiumTrike-Demo`（嵌入式 / 上位机 / App 三条线）生成一份**给下一个子对话的交接摘要**。
- **原则**：模型不能直接执行代码，它只提交 `tool_calls`（工具名 + JSON 参数）；我们的程序校验参数和路径，再执行白名单里的工具，把结果用 `role="tool"` 回发；模型继续决策直到最终答复。
- **今天最终产物**：
  - 两个工具：`get_project_status`（只读查询项目状态）和 `write_project_note`（写受控 Markdown 文件）；
  - 一个调用回路：`week1/day03_tool_calling.py`；
  - 8 个离线测试：`week1/test_tools.py`；
  - 生成文件：`runtime/outbox/handoff-sodiumtrike.md`。
- **所有内容均为虚构 Demo 场景**，不使用公司源码、内部文档、客户数据、真实设备或密钥。

## 二、先看完整流程

```text
任务：查询 SodiumTrike-Demo 当前状态，生成给下一个子对话的交接摘要，
写入 runtime/outbox/handoff-sodiumtrike.md。

Round 1  finish_reason=tool_calls
  模型申请：get_project_status({"project_name": "SodiumTrike-Demo"})
  程序：校验参数 → 读取虚构 fixture → 用 ProjectState 校验 → 返回 {"ok": true, "project": {...}}

Round 2  finish_reason=tool_calls
  模型申请：write_project_note({"filename": "handoff-sodiumtrike.md", "content": "..."})
  程序：校验文件名/内容 → 确认路径在 runtime/outbox 内 → 写文件 → 返回 saved_path

Round 3  finish_reason=stop
  模型不再调用工具 → 输出最终中文答复，总结查到的状态和写入的文件
```

模型从头到尾没有直接执行代码。**真正读文件、写文件的是 `week1/demo_tools.py`。**

生成的交接摘要大致如下（模型措辞可能略有差异）：

```markdown
# SodiumTrike-Demo 交接摘要（给下一个子对话）

## 当前阶段
联调

## 已完成
- 嵌入式：CAN 报文周期采集 Demo
- 上位机：Modbus TCP 模拟器连通
- App：任务列表接口 Mock

## 当前阻塞
- 上位机偶发读取超时（模拟场景）
- 子对话交接缺少统一摘要，上下文压缩后细节易丢失

## 下一步
1. 先生成子对话交接摘要 handoff-sodiumtrike.md
2. 补充请求耗时与异常类型日志

## 待确认问题
- 偶发超时与网络抖动的关联尚不清楚
```

## 三、核心概念（5 个）

1. **工具定义 `tools=[...]`**：告诉模型有哪些工具、每个工具做什么、参数结构是什么。模型只看到“菜单”，不执行代码。
2. **`tool_calls` 工单**：模型提交 `id` + 工具名 + JSON 参数字符串；此时还没有任何本地副作用。
3. **工具结果回传**：程序执行后追加 `role="tool"`，并带上相同的 `tool_call_id`；模型下一轮才能看到结果。
4. **调用回路**：调用模型 → 有 `tool_calls` 就执行并追加结果 → 再调用模型；没有 `tool_calls` 就拿到最终答复。用 `MAX_ROUNDS = 6` 防止死循环。
5. **安全边界**：工具名白名单、Pydantic 参数校验、文件名正则、路径限制在 `runtime/outbox`、内容长度限制；工具失败返回 `{"ok": false, "error": "..."}`，不让程序崩溃。

## 四、消息与前置知识（不跳页）

前置的 `messages`（D1）：

```python
messages = [
    {"role": "system", "content": "你是研发主脑的交接助手"},
    {"role": "user", "content": "查询 SodiumTrike-Demo 的状态"},
    {"role": "assistant", "content": "……"},
]
```

前置的 `ProjectState`（D2）：

```python
class ProjectState(BaseModel):
    project_name: str = Field(min_length=1)
    phase: Literal["启动", "联调", "验收", "暂停"]
    completed: list[str]
    blockers: list[str]
    next_steps: list[str]
    open_questions: list[str]

state = ProjectState.model_validate_json(raw_text)
```

D3 的 `messages` 在两者基础上多出：

```text
assistant { content: "", tool_calls: [{ id, type, function: { name, arguments } }] }
tool      { tool_call_id: <同一个 id>, content: "工具返回的 JSON 字符串" }
```

## 五、代码怎么读（对应页面里的 8 段内联代码）

1. **虚构数据**：`SodiumTrike-Demo` 的 6 个字段与 `ProjectState` 一致；读取后用 `ProjectState.model_validate(payload)` 校验。
2. **工具参数模型**：
   - `GetProjectStatusArgs(project_name: str)`；
   - `WriteProjectNoteArgs(filename` 匹配 `^[A-Za-z0-9][A-Za-z0-9_-]{0,60}\.md$`，`content` 1–4000 字符`)`；
   - 同一份模型既做本地校验，也生成工具的 JSON Schema。
3. **两个工具函数**：
   - `get_project_status` 只读 fixture 并返回 `ProjectState`；
   - `write_project_note` 把路径解析到 `runtime/outbox`，`is_relative_to` 检查通过后才写文件。
4. **`execute_tool`**：按工具名分发；解析/校验参数；异常统一转为 `{"ok": false, "error": ...}`。
5. **`run_tool_loop`**：调用模型；有 `tool_calls` 时追加 assistant 工单和 tool 结果；无 `tool_calls` 时返回最终文本；超过 `MAX_ROUNDS` 报错。
6. **浏览器界面**：`day03_web.py` 用标准库 HTTP 服务提供 `/api/status` 和 `/api/handoff`；`ui/day03.html` 用原生 HTML/CSS/JS 展示状态、日志、最终答复和交接摘要预览。

> 完整代码、预期日志与生成文件示例都已在 `learning-plan.html#d3` 页面内联，不需要打开其它文件。

## 六、浏览器界面（同一套工具，多一个入口）

```bash
python week1/day03_web.py
# 浏览器打开 http://127.0.0.1:8765
```

- `GET /api/status`：只读返回 `SodiumTrike-Demo` 的 ProjectState 和当前任务；
- `POST /api/handoff`：调用与 CLI 相同的 `run_tool_loop`，把模型申请的工具调用执行完，返回 `logs`、`final`、`handoff` 和 `saved_path`；
- 页面提供“生成交接摘要”“刷新项目状态”“复制摘要”按钮；服务只监听 `127.0.0.1`，不依赖前端框架，也不暴露密钥。
- 浏览器界面不是第二套逻辑，只是复用同一套工具调用回路的外壳；第 2 周换成 LangGraph 时，界面和 API 都可以继续复用。

## 七、90 分钟任务清单

### 0–10 分钟：确认环境与主线

```bash
cd /d/WorkSpace/agent-learning
git pull --ff-only
source .venv/Scripts/activate
git status --short
python week1/test_project_state.py -v
```

读页面里的主线与流程，能用自己的话说出：“模型只提交工单，程序校验并执行，结果以 `tool` 消息回传，模型继续决策。”

### 10–25 分钟：读前置知识、核心概念与代码

读页面里的「开始前要用的前置知识」「4 个核心概念」「把代码读懂」①②③，重点看：

- 两个工具的 Pydantic 参数与文件名正则；
- 为什么写入路径要限制在 `runtime/outbox`；
- `execute_tool` 如何把失败转成 `ok=false`。

### 25–40 分钟：跑 8 个离线测试

```bash
python week1/test_tools.py -v
```

预期：`Ran 8 tests` 和 `OK`。测试覆盖未知项目、未知工具、非法参数、路径穿越、空内容。

### 40–70 分钟：运行真实调用回路（CLI + 网页界面）

```bash
python week1/day03_tool_calling.py
```

观察日志中的 3 轮：`get_project_status` → `write_project_note` → 最终答复。然后查看生成文件：

```bash
cat runtime/outbox/handoff-sodiumtrike.md
```

确认文件在 `runtime/outbox/`，内容包含当前阶段、已完成、当前阻塞、下一步、待确认问题，且 `runtime/` 被 Git 忽略。

再用浏览器界面操作一次（另开一个终端）：

```bash
python week1/day03_web.py
# 浏览器打开 http://127.0.0.1:8765，点击“生成交接摘要”
```

页面会显示项目状态、三步流程、工具调用日志、最终答复和交接摘要预览；按 `Ctrl+C` 停止服务。

### 70–82 分钟：自测

回答页面文末的 6 个自检问题，能讲清：哪些内容必须来自工具返回、模型可能在哪里出错、程序在哪一层拦截、界面如何复用同一套后端。

### 82–90 分钟：记录、提交、收工

填写本文件的实验记录，更新 `PROGRESS.md`，提交推送：

```bash
git status --short
git add .
git commit -m "week1 day3: complete tool calling handoff"
git push
```

直连超时：

```bash
git -c http.curloptResolve="+github.com:443:20.205.243.166,20.6.7.17" push
```

90 分钟到点硬停。

## 验收标准

- [ ] `python week1/test_tools.py -v` 8 个测试全部通过。
- [ ] `python week1/day03_tool_calling.py` 日志中出现 `get_project_status` 和 `write_project_note` 两次工具调用。
- [ ] 生成 `runtime/outbox/handoff-sodiumtrike.md`，内容包含五个部分：当前阶段、已完成、当前阻塞、下一步、待确认问题。
- [ ] 交接摘要的每个事实都来自 `get_project_status` 的返回，没有编造。
- [ ] 浏览器打开 `http://127.0.0.1:8765` 能查看项目状态，并点击“生成交接摘要”看到日志、最终答复和摘要预览。
- [ ] 能解释 `tool_calls`、`tool_call_id`、`role="tool"`、`MAX_ROUNDS`，以及界面接口如何复用 `run_tool_loop`。
- [ ] `git status --short` 中没有 `.env` 和 `runtime/` 文件。

## 五分钟自检

1. 模型调用 `write_project_note(filename="../evil.md", ...)` 时，会在哪一层被拒绝？模型会收到什么？
2. 为什么 `role="tool"` 的消息必须带 `tool_call_id`，而且要和 assistant 的 `tool_calls[].id` 对上？
3. D3 的 `messages` 和 D1 的多轮 `messages` 有什么相同和不同？D3 结束后这些消息保存在哪里？
4. `MAX_ROUNDS` 防的是什么问题？如果没有它会怎样？
5. 如果 `get_project_status` 的结果里没有“当前阻塞”，模型应该怎么处理？为什么不能自己补一个？
6. 浏览器点击“生成交接摘要”后，后端实际做了什么？它复用了哪条链路？

## 实验记录

- 离线测试结果（`python week1/test_tools.py -v`）：
- 真实调用结果（`python week1/day03_tool_calling.py`）：
- 浏览器界面结果（`python week1/day03_web.py` → `http://127.0.0.1:8765`）：
- 工具调用链（工具名 + 参数摘要）：
- 生成的文件路径与内容摘要：
- 报错与处理（脱敏）：
- 仍不理解的点：

## 完成后粘贴进 PROGRESS.md 的接续块

```markdown
- **日期与学习时长**：____；____ 分钟（按实际填写）。
- **今日完成**：完成 D3 Tool Calling；用 `get_project_status` + `write_project_note` 生成 `SodiumTrike-Demo` 子对话交接摘要；CLI 与浏览器界面都跑通；8 个离线测试通过。
- **关键代码/文件路径**：`week1/demo_tools.py`、`week1/day03_tool_calling.py`、`week1/day03_web.py`、`week1/ui/day03.html`、`week1/test_tools.py`、`week1/fixtures/demo_projects.json`、`learning-plan.html`。
- **已验证**：8 个离线测试全部通过；真实调用完成 查询 → 写交接摘要 → 最终答复；浏览器界面能展示状态、日志、最终答复和摘要预览；非法工具、非法参数、路径穿越被拒绝；runtime 输出被 Git 忽略。
- **未验证**：其他模型/服务商兼容性；D4 状态持久化尚未开始。
- **当前阻塞**：无 / 填写脱敏后的错误信息。
- **明日第一步**：先 `git pull --ff-only`，进入 D4：项目状态记录器（把 ProjectState 保存到本地 JSON/SQLite，生成可恢复的交接状态）。
- **面试可讲的 3 个概念**：模型只生成 tool_calls 不执行代码；工具结果以 role=tool + tool_call_id 回传；工具参数与路径必须做白名单和运行时校验。
```
