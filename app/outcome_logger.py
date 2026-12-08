"""CSV persistence for supervisor approval and rejection outcomes."""

import csv
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import LOGS_DIR

CSV_HEADERS = [
    "timestamp",
    "ticket_id",
    "customer_email",
    "subject",
    "label",
    "decision",
    "reason",
    "conflict_flag",
    "citations",
    "changes_made",
    "final_reply",
]

_CSV_LOCK = threading.Lock()


def get_outcomes_csv_path() -> Path:
    """Return path to logs/ticket_outcomes.csv and ensure parent folder exists."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return LOGS_DIR / "ticket_outcomes.csv"


def _flatten_list_field(value: list[str] | str) -> str:
    if isinstance(value, list):
        return " | ".join(str(item) for item in value)
    return str(value)


def append_outcome(record: dict[str, Any]) -> dict[str, str]:
    """Append a supervisor approval/rejection outcome row safely to CSV."""
    csv_path = get_outcomes_csv_path()
    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ticket_id": str(record.get("ticket_id", "UNKNOWN")),
        "customer_email": str(record.get("customer_email", "")),
        "subject": str(record.get("subject", "")),
        "label": str(record.get("label", "unknown")),
        "decision": str(record.get("decision", "")),
        "reason": str(record.get("reason", "")),
        "conflict_flag": str(bool(record.get("conflict_flag", False))),
        "citations": _flatten_list_field(record.get("citations", [])),
        "changes_made": _flatten_list_field(record.get("changes_made", [])),
        "final_reply": str(record.get("final_reply", "")),
    }

    with _CSV_LOCK:
        file_exists = csv_path.exists() and csv_path.stat().st_size > 0
        with csv_path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_HEADERS)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)

    print(
        f"[OUTCOME LOGGER] Recorded {row['decision']} for ticket={row['ticket_id']} "
        f"to {csv_path}"
    )
    return row


def read_outcomes(limit: int = 50) -> list[dict[str, str]]:
    """Read recent logged supervisor outcomes from ticket_outcomes.csv."""
    csv_path = get_outcomes_csv_path()
    if not csv_path.exists():
        return []
    with _CSV_LOCK:
        with csv_path.open("r", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    return rows[-limit:][::-1]
