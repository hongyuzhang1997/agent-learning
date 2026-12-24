# all-in-rag（RAG 专题参考 · 中文）

- 上游仓库：[datawhalechina/all-in-rag](https://github.com/datawhalechina/all-in-rag)（commit `df207797`，抓取日期 2026-12-24）
- 许可：CC BY-NC-SA 4.0（非商用，见 [LICENSE-CC-BY-NC-SA-4.0.txt](LICENSE-CC-BY-NC-SA-4.0.txt)）
- 完整介绍见 [UPSTREAM-README.md](UPSTREAM-README.md)。本目录只收录做 M4 RAG 需要的第 2–4 章正文、配图与对应代码，用第 3 周。

## 第 2 章：数据准备
- [04_data_load.md](docs/chapter2/04_data_load.md)
- [05_text_chunking.md](docs/chapter2/05_text_chunking.md)

## 第 3 章：向量嵌入与向量库
- [06_vector_embedding.md](docs/chapter3/06_vector_embedding.md)
- [07_multimodal_embedding.md](docs/chapter3/07_multimodal_embedding.md)
- [08_vector_db.md](docs/chapter3/08_vector_db.md)
- [09_milvus.md](docs/chapter3/09_milvus.md)
- [10_index_optimization.md](docs/chapter3/10_index_optimization.md)

## 第 4 章：检索与查询
- [11_hybrid_search.md](docs/chapter4/11_hybrid_search.md)
- [12_query_construction.md](docs/chapter4/12_query_construction.md)
- [13_text2sql.md](docs/chapter4/13_text2sql.md)
- [14_query_rewriting.md](docs/chapter4/14_query_rewriting.md)
- [15_advanced_retrieval_techniques.md](docs/chapter4/15_advanced_retrieval_techniques.md)

## 配套代码
- 第 2 章：[01_unstructured_example.py](code/C2/01_unstructured_example.py)、[02_character_splitter.py](code/C2/02_character_splitter.py)、[03_recursive_character_splitter.py](code/C2/03_recursive_character_splitter.py)、[04_semantic_chunker.py](code/C2/04_semantic_chunker.py)
- 第 3 章：[01_bge_visualized.py](code/C3/01_bge_visualized.py)、[02_langchain_faiss.py](code/C3/02_langchain_faiss.py)、[03_llamaindex_vector.py](code/C3/03_llamaindex_vector.py)、[04_multi_milvus.py](code/C3/04_multi_milvus.py)、[05_sentence_window_retrieval.py](code/C3/05_sentence_window_retrieval.py)
- 第 4 章：[01_hybrid_search.py](code/C4/01_hybrid_search.py)、[02_text_to_metadata_filter.py](code/C4/02_text_to_metadata_filter.py)、[03_text2sql_demo.py](code/C4/03_text2sql_demo.py)、[05_llm_based_routing.py](code/C4/05_llm_based_routing.py)、[07_rerank_and_refine.py](code/C4/07_rerank_and_refine.py)
- 其余脚本与数据在 `code/C2/`、`code/C3/`、`code/C4/` 目录里

> 这不是多 Agent / LangGraph 主课；LangGraph 只出现在其中单 Agent 自评的一节。工作台主线仍以 `hello-agents` + `langchain-academy` 为准。
