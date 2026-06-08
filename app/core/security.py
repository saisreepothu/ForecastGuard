import re
from pathlib import Path

try:
    from fastapi import HTTPException, UploadFile, status
except ModuleNotFoundError:
    UploadFile = object

    class HTTPException(Exception):
        def __init__(self, status_code: int, detail: str) -> None:
            super().__init__(detail)
            self.status_code = status_code
            self.detail = detail

    class status:
        HTTP_401_UNAUTHORIZED = 401

from app.core.config import settings


EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
SECRET_RE = re.compile(
    r"(?i)\b(api[_-]?key|secret|token|password|private[_-]?key)\b\s*[:=]\s*['\"]?[\w.\-+/=]{8,}"
)


def require_bearer_token(authorization: str | None) -> None:
    expected = f"Bearer {settings.api_token}"
    if authorization != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid bearer token.",
        )


def redact_sensitive_text(text: str) -> str:
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = SSN_RE.sub("[REDACTED_SSN]", text)
    text = SECRET_RE.sub("[REDACTED_SECRET]", text)
    return text


async def validate_upload(file: UploadFile) -> bytes:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise HTTPException(status_code=400, detail="Only CSV and XLSX uploads are allowed.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Upload is empty.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Upload exceeds file-size limit.")
    return content


def validate_question(question: str) -> str:
    normalized = " ".join(question.strip().split())
    if not normalized:
        raise HTTPException(status_code=400, detail="Question is required.")
    if len(normalized) > settings.max_query_chars:
        raise HTTPException(status_code=413, detail="Question exceeds query length limit.")
    return redact_sensitive_text(normalized)
