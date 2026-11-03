import json
from pathlib import Path
from app.models import AIInvestigation


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_DIR / "reports"


def save_ai_report(
    incident_id: str,
    ai_report: AIInvestigation
) -> Path:

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / f"{incident_id}.json"

    report_data = {
        "incident_id": incident_id,
        "ai_investigation": ai_report.model_dump()
    }

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report_data, file, indent=4)

    return report_path