# 学习进度

## 当前状态（每次会话先更新这里）

- **当前周/天**：第 1 周 / D3（材料已按“交接助手”方向更新，待执行）
- **日期**：2026-12-23
- **已完成产物**：D1、D2 已验收并推送；D3 起始代码、虚构数据、8 个离线测试、主线笔记、HTML 专区与本地网页界面已按新方向改版：虚构项目 `SodiumTrike-Demo`（嵌入式 / 上位机 / App），任务改为“查询项目状态 → 生成给下一个子对话的交接摘要”。
- **当前阻塞**：无；D3 尚未由本人执行验收。
- **当前目标**：按新主线完成 D3：`get_project_status` → 生成 `handoff-sodiumtrike.md` → 最终答复，并理解 tool_calls 回路；同时体验浏览器界面。
- **下一步命令**：`source .venv/Scripts/activate && python week1/test_tools.py -v`；界面：`python week1/day03_web.py` → `http://127.0.0.1:8765`

> 只有实际运行并观察到结果后，才能把对应事项改成“已验证”。

## 最新接续块

<!-- 会话结束时用最新内容替换本节；保留历史块到下方。 -->

- **日期与学习时长**：2026-12-23；D2 已记 120 分钟（2 小时）；D3 学习时长待完成后填写。
- **今日完成**：
  - 按“研发主脑 / 交接助手”方向改版 D3：虚构项目统一为 `SodiumTrike-Demo`（嵌入式 / 上位机 / App），任务改为查询状态后生成给下一个子对话的交接摘要；
  - 新增本地网页界面：`week1/day03_web.py`（标准库 HTTP 服务，仅监听 127.0.0.1）+ `week1/ui/day03.html`（原生 HTML/CSS/JS）；提供 `GET /api/status`、`POST /api/handoff`，复用同一套 `run_tool_loop` 与 `execute_tool`；
  - 同步更新 `week1/fixtures/demo_projects.json`、`week1/demo_tools.py`、`week1/day03_tool_calling.py`、`week1/test_tools.py`、`notes/week1-day03.md`、`README.md`、`learning-plan.html`；
  - HTML D3 继续保持自包含：前置 `messages` / `ProjectState`、8 段核心代码与界面说明、预期日志和交接摘要样例都已内联；删除语法卡片的行号/出处标记。
- **关键代码/文件路径**：
  - `week1/demo_tools.py`、`week1/day03_tool_calling.py`、`week1/day03_web.py`、`week1/ui/day03.html`、`week1/test_tools.py`、`week1/fixtures/demo_projects.json`。
  - `notes/week1-day03.md`、`learning-plan.html`、`README.md`、`PROGRESS.md`。
- **已验证/未验证**：
  - 已验证（准备阶段）：8 个离线测试全部通过；真实调用完成 3 轮：`get_project_status("SodiumTrike-Demo")` → `write_project_note("handoff-sodiumtrike.md")` → 最终答复；生成 `runtime/outbox/handoff-sodiumtrike.md`；浏览器界面（无头 Edge）能加载状态、点击“生成交接摘要”、显示日志/最终答复/摘要预览；`runtime/` 被 Git 忽略。
  - 未验证（你的 D3 验收）：本人运行 8 个测试、运行 `day03_tool_calling.py`、运行 `day03_web.py` 并在浏览器操作、填写实验记录、更新进度；D4 尚未开始。
- **当前阻塞**：无。
- **下次第一步**：先 `git pull --ff-only`，打开 `learning-plan.html#d3` 或 `notes/week1-day03.md`，按“主线 → 流程 → 概念 → 代码”阅读；先跑 `python week1/test_tools.py -v`，再运行 `python week1/day03_web.py` 打开 `http://127.0.0.1:8765` 体验界面。
- **面试可讲的 3 个概念**：
  1. 模型只生成 `tool_calls`，不直接执行代码；真正执行的是程序的白名单工具。
  2. 工具结果以 `role="tool"` + 相同 `tool_call_id` 回传，模型下一轮才能看到结果。
  3. 交接摘要的每个事实都必须来自工具返回；参数和路径要经过 Pydantic、白名单和目录限制，循环要有 `MAX_ROUNDS` 上限。

## 历史接续块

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
