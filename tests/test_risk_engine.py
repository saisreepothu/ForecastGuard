from app.core.models import Citation, ForecastAssumption
from app.core.risk_engine import assess_risks, evaluate_rag


def test_aggressive_revenue_growth_is_flagged() -> None:
    assumptions = [
        ForecastAssumption(metric="Revenue growth", year=2026, value=28),
        ForecastAssumption(metric="Revenue growth", year=2027, value=26),
    ]
    citations = [
        Citation(
            chunk_id="c1",
            source="10-K",
            text="Revenue growth slowed and risk factors include competition, inflation, interest rates, and margin pressure.",
            metadata={"year": 2025},
        )
    ]

    findings, review, severity = assess_risks(assumptions, citations)

    assert severity == "high"
    assert "Revenue growth assumption" in review
    assert any(f.assumption == "Revenue growth" for f in findings)


def test_rag_metrics_are_bounded() -> None:
    citations = [Citation(chunk_id="c1", source="FRED", text="GDP inflation interest rates unemployment", metadata={})]
    metrics = evaluate_rag(citations, "GDP inflation revenue", "GDP inflation evidence")

    assert 0 <= metrics.recall_at_k <= 1
    assert 0 <= metrics.precision_at_k <= 1
    assert 0 <= metrics.hallucination_rate_proxy <= 1
