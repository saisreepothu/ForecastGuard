from statistics import mean

from app.core.models import Citation, ForecastAssumption, RagMetrics, RiskFinding


MACRO_TERMS = ("gdp", "inflation", "cpi", "interest", "unemployment", "recession", "demand")
RISK_TERMS = ("risk", "competition", "supply chain", "margin", "liquidity", "customer concentration", "regulatory")


def assess_risks(
    assumptions: list[ForecastAssumption],
    citations: list[Citation],
) -> tuple[list[RiskFinding], list[str], str]:
    findings: list[RiskFinding] = []
    review: list[str] = []
    all_text = " ".join(c.text.lower() for c in citations)

    revenue_values = [
        a.value
        for a in assumptions
        if "revenue" in a.metric.lower() and a.unit.strip() in {"%", "percent", "percentage"}
    ]
    avg_revenue_growth = mean(revenue_values) if revenue_values else None
    evidence = citations[:3]

    if avg_revenue_growth is not None:
        if avg_revenue_growth >= 25:
            findings.append(
                RiskFinding(
                    assumption="Revenue growth",
                    severity="high",
                    finding=(
                        f"Average forecast revenue growth is {avg_revenue_growth:.1f}%, which is aggressive "
                        "unless company guidance and macro conditions support a step-change in demand."
                    ),
                    evidence=evidence,
                    analyst_action="Reconcile the forecast with historical growth, bookings, pricing, churn, and market-size evidence.",
                )
            )
            review.append("Revenue growth assumption")
        elif avg_revenue_growth >= 15:
            findings.append(
                RiskFinding(
                    assumption="Revenue growth",
                    severity="medium",
                    finding=f"Average forecast revenue growth is {avg_revenue_growth:.1f}%, above a normal mature-company baseline.",
                    evidence=evidence,
                    analyst_action="Add sensitivity cases and cite company-specific demand drivers.",
                )
            )
            review.append("Revenue growth assumption")

    if any(term in all_text for term in MACRO_TERMS):
        macro_pressure = any(term in all_text for term in ("inflation", "interest", "unemployment", "recession"))
        if macro_pressure:
            findings.append(
                RiskFinding(
                    assumption="Macroeconomic consistency",
                    severity="medium",
                    finding="Retrieved macro evidence includes inflation, rates, unemployment, or demand-pressure language that may conflict with optimistic growth assumptions.",
                    evidence=[c for c in citations if any(term in c.text.lower() for term in MACRO_TERMS)][:3] or evidence,
                    analyst_action="Tie revenue, margin, and demand assumptions to explicit GDP, CPI, rate, and unemployment scenarios.",
                )
            )
            review.append("Macro scenario assumptions")

    if any(term in all_text for term in RISK_TERMS):
        findings.append(
            RiskFinding(
                assumption="Ignored operating risks",
                severity="medium",
                finding="SEC and earnings-call evidence contains operating-risk language that should be reflected in the forecast case or sensitivity cases.",
                evidence=[c for c in citations if any(term in c.text.lower() for term in RISK_TERMS)][:3] or evidence,
                analyst_action="Map each cited risk factor to forecast drivers such as revenue, gross margin, opex, capex, and working capital.",
            )
        )
        review.append("Risk-factor coverage")

    if not findings:
        findings.append(
            RiskFinding(
                assumption="Forecast reasonableness",
                severity="low",
                finding="No high-risk inconsistency was detected from the available sample evidence, but coverage is limited by the indexed corpus.",
                evidence=evidence,
                analyst_action="Add more company filings, transcripts, and macro series before relying on this result.",
            )
        )

    severity = _overall_severity(findings)
    return findings, sorted(set(review)), severity


def evaluate_rag(citations: list[Citation], rewritten_query: str, answer_text: str) -> RagMetrics:
    query_terms = set(rewritten_query.lower().replace(",", " ").split())
    citation_terms = set(" ".join(c.text.lower() for c in citations).split())
    answer_terms = set(answer_text.lower().split())

    overlap = len(query_terms & citation_terms) / max(len(query_terms), 1)
    answer_overlap = len(answer_terms & citation_terms) / max(len(answer_terms), 1)
    citation_accuracy = 1.0 if citations and all(c.source for c in citations) else 0.0
    hallucination_proxy = max(0.0, 1.0 - answer_overlap)

    return RagMetrics(
        recall_at_k=round(min(1.0, overlap * 1.6), 3),
        precision_at_k=round(min(1.0, overlap), 3),
        faithfulness_proxy=round(min(1.0, answer_overlap * 1.4), 3),
        answer_relevance_proxy=round(min(1.0, len(query_terms & answer_terms) / max(len(query_terms), 1) * 1.8), 3),
        citation_accuracy=citation_accuracy,
        hallucination_rate_proxy=round(hallucination_proxy, 3),
    )


def _overall_severity(findings: list[RiskFinding]) -> str:
    order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    return max((finding.severity for finding in findings), key=lambda sev: order[sev])
