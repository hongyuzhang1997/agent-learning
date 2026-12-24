# hello-agents（主教材 · 中文）

- 上游仓库：[datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents)（commit `8e7cfaac`，抓取日期 2026-12-24）
- 许可：CC BY-NC-SA 4.0（非商用，见 [LICENSE.txt](LICENSE.txt)）
- 完整原目录见 [UPSTREAM-README.md](UPSTREAM-README.md)。本目录只收录 4 周路线用到的**中文正文、配图与代码**；英文版及第 5、11、13–15 章未收录，需要时回上游仓库看。

## 章节

- [前言](docs/%E5%89%8D%E8%A8%80.md)
- [第一章 初识智能体](docs/chapter1/%E7%AC%AC%E4%B8%80%E7%AB%A0%20%E5%88%9D%E8%AF%86%E6%99%BA%E8%83%BD%E4%BD%93.md)
- [第二章 智能体发展史](docs/chapter2/%E7%AC%AC%E4%BA%8C%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E5%8F%91%E5%B1%95%E5%8F%B2.md)
- [第三章 大语言模型基础](docs/chapter3/%E7%AC%AC%E4%B8%89%E7%AB%A0%20%E5%A4%A7%E8%AF%AD%E8%A8%80%E6%A8%A1%E5%9E%8B%E5%9F%BA%E7%A1%80.md)
- [第四章 智能体经典范式构建](docs/chapter4/%E7%AC%AC%E5%9B%9B%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E7%BB%8F%E5%85%B8%E8%8C%83%E5%BC%8F%E6%9E%84%E5%BB%BA.md)
- [第六章 框架开发实践](docs/chapter6/%E7%AC%AC%E5%85%AD%E7%AB%A0%20%E6%A1%86%E6%9E%B6%E5%BC%80%E5%8F%91%E5%AE%9E%E8%B7%B5.md)
- [第七章 构建你的Agent框架](docs/chapter7/%E7%AC%AC%E4%B8%83%E7%AB%A0%20%E6%9E%84%E5%BB%BA%E4%BD%A0%E7%9A%84Agent%E6%A1%86%E6%9E%B6.md)
- [第八章 记忆与检索](docs/chapter8/%E7%AC%AC%E5%85%AB%E7%AB%A0%20%E8%AE%B0%E5%BF%86%E4%B8%8E%E6%A3%80%E7%B4%A2.md)
- [第九章 上下文工程](docs/chapter9/%E7%AC%AC%E4%B9%9D%E7%AB%A0%20%E4%B8%8A%E4%B8%8B%E6%96%87%E5%B7%A5%E7%A8%8B.md)
- [第十章 智能体通信协议](docs/chapter10/%E7%AC%AC%E5%8D%81%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E9%80%9A%E4%BF%A1%E5%8D%8F%E8%AE%AE.md)
- [第十二章 智能体性能评估](docs/chapter12/%E7%AC%AC%E5%8D%81%E4%BA%8C%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E6%80%A7%E8%83%BD%E8%AF%84%E4%BC%B0.md)
- [第十六章 毕业设计](docs/chapter16/%E7%AC%AC%E5%8D%81%E5%85%AD%E7%AB%A0%20%E6%AF%95%E4%B8%9A%E8%AE%BE%E8%AE%A1.md)

## 配套代码

- [code/chapter4](code/chapter4/ReAct.py)：`ReAct.py`、`Plan_and_solve.py`、`Reflection.py`、`llm_client.py`、`tools.py`
- [code/chapter6](code/chapter6/Langgraph/Dialogue_System.py)：AutoGen / CAMEL / LangGraph 等框架示例（本路线重点看 LangGraph）
- [code/chapter7](code/chapter7/my_react_agent.py)：从零实现 Agent 框架与测试
- [code/chapter8](code/chapter8/01_MemoryTool_Basic_Operations.py)、[code/chapter9](code/chapter9/README.md)、[code/chapter10](code/chapter10/02_Connect2MCP.py)、[code/chapter12](code/chapter12/README.md)

## Extra-Chapter

- [Extra01-面试问题总结.md](Extra-Chapter/Extra01-%E9%9D%A2%E8%AF%95%E9%97%AE%E9%A2%98%E6%80%BB%E7%BB%93.md)
- [Extra01-参考答案.md](Extra-Chapter/Extra01-%E5%8F%82%E8%80%83%E7%AD%94%E6%A1%88.md)
- [Extra02-上下文工程补充知识.md](Extra-Chapter/Extra02-%E4%B8%8A%E4%B8%8B%E6%96%87%E5%B7%A5%E7%A8%8B%E8%A1%A5%E5%85%85%E7%9F%A5%E8%AF%86.md)

> 代码里 `.env.example` / `.env copy` 是示例配置；运行前按你本地 `.env` 的火山 / DeepSeek OpenAI 兼容接口配置模型地址、模型名和 Key。不要提交真实密钥。
