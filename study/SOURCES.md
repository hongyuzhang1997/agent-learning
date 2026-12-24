# 资料来源、版本与许可

- 抓取日期：2026-12-24
- 获取方式：从 GitHub 按需浅克隆并节选；只保留 4 周学习路线用到的章节、配图与代码。
- 用途：个人学习整理，私有仓库内使用；不要用于商业再分发。
- 与上游差异：为便于离线阅读，`hello-agents` 与 `12-factor-agents` 的 Markdown 中远程图片地址改写为本地相对路径；其余正文未改动。

| 本地目录 | 上游仓库 | 抓取 commit | 许可 | 收录范围 |
| --- | --- | --- | --- | --- |
| `hello-agents/` | [datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents) | `8e7cfaac` | CC BY-NC-SA 4.0（非商用，见 `LICENSE.txt`） | 中文前言、第 1–4 / 6–10 / 12 / 16 章正文与配图、这些章节的 `code/`、Extra01 / Extra02、README、LICENSE |
| `langchain-academy/` | [langchain-ai/langchain-academy](https://github.com/langchain-ai/langchain-academy) | `c91e13b7` | MIT（见 `LICENSE`） | 全部 `module-0` ~ `module-6`、README、requirements |
| `all-in-rag/` | [datawhalechina/all-in-rag](https://github.com/datawhalechina/all-in-rag) | `df207797` | CC BY-NC-SA 4.0（非商用，见 `LICENSE-CC-BY-NC-SA-4.0.txt`） | 第 2–4 章正文与配图、`code/C2`–`code/C4`、上游 README |
| `ai-agents-for-beginners/` | [microsoft/ai-agents-for-beginners](https://github.com/microsoft/ai-agents-for-beginners) | `f0de570a` | MIT（见 `LICENSE`） | 中文翻译全量（`translations/zh-CN/`、`translated_images/zh-CN/`）；英文原课 02 / 04 / 05 / 07 / 08 / 10 / 11 / 12 / 13 / 18 与 `tests/`；上游 README |
| `12-factor-agents/` | [humanlayer/12-factor-agents](https://github.com/humanlayer/12-factor-agents) | `d20c7283` | 代码 Apache-2.0；正文 CC BY-SA 4.0（见 `LICENSE` 与 README） | README、`content/`、正文引用的 `img/`（上游缺失的 `195-factor-09-errors.gif` 除外） |
| `ai-agent-book/` | [bojieli/ai-agent-book](https://github.com/bojieli/ai-agent-book) | `2531d2b5` | Apache-2.0（见 `LICENSE.md`） | `book/chapter1.md`、`book/chapter10.md` 及其配图、`docs/zh-CN/LEARNING.md`、上游 README |

## 使用注意

1. `hello-agents` 与 `all-in-rag` 采用 **CC BY-NC-SA 4.0（署名—非商业性使用—相同方式共享）**：仅限个人学习，不得用于商业用途；如再分发需保留署名并采用相同许可。
2. `12-factor-agents` 的代码是 Apache-2.0，但 README / `content/` 正文是 CC BY-SA 4.0，引用时注意署名。
3. 未收录内容（需要时回上游仓库）：
   - `hello-agents`：英文版；第 5 章（低代码）、第 11 章（Agentic-RL）、第 13–15 章综合案例。
   - `langchain-academy`：无（全部模块已收），但部署与环境部分本路线不要求。
   - `all-in-rag`：第 1、5–9 章与 `data/` 数据目录。
   - `ai-agents-for-beginners`：原英文未选课程（中文翻译已收全）；`00-course-setup` 的英文原目录。
   - `12-factor-agents`：`workshops/`、`packages/` 代码与示例。
   - `ai-agent-book`：其余章节、111 个实验代码、PDF/EPUB 与多语言译本。
4. 课程代码默认多用 OpenAI / Anthropic / Azure 等模型或平台；运行时请改成本地 `.env` 的火山 / DeepSeek OpenAI 兼容接口，不要为了课程注册 Azure。课程内容只按 README / 目录核对并本地留存，未逐门执行验证。
5. 所有学习练习只使用虚构项目 `SodiumTrike-Demo` 与合成数据，不涉及公司资料。
