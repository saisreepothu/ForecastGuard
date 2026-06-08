from fastapi import FastAPI, File, Form, Header, UploadFile

from app.core.config import settings
from app.core.logging import audit_log
from app.core.pipeline import audit_forecast
from app.core.security import require_bearer_token, validate_question, validate_upload
from app.data.seed import seed_sample_data


app = FastAPI(title=settings.app_name, version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.post("/ingest/sample")
def ingest_sample(authorization: str | None = Header(default=None)) -> dict[str, int | str]:
    require_bearer_token(authorization)
    count = seed_sample_data()
    audit_log("sample_ingest", {"documents": count})
    return {"status": "seeded", "documents": count}


@app.post("/forecast/audit")
async def forecast_audit(
    authorization: str | None = Header(default=None),
    file: UploadFile = File(...),
    question: str = Form("Is this forecast realistic?"),
    company: str | None = Form(None),
    ticker: str | None = Form(None),
    year: int | None = Form(None),
    filing_type: str | None = Form(None),
    sector: str | None = Form(None),
    geography: str | None = Form(None),
    risk_category: str | None = Form(None),
):
    require_bearer_token(authorization)
    content = await validate_upload(file)
    clean_question = validate_question(question)
    return audit_forecast(
        filename=file.filename or "forecast.csv",
        content=content,
        question=clean_question,
        company=company,
        ticker=ticker,
        year=year,
        filing_type=filing_type,
        sector=sector,
        geography=geography,
        risk_category=risk_category,
    )
