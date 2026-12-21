# 学习进度

## 当前状态（每次会话先更新这里）

- **当前周/天**：第 1 周 / D2（计划与 HTML 学习页已就绪，待执行）
- **日期**：2026-12-21
- **已完成产物**：D1 已验收并推送到 `origin/main`（`6e364ed`）；D2 起始代码、测试和笔记已保存；新增浅色 HTML 学习计划页（连续进度轴 + Python 语法先修 + D2 交互清单）。
- **当前阻塞**：无；D2 尚未执行验收。
- **当前目标**：先用浏览器打开 `learning-plan.html` 看语法先修与 D2 步骤，再完成 D2 结构化输出。
- **下一步命令**：`cmd.exe /c start learning-plan.html`（Git Bash），或直接在资源管理器双击；然后运行 `source .venv/Scripts/activate && python week1/test_project_state.py -v`

> 只有实际运行并观察到结果后，才能把对应事项改成“已验证”。

## 最新接续块

<!-- 会话结束时用最新内容替换本节；保留历史块到下方。 -->

- **日期与学习时长**：2026-12-21；本次整理学习页 ____ 分钟（按实际填写）；D1 已记 30 分钟，D2 待完成后填写。
- **今日完成**：
  - 生成 `learning-plan.html`：浅色阅读界面、D1–D20 连续进度轴、今日 D2 六步可勾选清单、12 个 Python 语法先修卡片（C++/C# 对照 + 仓库行号 + 自测）；
  - 在 `CLAUDE.md` 记录教学偏好：先做语法桥接，计划优先浅色 HTML；
  - 在 `README.md`、`LEARNING_PLAN.md` 增加可视化计划入口；
  - D2 学习内容仍未由本人执行验收。
- **关键代码/文件路径**：
  - `learning-plan.html`：单文件离线学习页（无外部请求；localStorage 只保存今日勾选）。
  - `CLAUDE.md`、`README.md`、`LEARNING_PLAN.md`：语法先修/浅色页面约定与入口。
  - `week1/project_state.py`、`week1/day02_structured.py`、`week1/test_project_state.py`、`notes/week1-day02.md`：D2 起始材料（未验收）。
- **已验证/未验证**：
  - 已验证（工具侧）：HTML 结构、锚点、无重复 id、Node 语法检查；浏览器自动化验证 12 个语法卡片、20 个 day 卡、6 个步骤勾选与 localStorage 持久化、筛选、展开/收起、复制回退；1280/1024/911/768/390/320 宽度无横向溢出；无外部 URL；D2 离线 6 测试与真实调用结果见历史记录。
  - 未验证：你本人打开 HTML 的阅读体验与真实复制按钮；你本人完成 D2 的 7 个测试、真实调用验收、笔记与提交；D2 之后任务均未开始。
- **当前阻塞**：无。
- **下次第一步**：先 `git pull --ff-only`，打开 `learning-plan.html` 看“Python 语法先修”，再按“今日 D2”从 0–10 分钟步骤执行；先跑 `python week1/test_project_state.py -v`。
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
