# hello-agents（主教材 · 中文）

- 上游仓库：[datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents)（commit `8e7cfaac`，抓取日期 2026-12-24）
- 许可：CC BY-NC-SA 4.0（非商用，见 [LICENSE.txt](LICENSE.txt)）
- 完整原目录见 [UPSTREAM-README.md](UPSTREAM-README.md)。本目录只收录 4 周路线用到的**中文正文、配图与代码**；英文版及第 5、11、13–15 章未收录，需要时回上游仓库看。

## 章节

- [前言](docs/前言.md)
- [第一章 初识智能体](<docs/chapter1/第一章 初识智能体.md>)
- [第二章 智能体发展史](<docs/chapter2/第二章 智能体发展史.md>)
- [第三章 大语言模型基础](<docs/chapter3/第三章 大语言模型基础.md>)
- [第四章 智能体经典范式构建](<docs/chapter4/第四章 智能体经典范式构建.md>)
- [第六章 框架开发实践](<docs/chapter6/第六章 框架开发实践.md>)
- [第七章 构建你的Agent框架](<docs/chapter7/第七章 构建你的Agent框架.md>)
- [第八章 记忆与检索](<docs/chapter8/第八章 记忆与检索.md>)
- [第九章 上下文工程](<docs/chapter9/第九章 上下文工程.md>)
- [第十章 智能体通信协议](<docs/chapter10/第十章 智能体通信协议.md>)
- [第十二章 智能体性能评估](<docs/chapter12/第十二章 智能体性能评估.md>)
- [第十六章 毕业设计](<docs/chapter16/第十六章 毕业设计.md>)

## 配套代码

- [code/chapter4](code/chapter4/ReAct.py)：`ReAct.py`、`Plan_and_solve.py`、`Reflection.py`、`llm_client.py`、`tools.py`
- [code/chapter6](code/chapter6/Langgraph/Dialogue_System.py)：AutoGen / CAMEL / LangGraph 等框架示例（本路线重点看 LangGraph）
- [code/chapter7](code/chapter7/my_react_agent.py)：从零实现 Agent 框架与测试
- [code/chapter8](code/chapter8/01_MemoryTool_Basic_Operations.py)、[code/chapter9](code/chapter9/README.md)、[code/chapter10](code/chapter10/02_Connect2MCP.py)、[code/chapter12](code/chapter12/README.md)

## Extra-Chapter

- [Extra01-面试问题总结.md](Extra-Chapter/Extra01-面试问题总结.md)
- [Extra01-参考答案.md](Extra-Chapter/Extra01-参考答案.md)
- [Extra02-上下文工程补充知识.md](Extra-Chapter/Extra02-上下文工程补充知识.md)

> 代码里 `.env.example` / `.env copy` 是示例配置；运行前按你本地 `.env` 的火山 / DeepSeek OpenAI 兼容接口配置模型地址、模型名和 Key。不要提交真实密钥。
