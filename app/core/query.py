QUERY_EXPANSIONS = {
    "realistic": "historical revenue growth, GDP growth, CPI inflation, interest rates, unemployment, company risk factors, revenue guidance",
    "macro": "GDP growth, inflation, interest rates, unemployment, consumer demand, credit conditions",
    "risk": "SEC risk factors, operational risks, margin pressure, supply chain, competition, demand volatility",
    "revenue": "historical revenue growth, revenue guidance, bookings, churn, pricing, market demand",
}


def rewrite_query(question: str, company: str | None = None, ticker: str | None = None) -> str:
    lower = question.lower()
    expansions: list[str] = []
    for key, value in QUERY_EXPANSIONS.items():
        if key in lower:
            expansions.append(value)
    if not expansions:
        expansions.append(QUERY_EXPANSIONS["realistic"])
        expansions.append(QUERY_EXPANSIONS["risk"])

    company_terms = ", ".join(term for term in [company, ticker] if term)
    prefix = f"{company_terms}: " if company_terms else ""
    return f"{prefix}{question}. Retrieval focus: {'; '.join(dict.fromkeys(expansions))}."
