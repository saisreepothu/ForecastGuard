from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import requests
import streamlit as st

from app.core.pipeline import audit_forecast
from app.data.seed import seed_sample_data


st.set_page_config(page_title="Forecast Risk Auditor", layout="wide")
st.title("Forecast Risk Auditor")

with st.sidebar:
    mode = st.radio("Run mode", ["Local Streamlit", "FastAPI"])
    api_url = st.text_input("API URL", "http://localhost:8000")
    token = st.text_input("API token", "dev-token", type="password")
    if st.button("Seed sample evidence"):
        if mode == "Local Streamlit":
            count = seed_sample_data()
            st.success(f"Seeded {count} sample documents")
        else:
            response = requests.post(
                f"{api_url}/ingest/sample",
                headers={"Authorization": f"Bearer {token}"},
                timeout=20,
            )
            st.write(response.json())

uploaded = st.file_uploader("Upload forecast assumptions", type=["csv", "xlsx"])

col1, col2, col3 = st.columns(3)
with col1:
    company = st.text_input("Company", "Acme Cloud")
    ticker = st.text_input("Ticker", "ACME")
with col2:
    year = st.text_input("Year filter", "")
    filing_type = st.selectbox("Filing type", ["", "10-K", "10-Q", "earnings_call", "macro"])
with col3:
    sector = st.text_input("Sector", "")
    geography = st.text_input("Geography", "US")

question = st.text_area("Audit question", "Is this forecast realistic?")

if st.button("Run audit", type="primary", disabled=uploaded is None):
    with st.spinner("Auditing forecast against retrieved evidence..."):
        if mode == "Local Streamlit":
            try:
                response_error = None
                result = audit_forecast(
                    filename=uploaded.name,
                    content=uploaded.getvalue(),
                    question=question,
                    company=company or None,
                    ticker=ticker or None,
                    year=int(year) if year else None,
                    filing_type=filing_type or None,
                    sector=sector or None,
                    geography=geography or None,
                ).model_dump(mode="json")
            except Exception as exc:
                result = None
                response_error = getattr(exc, "detail", str(exc))
        else:
            files = {"file": (uploaded.name, uploaded.getvalue())}
            data = {
                "question": question,
                "company": company,
                "ticker": ticker,
            }
            if year:
                data["year"] = year
            if filing_type:
                data["filing_type"] = filing_type
            if sector:
                data["sector"] = sector
            if geography:
                data["geography"] = geography
            response = requests.post(
                f"{api_url}/forecast/audit",
                headers={"Authorization": f"Bearer {token}"},
                files=files,
                data=data,
                timeout=60,
            )
            result = response.json() if response.ok else None
            response_error = None if response.ok else response.text

    if result:
        st.subheader("Executive summary")
        st.write(result["executive_summary"])
        st.metric("Overall severity", result["overall_severity"].upper())
        st.caption(f"LLM provider: {result['llm_provider']}")

        st.subheader("Findings")
        for finding in result["findings"]:
            with st.expander(f"{finding['severity'].upper()} · {finding['assumption']}", expanded=True):
                st.write(finding["finding"])
                st.write(f"Analyst action: {finding['analyst_action']}")

        st.subheader("Assumptions needing review")
        st.write(result["assumptions_needing_review"] or "None")

        st.subheader("Citations")
        for citation in result["citations"]:
            with st.expander(citation["source"]):
                st.write(citation["text"])
                st.json(citation["metadata"])

        st.subheader("RAG evaluation")
        st.json(result["rag_metrics"])
    else:
        st.error(response_error)
