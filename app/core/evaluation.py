from app.core.models import Citation, RagMetrics
from app.core.risk_engine import evaluate_rag


def evaluate_sample_retrieval(citations: list[Citation], query: str, answer: str) -> RagMetrics:
    return evaluate_rag(citations, query, answer)
