from io import BytesIO
import csv

try:
    import pandas as pd
except ModuleNotFoundError:
    pd = None

try:
    from fastapi import HTTPException
except ModuleNotFoundError:
    class HTTPException(Exception):
        def __init__(self, status_code: int, detail: str) -> None:
            super().__init__(detail)
            self.status_code = status_code
            self.detail = detail

from app.core.models import ForecastAssumption
from app.core.security import redact_sensitive_text


REQUIRED_COLUMNS = {"metric", "year", "value"}


def parse_forecast_upload(filename: str, content: bytes) -> list[ForecastAssumption]:
    rows = _load_rows(filename, content)
    columns = set(rows[0].keys()) if rows else set()
    missing = REQUIRED_COLUMNS - columns
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")

    assumptions: list[ForecastAssumption] = []
    for row in rows:
        notes = row.get("notes")
        if notes in ("", None):
            notes = None
        elif notes is not None:
            notes = redact_sensitive_text(str(notes))

        assumptions.append(
            ForecastAssumption(
                metric=redact_sensitive_text(str(row["metric"]).strip()),
                year=int(row["year"]),
                value=float(row["value"]),
                unit=str(row.get("unit", "%") or "%"),
                notes=notes,
            )
        )

    if not assumptions:
        raise HTTPException(status_code=400, detail="Forecast file contains no assumptions.")
    return assumptions


def _load_rows(filename: str, content: bytes) -> list[dict[str, object]]:
    try:
        if filename.lower().endswith(".csv"):
            text = content.decode("utf-8-sig")
            reader = csv.DictReader(text.splitlines())
            return [{str(k).strip().lower(): v for k, v in row.items()} for row in reader]
        if pd is None:
            raise HTTPException(status_code=400, detail="XLSX parsing requires pandas and openpyxl.")
        df = pd.read_excel(BytesIO(content))
        df.columns = [str(col).strip().lower() for col in df.columns]
        return df.where(df.notna(), None).to_dict(orient="records")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse forecast file: {exc}") from exc
