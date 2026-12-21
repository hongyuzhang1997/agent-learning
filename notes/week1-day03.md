# Week 1 / Day 3：Tool Calling —— 让模型从“会说”变成“会办事”

> **阅读顺序很重要**：先读“一、今天的主线”和“二、完整流程”，再读“三、核心概念”，最后才看代码。语法和 API 只是完成这条线的工具；卡住时先回到主线问：这一步在整条链路里负责什么？

## 一、今天的主线（先看这 300 字）

- **D1 解决了什么**：模型能多轮对话；`messages` 历史由调用方维护。
- **D2 解决了什么**：模型输出不可信；用 `ProjectState` 把 JSON 校验成程序可信的对象。
- **留下的问题**：模型仍然只能“说”或“返回数据”，它不能真的查询我们的系统，也不能真的写本地文件——它没有权限执行本地代码。
- **D3 要解决什么**：给模型一份本地“工具菜单”。模型不能直接执行工具，只能返回一个 `tool_calls` 请求（工具名 + JSON 参数）；我们的 Python 程序先校验参数，再执行白名单里的函数，最后把结果以 `role="tool"` 的消息发回给模型；模型看到结果后决定下一步，直到给出最终答复。
- **今天最终产物**：
  - 两个工具：`get_project_status`（只读查询 Demo-Gateway 当前状态，复用 D2 的 `ProjectState`）和 `write_project_note`（把 Markdown 写入受控目录 `runtime/outbox/`）；
  - 一个循环：`week1/day03_tool_calling.py`，自动跑完“查询 → 写文件 → 最终答复”；
  - 8 个离线测试：`week1/test_tools.py`。
- **一句话类比**：模型是“调度员”，只能填工单；我们的程序是“执行器”，只执行白名单里的工具，并且先验证参数和路径。

## 二、先看完整流程（先不写代码）

下面是 `python week1/day03_tool_calling.py` 的真实运行轨迹（实际输出会因模型措辞略有差异）：

```text
任务：请先查询 Demo-Gateway 的当前状态，再根据查询结果生成一份简明的明日行动清单，
并写入文件 demo-gateway-next-step.md。

Round 1
  模型返回：finish_reason = tool_calls
  tool_calls[0]：get_project_status({"project_name": "Demo-Gateway"})
  程序：
    1. 校验参数（GetProjectStatusArgs）
    2. 读取 week1/fixtures/demo_projects.json，并用 ProjectState 校验
    3. 返回：{"ok": true, "project": {...}}
  messages 追加：assistant(tool_calls) + tool(tool_call_id=call_xxx, content=...)

Round 2
  模型返回：finish_reason = tool_calls
  tool_calls[0]：write_project_note({
      "filename": "demo-gateway-next-step.md",
      "content": "# Demo-Gateway 明日行动清单 ..."
  })
  程序：
    1. 校验文件名（只能字母数字下划线连字符 + .md）和内容长度
    2. 确认目标路径仍在 runtime/outbox 内，再写入文件
    3. 返回：{"ok": true, "saved_path": "runtime/outbox/demo-gateway-next-step.md"}
  messages 追加：assistant(tool_calls) + tool(tool_call_id=call_yyy, content=...)

Round 3
  模型返回：finish_reason = stop（不再调用工具）
  输出最终中文答复：总结查到的状态和写入的文件。
```

**注意：模型从头到尾没有直接执行任何代码。** 它只提交了两个“工单”，真正读文件、写文件的是 `week1/demo_tools.py`。

## 三、核心概念（先懂这 5 个，再看代码）

### 1. 工具定义（Tool Definition）

我们通过 `tools=[...]` 告诉模型“有哪些工具、每个工具做什么、参数长什么样”。这就像给调度员一张菜单。当前有两个工具：

- `get_project_status(project_name: str)`：只读查询项目状态；
- `write_project_note(filename: str, content: str)`：写受控 Markdown 文件。

工具的参数用 Pydantic 模型定义，再转换成 JSON Schema 传给模型；同一份参数模型也用于本地校验，避免“菜单”和“执行”不一致。

### 2. `tool_calls`：模型提交的“工单”

当模型决定使用工具时，响应里的 `message.tool_calls` 会包含：

```text
id:        call_xxx            ← 本次调用的唯一编号
type:      "function"
function.name: "get_project_status"
function.arguments: "{\"project_name\": \"Demo-Gateway\"}"   ← JSON 字符串
```

此时**还没有任何本地副作用**；只是模型说“我想调用这个工具，参数是这些”。

### 3. 工具结果回传：`role="tool"` + 相同的 `tool_call_id`

程序执行工具后，往 `messages` 追加一条工具消息：

```python
{
    "role": "tool",
    "tool_call_id": call.id,   # 必须对应前面 assistant.tool_calls 里的 id
    "content": result_json,    # 工具返回的 JSON 字符串
}
```

同时，之前那条 assistant 消息必须以带 `tool_calls` 的形式追加进历史，否则模型不知道这个 `tool_call_id` 从哪来。下一轮请求会把完整历史再发给模型。

### 4. 工具调用回路（Loop）

```text
调用模型 → 有 tool_calls？
  ├─ 有：追加 assistant(tool_calls)
  │      逐个执行工具 → 追加 tool 结果
  │      → 继续下一轮调用模型
  └─ 没有：拿到最终文本 → 结束
```

加一个 `MAX_ROUNDS = 6` 上限，防止模型反复调用工具导致死循环或费用失控。

### 5. 安全边界：模型给的参数也是不可信输入

模型可能给错参数，也可能被诱导尝试危险操作，所以程序必须自己做边界：

- **工具名白名单**：只认识 `get_project_status` / `write_project_note`，未知工具返回错误；
- **参数 Pydantic 校验**：缺字段、多字段、类型错、非法 JSON 都拒绝；
- **文件名规则**：只允许 `^[A-Za-z0-9][A-Za-z0-9_-]{0,60}\.md$`，拒绝 `/`、`..`、非 `.md`；
- **目录限制**：解析后的路径必须仍在 `runtime/outbox` 内；
- **内容长度限制**：1–4000 字符；
- **错误回传给模型**：工具失败返回 `{"ok": false, "error": "..."}`，不直接让程序崩溃。

> 和 D2 的关系：D2 是“模型返回 JSON → 校验 → 得到可信 `ProjectState`”；D3 是“模型要求执行工具 → 校验参数与边界 → 真正执行”。两层都遵循同一个原则：**模型输出不可信，入口先校验**。

## 四、消息序列对比（D1 / D2 / D3 连起来看）

```text
D1 多轮对话：
  messages = [system, user1, assistant1, user2, assistant2, ...]
  → 维护的是“聊天历史”

D2 结构化抽取：
  messages = [system, user]  （每次临时构造，单轮）
  → 模型返回 JSON → ProjectState；没有 tool 消息

D3 Tool Calling：
  messages = [
    system,
    user,
    assistant(content="", tool_calls=[{id, name, arguments}]),
    tool(tool_call_id=id, content=结果JSON),
    assistant(tool_calls=[...]),
    tool(tool_call_id=..., content=...),
    assistant(content="最终答复")
  ]
  → 维护的是“本次任务中的模型/工具交互历史”，仍在内存里，不落盘
```

## 五、再拆代码（按阅读顺序）

### 1. `week1/fixtures/demo_projects.json`

虚构项目数据。字段与 D2 的 `ProjectState` 完全对应：`project_name / phase / completed / blockers / next_steps / open_questions`。这是为了让你看到：**D2 的契约在 D3 直接复用**。

### 2. `week1/demo_tools.py`

- `GetProjectStatusArgs` / `WriteProjectNoteArgs`（L25–L37）：工具参数的 Pydantic 契约；
- `get_project_status()`（L44–L51）：按项目名读取 fixture，并用 `ProjectState.model_validate` 校验；
- `write_project_note()`（L52–L69）：限制目标路径在 `runtime/outbox` 内，再写文件；
- `build_tool_definitions()`（L70–L91）：把参数模型转成 JSON Schema，生成传给模型的 `tools` 列表；
- `execute_tool()`（L101 起）：按工具名分发、校验参数、捕获错误并返回 JSON 字符串。

### 3. `week1/day03_tool_calling.py`

- `to_assistant_message()`（L46–L65）：把 SDK 的 assistant 消息转成可追加的字典，保留 `tool_calls`；
- `run_tool_loop()`（L66–L104）：核心循环：
  1. 调用模型并带上 `tools`；
  2. 有 `tool_calls` → 追加 assistant 消息 → 逐个执行 → 追加 `role="tool"` 消息 → 下一轮；
  3. 没有 `tool_calls` → 返回最终文本；
  4. 超过 `MAX_ROUNDS` → 报错停止。
- `main()`（L105 起）：读取 `.env` 配置，运行演示任务并打印输出目录。

### 4. `week1/test_tools.py`

8 个离线测试（不调用模型），覆盖：

- 工具定义里恰好有两个工具；
- 查询 Demo-Gateway 返回能通过 `ProjectState` 的合法状态；
- 未知项目、未知工具、非法参数都返回 `ok=false`；
- 合法文件写入成功；
- 路径穿越、子目录、绝对路径、非 `.md` 文件名被拒绝，且不产生文件；
- 空白内容被拒绝。

## 六、90 分钟任务清单

### 0–10 分钟：确认环境与主线

```bash
cd /d/WorkSpace/agent-learning
git pull --ff-only
source .venv/Scripts/activate
git status --short
python week1/test_project_state.py -v
```

先读本文的“一、今天的主线”和“二、完整流程”，能用自己的话说出：

> 模型只提交工具调用请求；程序校验并执行；结果以 `tool` 消息回传；模型继续决策直到最终答复。

### 10–25 分钟：读懂两个工具与安全边界

打开 `week1/demo_tools.py` 和 `week1/fixtures/demo_projects.json`，重点看：

- 两个工具的参数模型分别限制了什么；
- `write_project_note` 如何防止写到 `runtime/outbox` 之外；
- `execute_tool` 如何把验证失败转成 `{"ok": false, "error": ...}`。

### 25–40 分钟：跑离线测试

```bash
python week1/test_tools.py -v
```

预期：**8 个测试全部通过**。对照测试名理解每个安全边界。

### 40–65 分钟：运行真实 Tool Calling 回路

```bash
python week1/day03_tool_calling.py
```

观察日志中的关键字段：

- 第 1 轮：`finish_reason=tool_calls`，调用 `get_project_status`；
- 第 2 轮：调用 `write_project_note`；
- 第 3 轮：`finish_reason=stop`，输出最终答复。

然后检查生成的文件：

```bash
cat runtime/outbox/demo-gateway-next-step.md
```

确认：

- 文件在 `runtime/outbox/` 下；
- 内容包含 Demo-Gateway 的阻塞项和明日行动；
- 该目录被 `.gitignore` 忽略（`git status --short` 不应出现 runtime 文件）。

### 65–80 分钟：理解与自测

做一个小实验（可选但推荐）：把 `week1/day03_tool_calling.py` 里的 `DEMO_TASK` 临时改成：

```text
请只查询 Demo-Gateway 的当前状态，不要写文件。
```

重新运行，观察是否只调用 `get_project_status`；看完后恢复原任务。然后回答文末“五分钟自检”的 4 个问题。

### 80–90 分钟：记录并提交

填写下面的实验记录，更新 `PROGRESS.md`，然后提交推送：

```bash
git status --short
git add .
git commit -m "week1 day3: add tool calling loop and tests"
git push
```

如果直连 `github.com` 超时：

```bash
git -c http.curloptResolve="+github.com:443:20.205.243.166,20.6.7.17" push
```

90 分钟到点硬停；没跑通就如实记录错误，不要跳去 D4。

## 验收标准

- [ ] `python week1/test_tools.py -v` 8 个测试全部通过。
- [ ] `python week1/day03_tool_calling.py` 日志中能看到 `get_project_status` 和 `write_project_note` 两次工具调用。
- [ ] 生成 `runtime/outbox/demo-gateway-next-step.md`，内容包含阻塞项与明日行动。
- [ ] 模型没有直接执行代码；所有工具执行都经过 `execute_tool` 的白名单和参数校验。
- [ ] 能解释 `tool_calls`、`tool_call_id`、`role="tool"` 的作用，以及 `MAX_ROUNDS` 的意义。
- [ ] `git status --short` 中没有 `.env`，也没有 `runtime/` 下的生成文件。

## 五分钟自检

1. 模型调用 `write_project_note(filename="../evil.md", ...)` 时，会在哪一层被拒绝？模型会收到什么？
2. 为什么 `role="tool"` 的消息必须带 `tool_call_id`，而且要和 `assistant.tool_calls` 里的 `id` 对上？
3. D3 的 `messages` 和 D1 的多轮 `messages` 有什么相同和不同？D3 结束后这些消息保存在哪里？
4. `MAX_ROUNDS` 防的是什么问题？如果没有它，可能会发生什么？

## 实验记录

- 离线测试结果（`python week1/test_tools.py -v`）：
- 真实调用结果（`python week1/day03_tool_calling.py`）：
- 工具调用链（工具名 + 参数摘要）：
- 生成的文件路径与内容摘要：
- 报错与处理（脱敏）：
- 仍不理解的点：

## 完成后粘贴进 PROGRESS.md 的接续块

```markdown
- **日期与学习时长**：____；____ 分钟（按实际填写）。
- **今日完成**：完成 D3 Tool Calling；实现 `get_project_status` 与 `write_project_note` 两个受控工具；跑通 tool_calls 回路；8 个离线测试通过；生成 `runtime/outbox/demo-gateway-next-step.md`。
- **关键代码/文件路径**：
  - `week1/demo_tools.py`
  - `week1/day03_tool_calling.py`
  - `week1/test_tools.py`
  - `week1/fixtures/demo_projects.json`
  - `notes/week1-day03.md`
- **已验证**：8 个离线测试全部通过；真实调用完成 查询 → 写文件 → 最终答复；非法工具、非法参数、路径穿越被拒绝；runtime 输出被 Git 忽略。
- **未验证**：其他模型/服务商兼容性；D4 状态持久化尚未开始。
- **当前阻塞**：无 / 填写脱敏后的错误信息。
- **明日第一步**：先 `git pull --ff-only`，进入 D4：项目状态记录器（把 ProjectState 保存到本地 JSON/SQLite，子任务结果写回）。
- **面试可讲的 3 个概念**：模型只生成 tool_calls 不执行代码；工具结果以 role=tool + tool_call_id 回传；工具参数与路径必须做白名单和运行时校验。
```
