# Week 1 / Day 2：结构化输出学习计划

> 保存于 2026-12-19，供回家后接续学习。开始前先执行 `git pull --ff-only`，确认 D2 文件已同步，再让导师读取 `CLAUDE.md` 和 `PROGRESS.md`。

## 先厘清几个容易混淆的点

### 1. D2 的主体不是 Python 语法

Python 语法区是“读代码的辅助字典”，不是今天的交付物。时间紧时只看：

- `list` / `dict`：`messages` 的数据结构；
- `class` / Pydantic：`ProjectState` 的字段和校验。

其余语法（f-string、`with`、`try/except` 等）遇到再查即可。

### 2. D2 不维护多轮 messages

```text
D1 多轮对话：
messages = [system] → append(user1) → API → append(assistant1) → append(user2) → API ...

D2 结构化抽取：
messages = [system, user]   （request_state_json 内部临时构造一次）
→ API(response_format=json_object) → raw_text（JSON 字符串）
→ parse_project_state(raw_text) → ProjectState
```

- `messages` 在 D2 的 `request_state_json()` 里是**局部临时变量**：每次调用重新构造，仅包含 `system` 和本次 `user` 更新；没有多轮，也不保存。
- D2 真正要维护和约束的是 `ProjectState`（经过 Pydantic 校验的项目状态），不是聊天历史。
- 多轮 `messages` 的维护（追加 user/assistant、失败时 pop 回滚）已经在 D1 的 `ask_model()` 里做过。
- 持久化 `ProjectState` 到 JSON/SQLite 是 D4 的内容；D3 才会把工具调用结果加入消息流。

### 3. ProjectState 到底是什么

`ProjectState` 是你在 [week1/project_state.py](../week1/project_state.py) 里定义的 Pydantic 类，用来描述“一份合法的项目状态快照必须长什么样”。它有两个层面的含义：

- **类 `ProjectState`**：契约 / 模板，规定字段、类型、枚举值，以及禁止额外字段；
- **对象 `state = ProjectState.model_validate_json(raw_text)`**：按契约创建出来的具体数据，用 `state.phase`、`state.blockers` 等属性读取。

类比 C# / C++：像 `record ProjectState` 或 DTO + JSON 反序列化 + 数据注解校验；区别是 Pydantic 在 Python 运行时真正执行校验，不通过就抛出 `ValidationError`。

```text
模型返回的 JSON 文本（不可信输入）
→ parse_project_state(raw_text)
→ Pydantic 校验：字段是否齐全、类型/枚举是否正确、有无未知字段
→ state: ProjectState（程序可信对象）
→ 读取 state.phase / state.blockers / ...
```

它**不是**：模型记忆、对话 `messages`、数据库记录。D2 只校验并打印；把状态写入 JSON/SQLite 是 D4 的内容。

**字段含义**

| 字段 | 类型 | 含义 | 合法示例 |
| --- | --- | --- | --- |
| `project_name` | 非空字符串 | 项目名称 | `"Demo-Gateway"` |
| `phase` | 枚举 | 当前阶段 | `"启动" / "联调" / "验收" / "暂停"` |
| `completed` | 字符串数组 | 已完成事项 | `["Modbus TCP 周期读取", "断线重连"]` |
| `blockers` | 字符串数组 | 当前阻塞 | `["现场偶发读取超时", "尚缺少请求耗时和异常类型日志"]` |
| `next_steps` | 字符串数组 | 下一步行动 | `["记录每次请求的 slave_id、寄存器地址、耗时和异常类型"]` |
| `open_questions` | 字符串数组 | 未确认 / 待核实信息 | `["偶发读取超时的发生频率尚不清楚"]` |

**一份合法的 ProjectState（JSON 表示）**

```json
{
  "project_name": "Demo-Gateway",
  "phase": "联调",
  "completed": ["Modbus TCP 周期读取", "断线重连"],
  "blockers": ["现场偶发读取超时", "尚缺少请求耗时和异常类型日志"],
  "next_steps": ["记录每次请求的 slave_id、寄存器地址、耗时和异常类型"],
  "open_questions": ["偶发读取超时的发生频率尚不清楚"]
}
```

通过校验后，它在 Python 里变成 `ProjectState` 对象，可以写 `state.phase`、`state.blockers`，而不是用字典下标 `state["phase"]`。

**注意方向**：不是把 BaseModel 数据传进去“组成 JSON”，而是把模型返回的 JSON 字符串传给 `ProjectState.model_validate_json(raw_text)`，由 Pydantic 解析并校验，返回 `ProjectState` 对象。需要打印或存盘时，才用 `state.model_dump()` 转字典，或用 `model_dump_json()` 转 JSON 字符串（`day02_structured.py` 里打印用的就是 `state.model_dump()`）。

**校验通过 ≠ 内容真实**：Pydantic 只检查结构、类型、枚举和约束。模型如果把真实的“联调”错写成“验收”，Pydantic 无法判断；那要靠提示词、测试、人工核对或评测。

**校验失败的样子**

- `phase` 为 `"联调中"`：不在枚举内 → `ValidationError`。
- 缺少 `blockers`：必填字段缺失 → `ValidationError`。
- 多出 `"risk_level": "高"`：`extra="forbid"` → `ValidationError`。
- `project_name` 为 `"   "`：`min_length=1` → `ValidationError`。

校验失败时程序打印字段级错误并退出，不会写入半成品状态。

## 当前状态

- **当前周/天**：第 1 周 / D2（已完成验收）→ 下一步 D3
- **已完成**：D1 已验收并提交推送到 `origin/main`（`6e364ed`）；D2 已完成并填写实验记录（7 个测试通过 + 真实调用通过）
- **D2 起始产物**：`week1/project_state.py`、`week1/day02_structured.py`、`week1/test_project_state.py`、本笔记、`README.md`、`requirements.txt`
- **当前阻塞**：无
- **第一步命令**：`python week1/test_project_state.py -v`（应输出 7 个测试通过）

## 今日 90 分钟任务清单

### 0–10 分钟：确认环境

```bash
cd /d/WorkSpace/agent-learning
git pull --ff-only
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m pip check
git status --short
```

`git status --short` 中不应出现 `.env`。换电脑时先按 README 重建 `.venv` 和 `.env`，不要通过 Git 同步密钥或虚拟环境。

### 10–25 分钟：读懂 Pydantic 契约

打开 [project_state.py](../week1/project_state.py)，重点看：

```python
class ProjectState(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    project_name: str = Field(min_length=1)
    phase: Literal["启动", "联调", "验收", "暂停"]
    completed: list[str]
    blockers: list[str]
    next_steps: list[str]
    open_questions: list[str]
```

运行离线测试：

```bash
python week1/test_project_state.py -v
```

预期：**6 个测试全部通过**。

需要能回答：`json.loads()` 只保证 JSON 语法可解析；Pydantic 还会检查字段是否齐全、类型是否正确、`phase` 是否在枚举范围内、是否存在未知字段。

### 25–45 分钟：理解“请求”和“校验”分离

打开 [day02_structured.py](../week1/day02_structured.py)，看这两个核心段落：

```python
# 只负责拿到 JSON 字符串
response = client.chat.completions.create(
    model=model,
    messages=messages,
    response_format={"type": "json_object"},
)

# 独立做结构校验；失败不写状态
state = parse_project_state(raw_text)
```

重点理解：

- `response_format={"type": "json_object"}` 只让模型返回可解析的 JSON，**不保证字段设计正确**；
- `parse_project_state()` 才是程序边界；
- 校验失败时打印字段级错误并退出，**不会产生半成品状态**；
- `open_questions` 用来承载不确定信息，避免模型编造阶段或阻塞原因。

### 45–60 分钟：运行真实调用

自己执行一次：

```bash
python week1/day02_structured.py
```

预期输出类似：

```json
{
  "project_name": "Demo-Gateway",
  "phase": "联调",
  "completed": ["Modbus TCP 周期读取", "断线重连"],
  "blockers": ["现场偶发读取超时", "尚缺少请求耗时和异常类型日志"],
  "next_steps": ["记录每次请求的 slave_id、寄存器地址、耗时和异常类型"],
  "open_questions": ["偶发读取超时的发生频率尚不清楚"]
}
```

模型措辞可能略有差异，重点检查：字段齐全、`phase` 为“联调”、阻塞项正确、没有编造设备事实。

### 60–75 分钟：自己加一个测试

在 [test_project_state.py](../week1/test_project_state.py) 的 `ProjectStateTests` 中新增一个测试，验证四个列表为空数组时仍然合法：

```python
def test_empty_lists_are_valid(self) -> None:
    payload = {
        **VALID_PAYLOAD,
        "completed": [],
        "blockers": [],
        "next_steps": [],
        "open_questions": [],
    }
    state = parse_project_state(as_json(payload))
    self.assertEqual(state.blockers, [])
```

重新运行：

```bash
python week1/test_project_state.py -v
```

预期：**7 个测试通过**。

### 75–90 分钟：记录并提交

填写本文件末尾的实验记录，并回答“五分钟自检”。更新 [PROGRESS.md](../PROGRESS.md) 后执行：

```bash
git status --short
git add .
git commit -m "feat(week1): add validated structured output for day 2"
git push
```

如果 45 分钟后仍跑不通真实调用，不要转去学 D3 或 LangGraph。保留脱敏后的错误类型、HTTP 状态码和简短信息，把真实调用标为未验证，先排查同一个问题。

## 验收标准

- [ ] 离线测试全部通过（原有 6 个 + 你新增的 1 个）。
- [ ] `python week1/day02_structured.py` 返回通过校验的 JSON，`phase=联调`。
- [ ] `blockers` 包含“偶发读取超时”和缺少请求日志。
- [ ] `open_questions` 保留未知信息，没有新增虚构设备事实。
- [ ] 能解释：为什么 JSON 模式不能替代 Pydantic 校验。
- [ ] 能解释：校验失败时为什么不能写入部分状态。
- [ ] `git status --short` 中没有 `.env`。

## 必须记住的 3 个概念

1. **JSON 模式 ≠ 结构正确**：JSON 可解析不等于字段、类型、枚举和业务含义符合约定。
2. **模型输出是不可信输入**：先校验，再写入状态；校验失败必须 fail closed。
3. **契约优先**：`ProjectState` 同时约束代码、提示词和测试；未知信息放进 `open_questions`，不要让模型猜。

## 概念详解

### 1. JSON 模式不等于结构正确

`response_format={"type": "json_object"}` 让模型返回语法上可解析的 JSON，但不保证字段名、字段类型、枚举值或业务含义正确。当前方舟套餐接口实测支持该模式，返回了纯 JSON。

真正的契约由 `ProjectState` 定义：字段必须齐全，`phase` 只能取四个值，未知字段直接拒绝。

### 2. 模型输出是不可信输入，必须经过边界校验

`parse_project_state()` 使用 Pydantic 的 `model_validate_json()`。等价于 C++/C# 中收到网络报文后先做反序列化和 schema 校验，校验通过后才允许更新内部状态。

如果校验失败，必须 fail closed：打印字段级错误，**不写入任何项目状态**。否则半成品数据会污染后续规划、工具调用和汇总。

### 3. 先定义契约，再让模型填数据

`ProjectState` 同时约束程序、提示词和后续测试。字段设计要能表达“未知”：用 `open_questions` 表达待确认项，而不是让模型猜一个 `phase` 或编造阻塞原因。后续版本演进时要考虑字段兼容与契约版本。

## 五分钟自检

1. `json.loads()` 已经能解析 JSON，为什么还需要 Pydantic？如果 `phase` 返回 `"联调中"` 或少了 `blockers`，两者分别会怎样？
2. `extra="forbid"` 的作用是什么？什么场景下你反而希望允许未知字段？
3. 模型输出校验失败时，为什么不能把已经解析出的部分字段先写入状态文件？

## 实验记录

- 离线测试结果（`python week1/test_project_state.py -v`）：7 个测试全部通过（`Ran 7 tests in 0.001s`，`OK`），包含新增的 `test_empty_lists_are_valid`。
- 真实调用结果（`python week1/day02_structured.py`）：校验通过，`phase=联调`；输出包含 2 项已完成、2 项阻塞、1 项下一步、1 项待确认。
- 模型输出中的 `phase`、`blockers`、`open_questions`：
  - phase：联调
  - blockers：现场偶发读取超时；尚缺少请求耗时和异常类型日志
  - open_questions：偶发读取超时的发生频率尚不清楚
- 注入的错误数据与对应报错：非法 JSON、缺失字段（blockers）、非法 phase（联调中）、未知字段（risk_level）、空 project_name 均抛出 `ValidationError`，对应测试通过。
- 仍不理解的点：无

## 完成后粘贴进 PROGRESS.md 的接续块

```markdown
- **日期与学习时长**：____；____ 分钟（按实际填写）。
- **今日完成**：完成 D2 结构化输出；`ProjectState` Pydantic 模型与解析函数；JSON 模式真实调用；离线校验测试 ____ 个全部通过；新增空列表测试并运行通过。
- **关键代码/文件路径**：
  - `week1/project_state.py`
  - `week1/day02_structured.py`
  - `week1/test_project_state.py`
  - `notes/week1-day02.md`
  - `README.md`、`requirements.txt`
- **已验证**：JSON 模式返回合法 JSON；真实调用通过 `ProjectState` 校验，`phase=联调`，阻塞项和待确认项正确；非法 JSON、缺失字段、非法阶段、未知字段均被 Pydantic 拒绝；`pip check` 通过。
- **未验证**：模型输出多次变化时的稳定性；JSON 模式在其它服务商上的兼容性；自动重试或修复策略（D3/D4 再处理）。
- **当前阻塞**：无 / 填写实际遇到的脱敏问题。
- **明日第一步**：先 `git pull --ff-only`，再进入 D3：Tool Calling（查询项目状态、写入受控本地文件）。
- **面试可讲的 3 个概念**：JSON 模式不等于 schema 校验；模型输出按不可信输入做边界校验、失败不写状态；契约优先并用 `open_questions` 表达不确定性。
```

## Git 提交提醒

完成笔记和 `PROGRESS.md` 后执行：

```bash
git status --short
git add .
git commit -m "feat(week1): add validated structured output for day 2"
git push
```

提交前确认 `.env` 不在待提交列表中。完成后回复“D2 完成”和测试结果，进入 D3 Tool Calling。
