# 从零学 Agent 开发 · 学习资料包（4 周路线）

> 整理日期：2026-12-24。从 6 个开源仓库节选下载、按 4 周计划分类，配图已本地化，离线可看。来源、commit 与许可见 [SOURCES.md](SOURCES.md)。
> 仅个人学习使用：`hello-agents` 与 `all-in-rag` 为非商用 CC BY-NC-SA 4.0，不要用于商业再分发。

**路线一句话**：用 `hello-agents`（中文主教材）打地基 → 用 `langchain-academy`（官方 LangGraph）对齐工作台技术栈 → 第 3 周做 RAG 时查 `all-in-rag` → 第 4 周用 `ai-agents-for-beginners`、`12-factor-agents`、`ai-agent-book` 补概念和面试。仓库里的 `week1/` 和 `workbench/` 是辅助实验场，不另开第二条学习主线。

> 阅读方式：推荐用 VS Code 打开 `study/` 预览本文件（`Ctrl+Shift+V`）；也可以先用浏览器打开 [index.html](index.html) 看路线与进度。

## 学习进度

- [ ] 第 1 周：hello-agents 第 1–4 章
- [ ] 第 2 周：hello-agents 第 6–7 章 + langchain-academy Module 2 / 4
- [ ] 第 3 周：hello-agents 第 8–10 章 + langchain-academy Module 3 + all-in-rag 第 2–4 章
- [ ] 第 4 周：hello-agents 第 12、16 章 + 面试题 + 微软课选读 + 12-factor + ai-agent-book

## 第 1 周：Agent 基本盘（hello-agents 第 1–4 章）

| 顺序 | 读什么 | 代码 / 动作 | 验收 |
| --- | --- | --- | --- |
| 1 | [前言](hello-agents/docs/%E5%89%8D%E8%A8%80.md) + [第一章 初识智能体](hello-agents/docs/chapter1/%E7%AC%AC%E4%B8%80%E7%AB%A0%20%E5%88%9D%E8%AF%86%E6%99%BA%E8%83%BD%E4%BD%93.md)（快读）；[第二章 智能体发展史](hello-agents/docs/chapter2/%E7%AC%AC%E4%BA%8C%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E5%8F%91%E5%B1%95%E5%8F%B2.md)、[第三章 大语言模型基础](hello-agents/docs/chapter3/%E7%AC%AC%E4%B8%89%E7%AB%A0%20%E5%A4%A7%E8%AF%AD%E8%A8%80%E6%A8%A1%E5%9E%8B%E5%9F%BA%E7%A1%80.md) 快速扫读查缺 | 只读；第 3 章只看自己没掌握的 | 能说清 Agent、Workflow 与 ReAct 的区别 |
| 2 | [第四章 智能体经典范式构建](hello-agents/docs/chapter4/%E7%AC%AC%E5%9B%9B%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E7%BB%8F%E5%85%B8%E8%8C%83%E5%BC%8F%E6%9E%84%E5%BB%BA.md)（精读 ReAct、Plan-and-Solve、Reflection） | 读 [llm_client.py](hello-agents/code/chapter4/llm_client.py)、[tools.py](hello-agents/code/chapter4/tools.py) 改模型配置；跑 [ReAct.py](hello-agents/code/chapter4/ReAct.py)、[Plan_and_solve.py](hello-agents/code/chapter4/Plan_and_solve.py)、[Reflection.py](hello-agents/code/chapter4/Reflection.py) | 能画出 Thought → Action → Observation 循环，并对照 `week1/day03_tool_calling.py` 指出 Observation 对应 `role="tool"` |

## 第 2 周：框架与 LangGraph 状态 / 并行

| 顺序 | 读什么 | 代码 / 动作 | 验收 |
| --- | --- | --- | --- |
| 1 | [第六章 框架开发实践](hello-agents/docs/chapter6/%E7%AC%AC%E5%85%AD%E7%AB%A0%20%E6%A1%86%E6%9E%B6%E5%BC%80%E5%8F%91%E5%AE%9E%E8%B7%B5.md)（重点看 LangGraph 一节，其余框架理解模式即可） | 看 [Dialogue_System.py](hello-agents/code/chapter6/Langgraph/Dialogue_System.py) | 能说出 State / 节点 / 条件边在 `langgraph_orchestrator.py` 中的对应 |
| 2 | [第七章 构建你的Agent框架](hello-agents/docs/chapter7/%E7%AC%AC%E4%B8%83%E7%AB%A0%20%E6%9E%84%E5%BB%BA%E4%BD%A0%E7%9A%84Agent%E6%A1%86%E6%9E%B6.md) | 读并跑 [my_react_agent.py](hello-agents/code/chapter7/my_react_agent.py)、[test_react_agent.py](hello-agents/code/chapter7/test_react_agent.py) | 能手写最小 ReAct Agent 循环 |
| 3 | [module-2：state-schema](langchain-academy/module-2/state-schema.ipynb)、[state-reducers](langchain-academy/module-2/state-reducers.ipynb)、[multiple-schemas](langchain-academy/module-2/multiple-schemas.ipynb)；[module-4：parallelization](langchain-academy/module-4/parallelization.ipynb)、[sub-graph](langchain-academy/module-4/sub-graph.ipynb)、[map-reduce](langchain-academy/module-4/map-reduce.ipynb) | 先看标题和代码再看解释；对照 `WorkbenchState`、`Send`、Reviewer | 给工作台补 1 个测试或小改动（改状态字段或加一个 reducer） |

## 第 3 周：记忆 / RAG / 协议 / 流式

| 顺序 | 读什么 | 代码 / 动作 | 验收 |
| --- | --- | --- | --- |
| 1 | [第八章 记忆与检索](hello-agents/docs/chapter8/%E7%AC%AC%E5%85%AB%E7%AB%A0%20%E8%AE%B0%E5%BF%86%E4%B8%8E%E6%A3%80%E7%B4%A2.md) + [第九章 上下文工程](hello-agents/docs/chapter9/%E7%AC%AC%E4%B9%9D%E7%AB%A0%20%E4%B8%8A%E4%B8%8B%E6%96%87%E5%B7%A5%E7%A8%8B.md) + [Extra02 上下文工程补充](hello-agents/Extra-Chapter/Extra02-%E4%B8%8A%E4%B8%8B%E6%96%87%E5%B7%A5%E7%A8%8B%E8%A1%A5%E5%85%85%E7%9F%A5%E8%AF%86.md) | 选看 `code/chapter8/`、`code/chapter9/`（如 [04_RAGTool_MarkItDown_Pipeline.py](hello-agents/code/chapter8/04_RAGTool_MarkItDown_Pipeline.py)） | 能说清索引 → 检索 → 生成的流程与上下文预算 |
| 2 | [第十章 智能体通信协议](hello-agents/docs/chapter10/%E7%AC%AC%E5%8D%81%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E9%80%9A%E4%BF%A1%E5%8D%8F%E8%AE%AE.md) | 选看 [02_Connect2MCP.py](hello-agents/code/chapter10/02_Connect2MCP.py)、[14_weather_mcp_server.py](hello-agents/code/chapter10/14_weather_mcp_server.py) | 能区分 MCP 与 function calling，知道 `tools.py` 怎么接 MCP |
| 3 | [module-3：streaming-interruption](langchain-academy/module-3/streaming-interruption.ipynb)、[breakpoints](langchain-academy/module-3/breakpoints.ipynb)、[edit-state-human-feedback](langchain-academy/module-3/edit-state-human-feedback.ipynb) | 对照 `workbench/server/app.py` 的 SSE 与人工介入 | 写一段总结或给工作台补小功能 |
| 4 | [all-in-rag 第 2 章](all-in-rag/docs/chapter2/04_data_load.md)、[第 3 章](all-in-rag/docs/chapter3/06_vector_embedding.md)、[第 4 章](all-in-rag/docs/chapter4/11_hybrid_search.md)（目录见 [all-in-rag/README.md](all-in-rag/README.md)） | 挑 8–15 篇合成文档（只用虚构数据），参考 `code/C2–C4/` | 在 M4 加只读检索工具并给出引用来源 |

## 第 4 周：评估、面试与收尾

| 顺序 | 读什么 | 代码 / 动作 | 验收 |
| --- | --- | --- | --- |
| 1 | [第十二章 智能体性能评估](hello-agents/docs/chapter12/%E7%AC%AC%E5%8D%81%E4%BA%8C%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E6%80%A7%E8%83%BD%E8%AF%84%E4%BC%B0.md) | 选看 [README.md](hello-agents/code/chapter12/README.md)、[01_basic_agent_example.py](hello-agents/code/chapter12/01_basic_agent_example.py) | 说清评估指标与基准测试 |
| 2 | [第十六章 毕业设计](hello-agents/docs/chapter16/%E7%AC%AC%E5%8D%81%E5%85%AD%E7%AB%A0%20%E6%AF%95%E4%B8%9A%E8%AE%BE%E8%AE%A1.md) | 毕业设计直接用工作台，不另起项目 | 写出工作台架构图 + 3 个难点 |
| 3 | [Extra01 面试问题总结](hello-agents/Extra-Chapter/Extra01-%E9%9D%A2%E8%AF%95%E9%97%AE%E9%A2%98%E6%80%BB%E7%BB%93.md)、[Extra01 参考答案](hello-agents/Extra-Chapter/Extra01-%E5%8F%82%E8%80%83%E7%AD%94%E6%A1%88.md) | 自问自答 | 整理 10 个面试问答 |
| 4 | 微软中文翻译：[10 生产可观测与评估](ai-agents-for-beginners/translations/zh-CN/10-ai-agents-production/README.md)、[11 MCP/A2A](ai-agents-for-beginners/translations/zh-CN/11-agentic-protocols/README.md)、[12 上下文工程](ai-agents-for-beginners/translations/zh-CN/12-context-engineering/README.md)、[13 记忆](ai-agents-for-beginners/translations/zh-CN/13-agent-memory/README.md)、[18 安全](ai-agents-for-beginners/translations/zh-CN/18-securing-ai-agents/README.md) | 只读概念，不跑 Azure | 英文术语与中文解释能对上 |
| 5 | [12-factor-agents README](12-factor-agents/README.md) + `content/` 中 Factor 1–12（重点 [Factor 1](12-factor-agents/content/factor-01-natural-language-to-tool-calls.md)、[Factor 4](12-factor-agents/content/factor-04-tools-are-structured-outputs.md)、[Factor 8](12-factor-agents/content/factor-08-own-your-control-flow.md)、[Factor 9](12-factor-agents/content/factor-09-compact-errors.md)、[Factor 12](12-factor-agents/content/factor-12-stateless-reducer.md)） | 对照 `langgraph_orchestrator.py` 做架构体检 | 写出“为什么不把可靠性全交给框架” |
| 6 | [ai-agent-book 第 1 章](ai-agent-book/book/chapter1.md)、[第 10 章](ai-agent-book/book/chapter10.md) + [学习建议](ai-agent-book/docs/zh-CN/LEARNING.md) | 按需选读，不跑 111 个实验 | 准备原理级表述 |

## 每个来源目录里有什么

- [hello-agents/](hello-agents/README.md)：主教材（中文），前言 + 第 1–4、6–10、12、16 章 + 配图 + 代码 + Extra01/02。
- [langchain-academy/](langchain-academy/README.md)：官方 LangGraph 课程全部 module-0 ~ module-6（重点 module-2 / 3 / 4，其余备用）。
- [all-in-rag/](all-in-rag/README.md)：RAG 中文教程第 2–4 章 + 代码 C2–C4。
- [ai-agents-for-beginners/](ai-agents-for-beginners/README.md)：中文翻译全量 + 英文原课（02、04、05、07、08、10、11、12、13、18）。
- [12-factor-agents/](12-factor-agents/README.md)：12 条 Agent 工程原则（英文，README + content/ + 配图）。
- [ai-agent-book/](ai-agent-book/README.md)：中文进阶书第 1、10 章 + 学习建议 + 配图。

## 和当前仓库怎么配合（辅助用）

- 学 ReAct / 工具循环 → 对照 `week1/day03_tool_calling.py`：`tool_calls` 是 Action，`role="tool"` 回传是 Observation。
- 学 State / Reducer / 并行 → 对照 `workbench/server/langgraph_orchestrator.py` 的 `WorkbenchState`、`Send`、Reviewer 退回。
- 学项目状态与结构化输出 → 对照 `week1/project_state.py` 和 `workbench/server/project_store.py`、`workbench/server/tools.py`。
- 学流式 / 人工介入 → 对照 `workbench/server/app.py` 的 SSE 与事件协议。
- 学 RAG / MCP → 落到 M4 新增的检索工具、MCP 工具封装上。

**规则**：每学一节，都要在工作台里找到落点；读一节配一次代码或测试，不追求“读完”。

## 运行与提问提醒

- 课程代码默认多用 OpenAI / Anthropic / Azure 等；用本地 `.env` 的火山 / DeepSeek OpenAI 兼容接口去改 `base_url`、模型名和 Key。不要为了课程去注册 Azure。
- 跑不通时不要死磕环境：记下报错类型、章节与代码行，直接问我。
- 提问三件套：章节 + 原句/代码 + 你的理解或卡点。例如：“第 4 章 ReAct，Observation 为什么用 `role="tool"` 回传？”
- 只使用虚构项目 `SodiumTrike-Demo` 与合成数据；不要把公司资料贴进课程、模型或工具。
- 没有收录的章节/文件：回上游仓库看（链接见各目录 `README.md` 与 [SOURCES.md](SOURCES.md)）。

