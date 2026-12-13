# LEARNVERSE — Reference Architecture & Open-Source Research (Prompt 02)

This document synthesizes architectural, implementation, dependency, and licensing research across the 13 reference projects studied prior to building LEARNVERSE's Prompt 02 AI Tutor, Document Intelligence, and Hybrid RAG engine.

---

## Summary Comparison & Licensing Matrix

| Project | Category | License | Commercial Use | Role in LEARNVERSE |
| :--- | :--- | :--- | :--- | :--- |
| **LangGraph** | Agent Orchestration | MIT | Yes | **Adopted** (`langgraph` stateful tutor graph) |
| **LiteLLM** | Multi-Provider LLM | MIT | Yes | **Adopted** (`litellm` unified router & streaming) |
| **RAGFlow** | Document & RAG Pipeline | Apache-2.0 | Yes | **Pattern Adapted** (layout-aware chunking & citation traceability) |
| **Qdrant** | Vector Database | Apache-2.0 | Yes | **Adopted** (`qdrant-client` local/remote hybrid vector store) |
| **FlagEmbedding / BGE** | Embeddings & Reranking | MIT | Yes | **Adopted via FastEmbed** (Apache-2.0 ONNX BGE models) |
| **Docling** | Document Parsing | MIT | Yes | **Optional / Pattern Adapted** (structured layout & tables) |
| **PaddleOCR** | Scanned Document OCR | Apache-2.0 | Yes | **Adopted via RapidOCR** (Apache-2.0 PaddleOCR ONNX weights) |
| **MinerU** | Academic PDF Extraction | GPL-3.0 | **Restricted (Copyleft)** | **Rejected** as direct dependency due to GPL-3.0 |
| **Dify** | LLM App Platform | Dify Open Source (Apache-2.0 + SaaS restriction) | Restricted for SaaS | **Pattern Adapted** (provider registry & dataset UX) |
| **MaxKB** | Enterprise KB Platform | GPL-3.0 | **Restricted (Copyleft)** | **Rejected** as code dependency; UX patterns adapted |
| **FastGPT** | KB & Workflow Engine | FastGPT License (Apache-2.0 + SaaS restriction) | Restricted for SaaS | **Pattern Adapted** (multi-index KB & QA chunk enrichment) |
| **Langfuse** | LLM Observability | MIT (Core) | Yes | **Adopted** (optional SDK/telemetry hook) |
| **SymPy** | Symbolic Math Engine | BSD-3-Clause | Yes | **Adopted** (`sympy` deterministic math tool) |

---

## 1. LangGraph (`langchain-ai/langgraph`)

1. **What it does**: Provides a stateful, cyclical, directed-graph execution runtime for multi-step LLM agents with typed state schemas, conditional routing, tool nodes, checkpointing, and token/node event streaming.
2. **Useful patterns**: `TypedDict` state reducers, conditional edge routers (`add_conditional_edges`), tool-execution loops, and `astream` / event-stream hooks.
3. **Specific features adopted**: Stateful `StateGraph` orchestration inside `backend/app/agents/orchestrator.py` routing across intent/mode classification, bounded conversation context loading, document retrieval, SymPy deterministic math evaluation, response streaming, and citation verification.
4. **Adapted vs. copied**: Rather than storing conversation state in LangGraph's external checkpointer database, LEARNVERSE persists messages and metadata in its existing SQLAlchemy `Conversation` and `Message` tables and hydrates a bounded window (`last N turns`) into the graph state per turn.
5. **Unnecessary features**: Multi-actor cloud LangGraph Platform deployment server and human-in-the-loop pause/interrupt webhooks (not needed for single-turn streaming tutor responses).
6. **Licensing**: MIT License — commercially permissive.
7. **Dependencies & compatibility**: `langgraph` installs cleanly on Python 3.12 with Pydantic v2.
8. **LEARNVERSE target modules**: `backend/app/agents/orchestrator.py`, `backend/app/modules/tutor/`, `backend/app/services/tutor_service.py`.

## 2. LiteLLM (`BerriAI/litellm`)

1. **What it does**: Normalizes chat completions, streaming, tool calling, retries, timeouts, and token usage accounting across 100+ providers (OpenAI, Anthropic, Google Gemini, OpenAI-compatible endpoints, Ollama/vLLM, Qwen/DashScope, DeepSeek).
2. **Useful patterns**: Unified `litellm.acompletion(..., stream=True)` contract, model string normalization (`openai/...`, `anthropic/...`, `gemini/...`, `deepseek/...`), fallback lists, and normalized exception classes.
3. **Specific features adopted**: Multi-provider abstraction, streaming chunk normalization, timeout/retry handling, fallback model routing, and token usage extraction inside `backend/app/integrations/ai_provider.py`.
4. **Adapted vs. copied**: Instead of running LiteLLM's standalone proxy microservice, LEARNVERSE embeds `litellm` directly behind `LLMProviderAdapter` and layers encrypted per-user credential storage + strict secret redaction on top.
5. **Unnecessary features**: LiteLLM's standalone Postgres virtual-key proxy server and Prisma schema (LEARNVERSE already manages users, subscriptions, and credits in SQLAlchemy).
6. **Licensing**: MIT License — commercially permissive.
7. **Dependencies & compatibility**: `litellm` works cleanly on Python 3.12 with `httpx` and `pydantic`.
8. **LEARNVERSE target modules**: `backend/app/integrations/ai_provider.py`, `backend/app/core/config.py`, `backend/app/api/routes/tutor.py`, `backend/app/api/routes/users.py`.

## 3. RAGFlow (`infiniflow/ragflow`)

1. **What it does**: Deep document understanding and RAG engine emphasizing layout-aware PDF parsing (headings, multi-column reading order, tables), hybrid retrieval, and sentence-level grounded citations.
2. **Useful patterns**: Preserving document structural metadata (page number, section heading, chunk index, table markdown) inside chunks so citations remain verifiable and traceable.
3. **Specific features adopted**: Page/heading-aware semantic chunking, table preservation, and post-generation citation validation checking that cited `document_id` and `page_number` actually exist in retrieved user-owned chunks.
4. **Adapted vs. copied**: Implemented lightweight, format-specific Python parsers (`pypdf` + `pdfplumber` + `python-docx` + `python-pptx` + `RapidOCR`) rather than deploying RAGFlow's heavy Infinity/Elasticsearch/Redis/Docker-only stack.
5. **Unnecessary features**: Full RAGFlow UI, multi-service Elasticsearch/Infinity clusters, and agent flow canvas.
6. **Licensing**: Apache-2.0 — commercially permissive.
7. **Dependencies & compatibility**: Patterns adapted natively in pure Python without RAGFlow runtime dependencies.
8. **LEARNVERSE target modules**: `backend/app/integrations/document_pipeline.py`, `backend/app/services/rag_service.py`.

## 4. Qdrant (`qdrant/qdrant` & `qdrant-client`)

1. **What it does**: Rust vector database supporting dense vectors, sparse BM25/SPLADE vectors, Reciprocal Rank Fusion (RRF) hybrid queries, and strict payload metadata filtering (`Filter(must=[FieldCondition(key="user_id", ...)])`).
2. **Useful patterns**: Mandatory `user_id` + `document_id` payload indexing, hybrid dense+sparse retrieval, and single-client switching between remote Qdrant (`QDRANT_URL`) and embedded local Qdrant persistence (`QdrantClient(path=...)`) for zero-infra development.
3. **Specific features adopted**: `qdrant-client` hybrid vector storage with strict `user_id` tenant filter on every query and deletion by `document_id` filter.
4. **Adapted vs. copied**: Dual-mode initialization: connects to `QDRANT_URL` when configured in production/Docker, and transparently falls back to local disk-backed embedded Qdrant (`./storage/qdrant`) or SQLite lexical+vector fallback if Qdrant server is unreachable.
5. **Unnecessary features**: Distributed Qdrant sharding/Raft clustering configuration in local dev.
6. **Licensing**: Apache-2.0 — commercially permissive.
7. **Dependencies & compatibility**: `qdrant-client` (pure Python + gRPC/HTTP + local embedded mode) works cleanly on Windows Python 3.12.
8. **LEARNVERSE target modules**: `backend/app/integrations/document_pipeline.py`, `backend/app/services/rag_service.py`.

## 5. FlagEmbedding / BGE (`FlagOpen/FlagEmbedding` & `fastembed`)

1. **What it does**: BAAI's BGE family (`BAAI/bge-small-en-v1.5`, `BAAI/bge-m3`, `BAAI/bge-reranker-*`) provides dense semantic embeddings, lexical sparse weights, and cross-encoder reranking.
2. **Useful patterns**: Two-stage retrieval (fast first-stage dense+sparse recall followed by lexical/cross-encoder reranking) and configurable embedding dimensions.
3. **Specific features adopted**: Configured `BAAI/bge-small-en-v1.5` / `BAAI/bge-m3` integration via **FastEmbed** (`fastembed`, ONNX Runtime) plus a deterministic lightweight sparse/BM25 lexical scorer so hybrid retrieval and reranking run on CPU without requiring multi-GB PyTorch/CUDA installations.
4. **Adapted vs. copied**: Using Qdrant's `fastembed` (Apache-2.0) instead of raw `FlagEmbedding`+PyTorch avoids 2+ GB GPU dependencies while remaining API-compatible with BGE embeddings and Qdrant sparse vectors.
5. **Unnecessary features**: Training/fine-tuning scripts and multi-GPU DDP trainers.
6. **Licensing**: FlagEmbedding & BAAI BGE-M3 / bge-small weights: MIT; FastEmbed runtime: Apache-2.0.
7. **Dependencies & compatibility**: `fastembed` uses `onnxruntime` on Python 3.12 CPU with automatic graceful fallback if offline model download is unavailable.
8. **LEARNVERSE target modules**: `backend/app/integrations/document_pipeline.py`, `backend/app/services/rag_service.py`.

## 6. Document Parsing & OCR (`Docling`, `PaddleOCR`, `MinerU`)

1. **What they do**:
   - **Docling** (MIT, IBM/LF AI): Structured parsing for PDF, DOCX, PPTX, tables, and headings.
   - **PaddleOCR** (Apache-2.0): Multilingual OCR detection + recognition for scanned pages and images.
   - **MinerU** (GPL-3.0): Academic PDF-to-Markdown pipeline.
2. **Decision & licensing**:
   - **MinerU rejected** as a runtime dependency because GPL-3.0 is copyleft and incompatible with proprietary/commercial distribution.
   - **Adopted practical multi-parser pipeline**: `pypdf` (BSD-3-Clause) + `pdfplumber` (MIT) for native PDFs and tables, `python-docx` (MIT) for `.docx`, `python-pptx` (MIT) for `.pptx`, and `rapidocr-onnxruntime` (Apache-2.0, packaging PaddleOCR ONNX models cleanly without full PaddlePaddle framework bloat) for `.png`/`.jpg`/`.jpeg` and scanned low-text PDF pages, plus an optional `Docling` adapter hook if installed.
3. **LEARNVERSE target modules**: `backend/app/integrations/document_pipeline.py`, `backend/app/workers/tasks.py`.

## 7. Chinese AI Ecosystems (`Dify`, `MaxKB`, `FastGPT`)

1. **What they do**: Visual LLM workflow builders, dataset/knowledge-base management consoles, provider registries, and multi-channel Q&A applications.
2. **Patterns adapted**:
   - **From Dify**: Clean provider/model capability registry (`supports_streaming`, `supports_tools`, `context_window`), per-user encrypted API key configuration in Settings, and explicit distinction between configured vs. unconfigured providers.
   - **From FastGPT**: Bounded conversation memory windowing, document collection/subset scoping when querying (`document_ids` filter in Tutor), and structured chunk metadata payloads.
   - **From MaxKB**: Simple document status lifecycle (`uploaded -> extracting -> chunking -> indexing -> ready | failed`) with visible error messages and one-click reprocess action.
3. **Rejected / licensing**: No source code copied; `MaxKB` (GPL-3.0) and `Dify`/`FastGPT` (SaaS-restricted licenses) are studied strictly for architectural patterns.
4. **LEARNVERSE target modules**: `backend/app/services/provider_registry.py`, `backend/app/services/rag_service.py`, `frontend/src/features/tutor/TutorPage.tsx`, `frontend/src/features/library/LibraryPage.tsx`, `frontend/src/features/settings/SettingsPage.tsx`.

## 8. Langfuse (`langfuse/langfuse`) & SymPy (`sympy/sympy`)

1. **Langfuse (MIT License)**:
   - **Patterns adopted**: Structured trace/span capture recording provider, model, latency (ms), prompt/completion tokens, retrieval latency, retrieved chunk count, reranking latency, and errors without logging raw API keys or sensitive document content.
   - **Integration**: Optional `langfuse` SDK hook in `backend/app/integrations/observability.py`; operates transparently as a no-op/in-memory metric collector when `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` are absent.
2. **SymPy (BSD-3-Clause License)**:
   - **Patterns adopted**: Deterministic computer algebra tool (`solve`, `diff`, `integrate`, `simplify`, `limit`, `Matrix` eigenvalues/determinants, statistical/expression evaluation) invoked safely via `sympy.parsing.sympy_parser` without `eval()` or `exec()` on arbitrary user Python code.
   - **LEARNVERSE target modules**: `backend/app/agents/math_tool.py`, `backend/app/agents/orchestrator.py`.
