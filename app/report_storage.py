
import json
from pathlib import Path
from datetime import datetime, timezone

from app.models import AIInvestigation


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_DIR / "reports"


def save_ai_report(
    incident_id: str,
    ai_report: AIInvestigation
) -> Path:

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / f"{incident_id}.json"

    created_at = datetime.now(timezone.utc).isoformat()

    status = (
        "completed"
        if ai_report.supporting_evidence
        else "insufficient_evidence"
    )

    report_data = {
        "incident_id": incident_id,
        "created_at": created_at,
        "status": status,
        "ai_investigation": ai_report.model_dump()
    }

    file_created = False

    try:
        with report_path.open("x", encoding="utf-8") as file:
            file_created = True
            json.dump(report_data, file, indent=4)

    except FileExistsError:
        raise FileExistsError(
            f"Report already exists for incident: {incident_id}"
        )

    except OSError:
        # Remove an incomplete report after a writing failure
        if file_created:
            try:
                report_path.unlink(missing_ok=True)
            except OSError:
                pass

        raise

    return report_path


def read_ai_report(incident_id: str) -> dict:

    report_path = REPORT_DIR / f"{incident_id}.json"

    if not report_path.exists():
        raise FileNotFoundError(
            f"Report not found for incident: {incident_id}"
        )

    try:
        with report_path.open("r", encoding="utf-8") as file:
            report_data = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Report contains invalid JSON: {incident_id}"
        ) from error

    return report_data


def list_ai_reports() -> list[dict]:

    if not REPORT_DIR.exists():
        return []

    reports = []

    for report_path in sorted(REPORT_DIR.glob("*.json")):

        try:
            with report_path.open("r", encoding="utf-8") as file:
                report_data = json.load(file)

        except json.JSONDecodeError:
            continue

        reports.append({
            "incident_id": report_data.get("incident_id"),
            "created_at": report_data.get("created_at"),
            "status": report_data.get("status"),
            "filename": report_path.name
        })

    return reports
