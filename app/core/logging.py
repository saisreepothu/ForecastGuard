import json
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings


def audit_log(event_type: str, payload: dict[str, Any]) -> None:
    settings.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "payload": payload,
    }
    with settings.audit_log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, default=str) + "\n")
