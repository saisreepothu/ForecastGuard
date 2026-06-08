import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.models import Document, DocumentChunk
from app.core.security import redact_sensitive_text


CHUNK_WORDS = 120
CHUNK_OVERLAP = 25


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_.$%-]+", text.lower())


class JsonDocumentStore:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or settings.data_dir
        self.docs_path = self.data_dir / "documents.jsonl"
        self.chunks_path = self.data_dir / "chunks.jsonl"

    def reset(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.docs_path.write_text("", encoding="utf-8")
        self.chunks_path.write_text("", encoding="utf-8")

    def add_document(
        self,
        *,
        text: str,
        source: str,
        upload_user: str = "system",
        **metadata: Any,
    ) -> Document:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        redacted = redact_sensitive_text(text)
        doc_id = sha256_text(source + redacted)[:16]
        doc = Document(
            id=doc_id,
            text=redacted,
            source=source,
            upload_user=upload_user,
            ingested_at=datetime.now(timezone.utc),
            sha256=sha256_text(redacted),
            **metadata,
        )
        with self.docs_path.open("a", encoding="utf-8") as fh:
            fh.write(doc.model_dump_json() + "\n")
        with self.chunks_path.open("a", encoding="utf-8") as fh:
            for chunk in chunk_document(doc):
                fh.write(chunk.model_dump_json() + "\n")
        return doc

    def load_chunks(self) -> list[DocumentChunk]:
        if not self.chunks_path.exists():
            return []
        chunks: list[DocumentChunk] = []
        with self.chunks_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    chunks.append(DocumentChunk.model_validate(json.loads(line)))
        return chunks


def chunk_document(doc: Document) -> list[DocumentChunk]:
    words = doc.text.split()
    chunks: list[DocumentChunk] = []
    step = max(1, CHUNK_WORDS - CHUNK_OVERLAP)
    for idx, start in enumerate(range(0, len(words), step)):
        text = " ".join(words[start : start + CHUNK_WORDS])
        if not text:
            continue
        metadata = {
            "company": doc.company,
            "ticker": doc.ticker,
            "year": doc.year,
            "filing_type": doc.filing_type,
            "sector": doc.sector,
            "geography": doc.geography,
            "risk_category": doc.risk_category,
            "upload_user": doc.upload_user,
            "ingested_at": doc.ingested_at.isoformat(),
            "document_sha256": doc.sha256,
        }
        chunk_hash = sha256_text(f"{doc.id}:{idx}:{text}")
        chunks.append(
            DocumentChunk(
                id=f"{doc.id}-{idx}",
                document_id=doc.id,
                text=text,
                source=doc.source,
                metadata=metadata,
                sha256=chunk_hash,
            )
        )
    return chunks
