from app.core.document_store import JsonDocumentStore
from app.core.forecast import parse_forecast_upload
from app.core.llm import generate_summary, validate_response_schema
from app.core.logging import audit_log
from app.core.models import AuditResponse, Citation
from app.core.query import rewrite_query
from app.core.retrieval import HybridRetriever, rerank
from app.core.risk_engine import assess_risks, evaluate_rag


def audit_forecast(
    *,
    filename: str,
    content: bytes,
    question: str,
    company: str | None,
    ticker: str | None,
    year: int | None = None,
    filing_type: str | None = None,
    sector: str | None = None,
    geography: str | None = None,
    risk_category: str | None = None,
) -> AuditResponse:
    assumptions = parse_forecast_upload(filename, content)
    rewritten = rewrite_query(question, company=company, ticker=ticker)

    store = JsonDocumentStore()
    chunks = store.load_chunks()
    retriever = HybridRetriever(chunks)
    filters = {
        "company": company,
        "ticker": ticker,
        "year": year,
        "filing_type": filing_type,
        "sector": sector,
        "geography": geography,
        "risk_category": risk_category,
    }
    initial = retriever.search(rewritten, filters=filters, top_k=16)
    if not initial and (company or ticker):
        relaxed = {k: v for k, v in filters.items() if k not in {"company", "ticker"}}
        initial = retriever.search(rewritten, filters=relaxed, top_k=16)
    ranked = rerank(rewritten, initial, top_k=7)

    citations = [
        Citation(chunk_id=chunk.id, source=chunk.source, text=chunk.text, metadata=chunk.metadata)
        for chunk, _score in ranked
    ]
    findings, review, severity = assess_risks(assumptions, citations)
    summary, provider = generate_summary(
        question=question,
        rewritten_query=rewritten,
        findings=findings,
        citations=citations,
    )
    metrics = evaluate_rag(citations, rewritten, summary)
    response = AuditResponse(
        question=question,
        rewritten_query=rewritten,
        company=company,
        ticker=ticker,
        overall_severity=severity,
        executive_summary=summary,
        findings=findings,
        assumptions_needing_review=review,
        citations=citations,
        rag_metrics=metrics,
        llm_provider=provider,
    )
    validated = validate_response_schema(response)
    audit_log(
        "forecast_audit",
        {
            "company": company,
            "ticker": ticker,
            "question": question,
            "rewritten_query": rewritten,
            "assumption_count": len(assumptions),
            "citation_count": len(citations),
            "overall_severity": severity,
            "llm_provider": provider,
        },
    )
    return validated
