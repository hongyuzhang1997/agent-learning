# 学习进度

## 当前状态（每次会话先更新这里）

- **当前周/天**：第 1 周 / D2（已完成验收）→ 下一步 D3
- **日期**：2026-12-21
- **已完成产物**：D1 已验收并推送（`6e364ed`）；D2 完成：`ProjectState` 契约、JSON 模式真实调用、7 个离线测试、实验记录；浅色 HTML 学习页与 `ProjectState` 说明已推送（`99137b1`）。
- **当前阻塞**：无。
- **当前目标**：提交 D2 验收收尾改动；下一会话进入 D3 Tool Calling（查询虚构项目状态、写入受控本地文件）。
- **下一步命令**：`git status --short` 检查并提交 D2 收尾改动；下一会话先 `git pull --ff-only`，再领取 D3 任务。

> 只有实际运行并观察到结果后，才能把对应事项改成“已验证”。

## 最新接续块

<!-- 会话结束时用最新内容替换本节；保留历史块到下方。 -->

- **日期与学习时长**：2026-12-21；D2 学习 120 分钟（2 小时）。
- **今日完成**：
  - 完成 D2 结构化输出：理解 `ProjectState` 契约、JSON 模式与 Pydantic 校验的职责；
  - 在 `week1/test_project_state.py` 新增 `test_empty_lists_are_valid`；`python week1/test_project_state.py -v` 7 个测试全部通过；
  - 运行 `python week1/day02_structured.py` 真实调用通过校验：`phase=联调`，阻塞项和待确认项正确；
  - 填写 `notes/week1-day02.md` 实验记录；
  - 补充 `ProjectState` 说明（含数据流方向与校验边界）到 `learning-plan.html` 与笔记。
- **关键代码/文件路径**：
  - `week1/project_state.py`、`week1/day02_structured.py`、`week1/test_project_state.py`。
  - `notes/week1-day02.md`、`learning-plan.html`、`PROGRESS.md`。
- **已验证/未验证**：
  - 已验证：7 个离线测试全部通过（`Ran 7 tests in 0.001s` / `OK`）；真实调用通过 `ProjectState` 校验；非法 JSON、缺失字段、非法 phase、未知字段、空 project_name 均被拒绝。
  - 未验证：其他模型/服务商兼容性；自动重试与修复策略（D3/D4 再处理）；D3–D20 尚未开始。
- **当前阻塞**：无。
- **下次第一步**：先 `git pull --ff-only`，再进入 D3：Tool Calling（工具定义、查询虚构项目状态、写入受控本地文件、理解 `tool_calls` 回路）。
- **面试可讲的 3 个概念**：
  1. JSON 模式不等于 schema 校验：Pydantic 负责字段、类型、枚举和未知字段边界。
  2. 模型输出不可信：先校验后写状态，失败 fail closed，不写半成品。
  3. 契约优先：`ProjectState` 同时约束提示词、代码和测试；未知信息用 `open_questions` 表达。

## 历史接续块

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
