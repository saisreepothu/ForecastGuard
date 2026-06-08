from pathlib import Path
import os


class Settings:
    app_name = "Forecast Risk Auditor"
    api_token = os.getenv("FORECAST_GUARD_API_TOKEN", "dev-token")
    max_upload_bytes = int(os.getenv("FORECAST_GUARD_MAX_UPLOAD_BYTES", "2000000"))
    max_query_chars = int(os.getenv("FORECAST_GUARD_MAX_QUERY_CHARS", "800"))
    max_generation_chars = int(os.getenv("FORECAST_GUARD_MAX_GENERATION_CHARS", "12000"))
    data_dir = Path(os.getenv("FORECAST_GUARD_DATA_DIR", "app/data/store"))
    audit_log_path = Path(os.getenv("FORECAST_GUARD_AUDIT_LOG_PATH", "app/data/audit_logs.jsonl"))
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    use_ollama = os.getenv("FORECAST_GUARD_USE_OLLAMA", "true").lower() == "true"


settings = Settings()
