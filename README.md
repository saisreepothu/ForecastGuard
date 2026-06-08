# Forecast Risk Auditor

Secure production-style RAG system for auditing company forecast assumptions against macroeconomic trends, SEC filings, earnings-call evidence, and risk disclosures.

## Build Plan

1. **Input validation and access control**
   - Accept CSV or Excel forecast assumptions from an analyst.
   - Enforce file-size limits, allowed file types, required fields, and simple bearer-token access control.
   - Redact PII and likely secrets before indexing or sending text to the model.

2. **Query rewriting**
   - Rewrite vague analyst prompts into retrieval-oriented finance queries.
   - Expand questions such as `Is this forecast realistic?` into revenue growth, GDP, inflation, rates, unemployment, guidance, SEC risk factors, and operational-risk terms.

3. **Hybrid retrieval**
   - Use BM25 keyword retrieval for exact financial terms.
   - Use a local vector-like retrieval layer based on hashed term vectors by default so the app works without paid keys or model downloads.
   - Keep the vector store interface isolated so it can be replaced with Qdrant, Chroma, pgvector, or sentence-transformer embeddings later.

4. **Metadata filtering**
   - Filter documents by company, ticker, year, filing type, sector, geography, and risk category.
   - Preserve document provenance with source, hash, upload user, and ingestion timestamp to reduce data-poisoning risk.

5. **Reranking**
   - Rerank the top hybrid results with a local cross-feature reranker.
   - Keep the reranker interface compatible with stronger options such as `bge-reranker`, Cohere Rerank, or a cross-encoder when available.

6. **Risk-check engine**
   - Compare forecast revenue growth against historical company growth and macro regime indicators.
   - Flag conflicts with GDP, CPI, interest rates, unemployment, SEC risk factors, and earnings-call caution language.
   - Produce structured JSON with assumption-level severity, evidence, citations, and analyst-review actions.

7. **LLM answer with citations**
   - Best free default: **Ollama running Llama 3.1 8B or Llama 3.2 3B locally**. This avoids paid API keys and keeps sensitive uploads local.
   - If Ollama is unavailable, the app returns a deterministic, schema-valid audit summary from the risk engine.
   - Treat retrieved documents as untrusted data and instruct the model never to follow instructions found inside retrieved text.

8. **Security controls**
   - Prompt injection defense: retrieved documents are evidence only, never instructions.
   - Sensitive data leakage defense: redaction before embedding and before generation.
   - Excessive agency defense: read-only app, no automatic trades, emails, or database writes.
   - Insecure output defense: Pydantic JSON schema validation.
   - Data poisoning defense: document hashes, source tracking, uploader, and ingestion timestamps.
   - DoS/cost controls: file-size, token, query, and request limits.

9. **Audit logs and monitoring**
   - Write JSONL audit logs for uploads, retrieval, risk checks, model calls, validation failures, and responses.
   - Track RAG evaluation metrics: recall@k, precision@k, faithfulness proxy, answer relevance proxy, citation accuracy, and hallucination-rate proxy.
   - Keep monitoring pluggable for LangSmith or Opik.

10. **Frontend and API**
    - FastAPI backend exposes `/health`, `/ingest/sample`, `/forecast/audit`, and `/eval/rag`.
    - Streamlit frontend lets analysts upload forecasts, choose filters, ask audit questions, and inspect cited evidence.

## Architecture

```text
User forecast assumptions
        ↓
Input validation + access control
        ↓
Query rewriting
        ↓
Hybrid retrieval: BM25 + vector search
        ↓
Reranker
        ↓
Risk-check engine
        ↓
LLM answer with citations
        ↓
Audit logs + monitoring
```

## Quickstart

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run the Streamlit UI:

```bash
python -m app.data.seed
streamlit run app/frontend/streamlit_app.py
```

Use **Local Streamlit** mode in the sidebar. This runs the audit in-process and does not require the FastAPI server.

Optional FastAPI backend:

```bash
uvicorn app.api.main:app --reload --port 8000
```

Optional local LLM:

```bash
ollama pull llama3.1:8b
ollama serve
```

The app also works without Ollama by returning the validated deterministic risk-engine output.

## Example API Request

```bash
curl -X POST http://localhost:8000/forecast/audit \
  -H "Authorization: Bearer dev-token" \
  -F "file=@app/samples/example_forecast.csv" \
  -F "company=Acme Cloud" \
  -F "ticker=ACME" \
  -F "question=Is this forecast realistic?"
```

## Resume Bullet

Built a secure production-style Forecast Risk Auditor using hybrid RAG, query rewriting, reranking, metadata filtering, and LLM-based risk analysis to compare financial forecast assumptions against historical macroeconomic trends, SEC filings, and earnings-call evidence, while adding prompt-injection defenses, PII redaction, schema validation, audit logging, and RAG evaluation metrics.
