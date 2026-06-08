from app.core.document_store import JsonDocumentStore


SAMPLE_DOCS = [
    {
        "source": "ACME FY2025 Form 10-K Risk Factors",
        "company": "Acme Cloud",
        "ticker": "ACME",
        "year": 2025,
        "filing_type": "10-K",
        "sector": "Software",
        "geography": "US",
        "risk_category": "operational",
        "text": """
        Revenue growth slowed from 22% in fiscal 2023 to 11% in fiscal 2025 as enterprise customers
        lengthened sales cycles. Risk factors include intense competition, pricing pressure, customer
        concentration, data-security obligations, and dependence on third-party cloud infrastructure.
        Management cautions that macroeconomic uncertainty, elevated interest rates, and customer cost
        optimization may reduce expansion activity and pressure gross margin.
        """,
    },
    {
        "source": "ACME Q4 2025 Earnings Call",
        "company": "Acme Cloud",
        "ticker": "ACME",
        "year": 2025,
        "filing_type": "earnings_call",
        "sector": "Software",
        "geography": "US",
        "risk_category": "guidance",
        "text": """
        The company guided to 9% to 12% revenue growth next year. The CFO said demand remains healthy
        but customers are scrutinizing large renewals and requesting phased deployments. Management
        expects modest operating leverage but warned that sales capacity additions and infrastructure
        costs could limit margin expansion.
        """,
    },
    {
        "source": "FRED Macro Snapshot 2025",
        "company": None,
        "ticker": None,
        "year": 2025,
        "filing_type": "macro",
        "sector": "All",
        "geography": "US",
        "risk_category": "macro",
        "text": """
        Real GDP growth was moderate, CPI inflation remained above the Federal Reserve target for part
        of the year, interest rates stayed elevated relative to the prior decade, and unemployment
        moved gradually higher. These conditions can weigh on discretionary enterprise spending and
        lengthen purchasing cycles.
        """,
    },
    {
        "source": "RetailCo FY2025 Form 10-K Risk Factors",
        "company": "RetailCo",
        "ticker": "RTL",
        "year": 2025,
        "filing_type": "10-K",
        "sector": "Retail",
        "geography": "US",
        "risk_category": "operational",
        "text": """
        RetailCo faces risks from consumer demand volatility, wage inflation, freight costs, inventory
        shrink, and supplier concentration. Same-store sales growth has tracked disposable income and
        unemployment trends. Margin pressure may intensify if promotional activity increases.
        """,
    },
]


def seed_sample_data() -> int:
    store = JsonDocumentStore()
    store.reset()
    for doc in SAMPLE_DOCS:
        payload = doc.copy()
        text = payload.pop("text")
        store.add_document(text=text, upload_user="system", **payload)
    return len(SAMPLE_DOCS)


if __name__ == "__main__":
    print(f"Seeded {seed_sample_data()} documents")
