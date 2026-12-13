# LEARNVERSE — Document Intelligence & Hybrid RAG Pipeline

## 1. Supported Formats & Parsers

Implemented in `backend/app/integrations/document_pipeline.py` (`extract_document_segments`):

| Format | Parser / Engine | Details |
| :--- | :--- | :--- |
| `.pdf` | `pypdf` + `pdfplumber` + `rapidocr-onnxruntime` | Native text + table markdown extraction; OCR fallback on low-text pages with embedded images |
| `.docx` | `python-docx` | Heading hierarchy, paragraphs, and tables |
| `.pptx` | `python-pptx` | Slide titles, text frames, and speaker notes |
| `.txt`, `.md`, `.csv` | Native decoder | UTF-8 / CP1252 / Latin-1 decoding with Markdown heading segmentation |
| `.png`, `.jpg`, `.jpeg`, `.webp` | `rapidocr-onnxruntime` | PaddleOCR ONNX weights via ONNX Runtime CPU |

## 2. Chunking, Embeddings & Vector Storage

- **Semantic Chunker** (`chunk_segments`): Splits along paragraph and heading boundaries (`max_chars=1400`, `overlap_chars=180`), recording `page_number`, `section_title`, and `token_count` on SQL `DocumentChunk` rows.
- **Embeddings** (`EmbeddingService`): Uses `fastembed` (`BAAI/bge-small-en-v1.5` default, configurable to `BAAI/bge-m3`) via ONNX Runtime without PyTorch GPU dependencies, falling back deterministically (`deterministic_hash_384`) in offline environments.
- **Vector Store** (`QdrantVectorStore`): Uses `qdrant-client`. Connects to `QDRANT_URL` when set, or local disk-persisted Qdrant (`./storage/qdrant`) automatically.

## 3. Hybrid Retrieval, Reranking & Citation Validation

Implemented in `backend/app/services/rag_service.py`:

1. **Tenant Isolation**: Every vector upsert includes `user_id` and `document_id`. Every Qdrant search applies `Filter(must=[FieldCondition(key="user_id", ...)])`, and explicit `document_ids` are ownership-checked against SQLAlchemy `Document.user_id`.
2. **Hybrid Scoring**: Combines Qdrant cosine dense similarity (`0.62`) + SQL lexical term/heading overlap (`0.38`) + exact phrase boost (`0.25`).
3. **Prompt Injection Guard**: Retrieved excerpts are wrapped in `<retrieved_document_excerpts untrusted="true">` with explicit system instructions to treat document text strictly as passive untrusted data.
4. **Citation Validation**: `validate_and_build_citations` verifies every `[Source N]` marker against actual retrieved chunks so invented page numbers or cross-tenant sources are never emitted.
