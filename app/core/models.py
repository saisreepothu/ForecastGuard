from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


Severity = Literal["low", "medium", "high", "critical"]


class Document(BaseModel):
    id: str
    text: str
    source: str
    company: str | None = None
    ticker: str | None = None
    year: int | None = None
    filing_type: str | None = None
    sector: str | None = None
    geography: str | None = None
    risk_category: str | None = None
    upload_user: str = "system"
    ingested_at: datetime
    sha256: str


class DocumentChunk(BaseModel):
    id: str
    document_id: str
    text: str
    source: str
    metadata: dict[str, Any]
    sha256: str


class Citation(BaseModel):
    chunk_id: str
    source: str
    text: str = Field(max_length=900)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ForecastAssumption(BaseModel):
    metric: str
    year: int
    value: float
    unit: str = "%"
    notes: str | None = None


class RiskFinding(BaseModel):
    assumption: str
    severity: Severity
    finding: str
    evidence: list[Citation]
    analyst_action: str


class RagMetrics(BaseModel):
    recall_at_k: float
    precision_at_k: float
    faithfulness_proxy: float
    answer_relevance_proxy: float
    citation_accuracy: float
    hallucination_rate_proxy: float


class AuditResponse(BaseModel):
    question: str
    rewritten_query: str
    company: str | None = None
    ticker: str | None = None
    overall_severity: Severity
    executive_summary: str
    findings: list[RiskFinding]
    assumptions_needing_review: list[str]
    citations: list[Citation]
    rag_metrics: RagMetrics
    llm_provider: str
