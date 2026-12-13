"""Document parsing, OCR, semantic chunking, BGE FastEmbed embeddings, and Qdrant store."""

from __future__ import annotations

import hashlib
import io
import logging
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger("learnverse.documents")


@dataclass(slots=True)
class ExtractedSegment:
    page_number: int
    section_title: str | None
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ChunkCandidate:
    chunk_index: int
    page_number: int
    section_title: str | None
    content: str
    token_count: int
    metadata: dict[str, Any] = field(default_factory=dict)


def extract_document_segments(
    file_path: Path, mime_type: str = ""
) -> tuple[list[ExtractedSegment], dict[str, Any]]:
    """Extract structured page/section text from PDF, DOCX, PPTX, TXT/MD/CSV, and images."""
    ext = file_path.suffix.lower()
    meta: dict[str, Any] = {"parser": "unknown", "ocr_used": False, "page_count": 1}

    if ext == ".pdf" or mime_type == "application/pdf":
        return _extract_pdf(file_path)
    if ext == ".docx":
        return _extract_docx(file_path)
    if ext == ".pptx":
        return _extract_pptx(file_path)
    if ext in {".png", ".jpg", ".jpeg", ".webp"} or mime_type.startswith("image/"):
        text, ocr_meta = _run_ocr_on_image_path(file_path)
        meta.update(ocr_meta)
        segments = (
            [ExtractedSegment(page_number=1, section_title="OCR Image Text", text=text)]
            if text.strip()
            else []
        )
        return segments, meta

    # Plaintext / Markdown / CSV
    raw = file_path.read_bytes()
    decoded = _decode_bytes(raw)
    meta["parser"] = "text_reader"
    segments = _split_markdown_sections(decoded)
    meta["page_count"] = max(1, len(segments))
    return segments, meta


def _decode_bytes(raw: bytes) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _split_markdown_sections(text: str) -> list[ExtractedSegment]:
    lines = text.splitlines()
    segments: list[ExtractedSegment] = []
    current_heading: str | None = "Document Content"
    buffer: list[str] = []

    for line in lines:
        heading_match = re.match(r"^(#{1,4})\s+(.+)$", line.strip())
        if heading_match:
            body = "\n".join(buffer).strip()
            if body:
                segments.append(
                    ExtractedSegment(page_number=1, section_title=current_heading, text=body)
                )
            current_heading = heading_match.group(2).strip()[:200]
            buffer = []
        else:
            buffer.append(line)

    tail = "\n".join(buffer).strip()
    if tail:
        segments.append(ExtractedSegment(page_number=1, section_title=current_heading, text=tail))
    return segments


def _extract_pdf(file_path: Path) -> tuple[list[ExtractedSegment], dict[str, Any]]:
    from pypdf import PdfReader

    reader = PdfReader(str(file_path))
    segments: list[ExtractedSegment] = []
    ocr_used = False
    tables_count = 0

    plumber_tables: dict[int, list[str]] = {}
    try:
        import pdfplumber

        with pdfplumber.open(str(file_path)) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                extracted_tables = page.extract_tables() or []
                rendered_tables: list[str] = []
                for tbl in extracted_tables:
                    rows = [
                        " | ".join((cell or "").strip().replace("\n", " ") for cell in row)
                        for row in tbl
                        if row
                    ]
                    if rows:
                        tables_count += 1
                        rendered_tables.append("\n".join(rows))
                if rendered_tables:
                    plumber_tables[idx] = rendered_tables
    except Exception as exc:  # pragma: no cover - optional table fallback
        logger.debug("pdfplumber table extraction skipped: %s", exc)

    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if len(text) < 25:
            # Attempt OCR on embedded page images if native text layer is missing/sparse
            ocr_texts: list[str] = []
            try:
                for image_file in getattr(page, "images", []):
                    ocr_out = _run_ocr_on_bytes(image_file.data)
                    if ocr_out:
                        ocr_texts.append(ocr_out)
            except Exception as exc:
                logger.debug("PDF embedded image OCR skipped on page %d: %s", page_num, exc)
            if ocr_texts:
                ocr_used = True
                text = "\n".join(ocr_texts).strip()

        if page_num in plumber_tables:
            table_block = "\n\n[Extracted Table]\n" + "\n\n".join(plumber_tables[page_num])
            text = (text + table_block).strip()

        if text:
            first_line = text.splitlines()[0].strip()[:120]
            segments.append(
                ExtractedSegment(
                    page_number=page_num,
                    section_title=first_line if len(first_line) > 3 else f"Page {page_num}",
                    text=text,
                    metadata={"has_tables": page_num in plumber_tables},
                )
            )

    return segments, {
        "parser": "pypdf+pdfplumber",
        "ocr_used": ocr_used,
        "page_count": len(reader.pages),
        "tables_extracted": tables_count,
    }


def _extract_docx(file_path: Path) -> tuple[list[ExtractedSegment], dict[str, Any]]:
    from docx import Document as DocxDocument

    doc = DocxDocument(str(file_path))
    segments: list[ExtractedSegment] = []
    current_heading = "Document Overview"
    buffer: list[str] = []

    for para in doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        style_name = (para.style.name if para.style else "") or ""
        if style_name.lower().startswith("heading"):
            if buffer:
                segments.append(
                    ExtractedSegment(
                        page_number=max(1, len(segments) + 1),
                        section_title=current_heading,
                        text="\n".join(buffer),
                    )
                )
                buffer = []
            current_heading = txt[:200]
        else:
            buffer.append(txt)

    for tbl in doc.tables:
        rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in tbl.rows]
        if rows:
            buffer.append("[Table]\n" + "\n".join(rows))

    if buffer:
        segments.append(
            ExtractedSegment(
                page_number=max(1, len(segments) + 1),
                section_title=current_heading,
                text="\n".join(buffer),
            )
        )

    return segments, {
        "parser": "python-docx",
        "ocr_used": False,
        "page_count": max(1, len(segments)),
    }


def _extract_pptx(file_path: Path) -> tuple[list[ExtractedSegment], dict[str, Any]]:
    from pptx import Presentation

    prs = Presentation(str(file_path))
    segments: list[ExtractedSegment] = []
    for idx, slide in enumerate(prs.slides, start=1):
        title = None
        texts: list[str] = []
        if slide.shapes.title and slide.shapes.title.text:
            title = slide.shapes.title.text.strip()[:200]
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                t = shape.text_frame.text.strip()
                if t and t != title:
                    texts.append(t)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                texts.append(f"[Speaker Notes] {notes}")
        joined = "\n".join(texts).strip()
        if joined or title:
            segments.append(
                ExtractedSegment(
                    page_number=idx,
                    section_title=title or f"Slide {idx}",
                    text=joined or (title or ""),
                )
            )
    return segments, {
        "parser": "python-pptx",
        "ocr_used": False,
        "page_count": max(1, len(prs.slides)),
    }


_rapid_ocr_engine: Any | None = None


def _get_rapid_ocr() -> Any | None:
    global _rapid_ocr_engine
    if _rapid_ocr_engine is not None:
        return _rapid_ocr_engine
    try:
        from rapidocr_onnxruntime import RapidOCR

        _rapid_ocr_engine = RapidOCR()
        return _rapid_ocr_engine
    except Exception as exc:  # pragma: no cover
        logger.warning("RapidOCR unavailable: %s", exc)
        return None


def _run_ocr_on_bytes(raw_bytes: bytes) -> str:
    ocr = _get_rapid_ocr()
    if ocr is None:
        return ""
    from PIL import Image

    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    result, _ = ocr(img)
    if not result:
        return ""
    return "\n".join(item[1] for item in result if len(item) >= 2 and item[1])


def _run_ocr_on_image_path(file_path: Path) -> tuple[str, dict[str, Any]]:
    ocr = _get_rapid_ocr()
    if ocr is None:
        return "", {"parser": "rapidocr_unavailable", "ocr_used": False, "page_count": 1}
    result, _ = ocr(str(file_path))
    lines = [item[1] for item in (result or []) if len(item) >= 2 and item[1]]
    return "\n".join(lines).strip(), {
        "parser": "rapidocr_onnxruntime",
        "ocr_used": True,
        "page_count": 1,
    }


def chunk_segments(
    segments: list[ExtractedSegment],
    *,
    max_chars: int = 1400,
    overlap_chars: int = 180,
) -> list[ChunkCandidate]:
    """Semantic paragraph-aware chunker preserving page numbers and section headings."""
    chunks: list[ChunkCandidate] = []
    chunk_index = 0

    for seg in segments:
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", seg.text) if p.strip()]
        if not paragraphs:
            continue
        current = ""
        for para in paragraphs:
            if len(para) > max_chars:
                if current:
                    chunks.append(
                        _make_chunk(chunk_index, seg.page_number, seg.section_title, current)
                    )
                    chunk_index += 1
                    current = ""
                for start in range(0, len(para), max_chars - overlap_chars):
                    slice_text = para[start : start + max_chars].strip()
                    if slice_text:
                        chunks.append(
                            _make_chunk(chunk_index, seg.page_number, seg.section_title, slice_text)
                        )
                        chunk_index += 1
                continue

            candidate = f"{current}\n\n{para}".strip() if current else para
            if len(candidate) <= max_chars:
                current = candidate
            else:
                chunks.append(_make_chunk(chunk_index, seg.page_number, seg.section_title, current))
                chunk_index += 1
                tail_overlap = current[-overlap_chars:] if len(current) > overlap_chars else current
                current = f"{tail_overlap}\n\n{para}".strip()

        if current:
            chunks.append(_make_chunk(chunk_index, seg.page_number, seg.section_title, current))
            chunk_index += 1

    return chunks


def _make_chunk(
    chunk_index: int, page_number: int, section_title: str | None, content: str
) -> ChunkCandidate:
    token_estimate = max(1, len(content.split()))
    return ChunkCandidate(
        chunk_index=chunk_index,
        page_number=page_number,
        section_title=section_title,
        content=content,
        token_count=token_estimate,
    )


class EmbeddingService:
    """BGE embedding engine via FastEmbed ONNX with deterministic offline fallback."""

    DIMENSION = 384

    def __init__(self) -> None:
        self._model: Any | None = None
        self._backend_name: str = "uninitialized"

    def _ensure_model(self) -> Any | None:
        if self._backend_name != "uninitialized":
            return self._model
        settings = get_settings()
        if settings.embedding_offline_fallback or settings.app_env == "test":
            self._model = None
            self._backend_name = "deterministic_hash_384"
            return None
        try:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(
                model_name=settings.embedding_model,
                local_files_only=not settings.embedding_allow_download,
            )
            # Trigger lightweight dimension probe
            probe = list(self._model.embed(["learnverse probe"]))
            if probe:
                self.DIMENSION = len(probe[0])
            self._backend_name = f"fastembed:{settings.embedding_model}"
        except Exception as exc:
            logger.warning(
                "FastEmbed model unavailable (%s); using deterministic lexical-hash vectors.",
                exc,
            )
            self._model = None
            self._backend_name = "deterministic_hash_384"
        return self._model

    @property
    def backend_name(self) -> str:
        self._ensure_model()
        return self._backend_name

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._ensure_model()
        if model is not None:
            try:
                return [vec.tolist() for vec in model.embed(texts)]
            except Exception as exc:
                logger.warning("FastEmbed runtime error (%s); falling back.", exc)
        return [_hash_embed(t, self.DIMENSION) for t in texts]


def _hash_embed(text: str, dim: int = 384) -> list[float]:
    """Deterministic normalized feature-hash embedding for offline/test environments."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-zA-Z0-9_]+", text.lower())
    if not tokens:
        return vec
    for tok in tokens:
        h = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % dim
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class QdrantVectorStore:
    """Tenant-isolated Qdrant vector store (remote Qdrant URL or local disk Qdrant)."""

    def __init__(self) -> None:
        self._client: Any | None = None
        self._collection_ensured = False

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        from qdrant_client import QdrantClient

        settings = get_settings()
        if settings.qdrant_url:
            self._client = QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key,
                timeout=10.0,
            )
        else:
            qdrant_dir = settings.qdrant_local_path.resolve()
            qdrant_dir.mkdir(parents=True, exist_ok=True)
            self._client = QdrantClient(path=str(qdrant_dir))
        return self._client

    def ensure_collection(self, vector_size: int) -> None:
        if self._collection_ensured:
            return
        from qdrant_client.models import Distance, VectorParams

        settings = get_settings()
        client = self._get_client()
        existing = {c.name for c in client.get_collections().collections}
        if settings.qdrant_collection_name not in existing:
            client.create_collection(
                collection_name=settings.qdrant_collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )
        self._collection_ensured = True

    def upsert_chunks(
        self,
        *,
        points: list[dict[str, Any]],
        vector_size: int,
    ) -> None:
        if not points:
            return
        from qdrant_client.models import PointStruct

        settings = get_settings()
        client = self._get_client()
        self.ensure_collection(vector_size)
        structs = [
            PointStruct(
                id=pt["id"],
                vector=pt["vector"],
                payload=pt["payload"],
            )
            for pt in points
        ]
        client.upsert(collection_name=settings.qdrant_collection_name, points=structs)

    def search_user_chunks(
        self,
        *,
        user_id: str,
        query_vector: list[float],
        document_ids: list[str] | None = None,
        limit: int = 8,
    ) -> list[dict[str, Any]]:
        from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue

        settings = get_settings()
        client = self._get_client()
        self.ensure_collection(len(query_vector))

        must_conditions: list[Any] = [
            FieldCondition(key="user_id", match=MatchValue(value=user_id))
        ]
        if document_ids:
            must_conditions.append(
                FieldCondition(key="document_id", match=MatchAny(any=document_ids))
            )

        response = client.query_points(
            collection_name=settings.qdrant_collection_name,
            query=query_vector,
            query_filter=Filter(must=must_conditions),
            limit=limit,
            with_payload=True,
        )
        hits = getattr(response, "points", []) or []
        return [
            {
                "id": str(h.id),
                "score": float(h.score or 0.0),
                "payload": dict(h.payload or {}),
            }
            for h in hits
        ]

    def delete_document_chunks(self, *, user_id: str, document_id: str) -> None:
        from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue

        settings = get_settings()
        client = self._get_client()
        existing = {c.name for c in client.get_collections().collections}
        if settings.qdrant_collection_name not in existing:
            return
        client.delete(
            collection_name=settings.qdrant_collection_name,
            points_selector=FilterSelector(
                filter=Filter(
                    must=[
                        FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                        FieldCondition(key="document_id", match=MatchValue(value=document_id)),
                    ]
                )
            ),
        )


_embedding_service: EmbeddingService | None = None
_vector_store: QdrantVectorStore | None = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


def get_vector_store() -> QdrantVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = QdrantVectorStore()
    return _vector_store
