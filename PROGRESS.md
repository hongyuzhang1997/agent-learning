# 学习进度

## 当前状态（每次会话先更新这里）

- **当前周/天**：第 1 周 / D2（计划已保存，待执行）
- **日期**：2026-12-19
- **已完成产物**：D1 已验收并推送到 `origin/main`（`6e364ed`）；D2 学习计划、起始代码、测试和笔记已保存。
- **当前阻塞**：无；D2 尚未执行验收。
- **当前目标**：回家后按 `notes/week1-day02.md` 完成 Pydantic 结构化输出任务。
- **下一步命令**：先 `git pull --ff-only`，再执行 `source .venv/Scripts/activate && python week1/test_project_state.py -v`

> 只有实际运行并观察到结果后，才能把对应事项改成“已验证”。

## 最新接续块

<!-- 会话结束时用最新内容替换本节；保留历史块到下方。 -->

- **日期与学习时长**：2026-12-19；D1 学习 30 分钟；D2 时长待完成后填写。
- **今日完成**：D1 验收、提交并推送完成；D2 的 90 分钟学习计划已保存到 `notes/week1-day02.md`，起始代码、测试和笔记已准备，D2 尚未执行。
- **关键代码/文件路径**：
  - `notes/week1-day02.md`：D2 完整 90 分钟计划、概念、自检与实验记录。
  - `week1/project_state.py`：`ProjectState` Pydantic 契约与解析函数。
  - `week1/day02_structured.py`：JSON 模式真实调用与校验失败处理。
  - `week1/test_project_state.py`：离线校验测试。
  - `README.md`、`requirements.txt`：D2 运行说明与直接依赖。
- **已验证/未验证**：
  - 已验证（准备阶段）：D2 离线 Pydantic 测试 6 个通过；JSON 模式探针可用；导师侧真实调用通过校验。D1 真实 API 两轮对话通过并已推送。
  - 未验证（你的 D2 验收）：你本人运行 D2 测试并新增第 7 个测试；你本人运行 `day02_structured.py`；实验记录和进度更新；D3 尚未开始。
- **当前阻塞**：无。
- **下次第一步**：先 `git pull --ff-only`，打开 `notes/week1-day02.md`，从“0–10 分钟：确认环境”开始；先运行 `python week1/test_project_state.py -v`。
- **面试可讲的 3 个概念**：
  1. JSON 模式不等于 schema 校验：Pydantic 负责字段、类型、枚举和未知字段边界。
  2. 模型输出不可信：先校验后写状态，失败 fail closed，不写半成品。
  3. 契约优先：`ProjectState` 同时约束提示词、代码和测试；未知信息用 `open_questions` 表达。

## 历史接续块

### 2026-12-19 D1

- **日期与学习时长**：2026-12-19；学习 30 分钟。
- **今日完成**：建立 `agent-learning` 学习档案；完成 D1 多轮对话脚本、依赖安装、真实 API 单轮和两轮上下文验证；记录实验与自检；完成提交推送（`5bf9481`、`6e364ed`）。
- **关键代码/文件路径**：`week1/day01_chat.py`、`notes/week1-day01.md`、`CLAUDE.md`、`LEARNING_PLAN.md`、`README.md`。
- **已验证/未验证**：真实 API 单轮返回“连接成功”，两轮对话正确引用“偶发读取超时”和“02:00”；`pip check`、脚本语法和离线假客户端测试通过；跨设备重建尚未验证。
- **当前阻塞**：无。
- **明日第一步**：进入 D2：JSON/Pydantic 结构化输出。
- **面试可讲的 3 个概念**：venv 与依赖隔离；配置和密钥边界；无状态 Chat API 与显式 messages 历史。
