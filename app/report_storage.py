from app.runtime_security import secure_directory, open_private_file

import json
import re
from pathlib import Path
from datetime import datetime, timezone

from app.models import AIInvestigation


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_DIR / "reports"




MAX_REPORT_ID_CHARS = 128


def validate_report_id(incident_id: str) -> str:
    """Validate an incident ID before using it as a filename."""

    if not isinstance(incident_id, str):
        raise ValueError("Report incident ID must be a string.")

    if not 1 <= len(incident_id) <= MAX_REPORT_ID_CHARS:
        raise ValueError("Invalid report incident ID length.")

    if re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]*",
        incident_id
    ) is None:
        raise ValueError("Report incident ID contains unsafe characters.")

    return incident_id


def save_ai_report(
    incident_id: str,
    ai_report: AIInvestigation
) -> Path:

    incident_id = validate_report_id(incident_id)

    secure_directory(REPORT_DIR)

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
        with open_private_file(report_path, "x", encoding="utf-8") as file:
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

    incident_id = validate_report_id(incident_id)

    report_path = REPORT_DIR / f"{incident_id}.json"

    if not report_path.exists():
        raise FileNotFoundError(
            f"Report not found for incident: {incident_id}"
        )

    try:
        report_data = read_bounded_report(report_path)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Report contains invalid JSON: {incident_id}"
        ) from error

    return report_data


def list_ai_reports() -> list[dict]:

    if REPORT_DIR.is_symlink():
        raise ValueError("Unsafe report directory.")

    if not REPORT_DIR.exists():
        return []

    reports = []

    for report_path in sorted(REPORT_DIR.glob("*.json")):

        try:
            report_data = read_bounded_report(report_path)

        except (ValueError, OSError, RecursionError):
            continue

        reports.append({
            "incident_id": report_data.get("incident_id"),
            "created_at": report_data.get("created_at"),
            "status": report_data.get("status"),
            "filename": report_path.name
        })

    return reports


def build_configured_report(result: dict) -> dict:
    """Build a validated configured investigation report."""

    if not isinstance(result, dict):
        raise ValueError("Invalid investigation result.")

    required_fields = {
        "incident_id",
        "service",
        "severity",
        "mode",
        "source",
        "collection_status",
        "collection_complete",
        "evidence_count",
        "status",
        "ai_investigation",
        "error"
    }

    if set(result) != required_fields:
        raise ValueError("Invalid investigation result fields.")

    incident_id = validate_report_id(
        result["incident_id"]
    )

    service = result["service"]
    severity = result["severity"]
    mode = result["mode"]
    source = result["source"]
    collection_status = result["collection_status"]
    complete = result["collection_complete"]
    count = result["evidence_count"]
    status = result["status"]

    if (
        not isinstance(service, str)
        or not service.strip()
        or len(service) > 256
    ):
        raise ValueError("Invalid report service.")

    if severity not in (
        "low", "medium", "high", "critical"
    ):
        raise ValueError("Invalid report severity.")

    if not isinstance(mode, str):
        raise ValueError("Invalid report mode.")

    expected_source = {
        "local": "local_logs",
        "hybrid": "cloudwatch"
    }.get(mode)

    if (
        expected_source is None
        or source != expected_source
    ):
        raise ValueError("Invalid report evidence source.")

    if (
        type(complete) is not bool
        or type(count) is not int
        or not 0 <= count <= 100
    ):
        raise ValueError("Invalid collection metadata.")

    if result["error"] is not None:
        raise ValueError("Failed investigations cannot be saved.")

    if status not in (
        "completed",
        "insufficient_evidence",
        "incomplete"
    ):
        raise ValueError("Invalid report status.")

    if not isinstance(result["ai_investigation"], dict):
        raise ValueError("Invalid investigation analysis.")

    try:
        analysis = AIInvestigation.model_validate(
            result["ai_investigation"]
        )
    except ValueError:
        raise ValueError(
            "Invalid investigation analysis."
        ) from None

    has_support = bool(analysis.supporting_evidence)

    if count == 0 and has_support:
        raise ValueError("Inconsistent supporting evidence.")

    if len(set(analysis.supporting_evidence)) > count:
        raise ValueError("Supporting evidence count is invalid.")

    if not has_support and analysis.confidence != "low":
        raise ValueError("Invalid unsupported confidence.")

    if status == "completed":

        valid_status = (
            collection_status == "completed"
            and complete
            and count > 0
            and has_support
        )

    elif status == "insufficient_evidence":

        valid_status = (
            complete
            and not has_support
            and (
                (
                    collection_status == "empty"
                    and count == 0
                )
                or (
                    collection_status == "completed"
                    and count > 0
                )
            )
        )

    else:

        valid_status = (
            collection_status == "incomplete"
            and not complete
            and analysis.confidence == "low"
            and analysis.uncertainty.startswith(
                "Evidence collection was incomplete."
            )
        )

    if not valid_status:
        raise ValueError("Inconsistent investigation status.")

    from app.evidence_security import redact_sensitive_text

    report_data = {
        "incident_id": incident_id,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "service": redact_sensitive_text(service),
        "severity": severity,
        "mode": mode,
        "source": source,
        "collection_status": collection_status,
        "collection_complete": complete,
        "evidence_count": count,
        "status": status,
        "ai_investigation": {
            "root_cause_hypothesis": redact_sensitive_text(
                analysis.root_cause_hypothesis
            ),
            "supporting_evidence": [
                redact_sensitive_text(item)
                for item in analysis.supporting_evidence
            ],
            "recommendations": [
                redact_sensitive_text(item)
                for item in analysis.recommendations
            ],
            "confidence": analysis.confidence,
            "uncertainty": redact_sensitive_text(
                analysis.uncertainty
            )
        }
    }

    return report_data


def save_configured_report(result: dict) -> Path:
    """Persist a validated configured investigation result."""

    report_data = build_configured_report(result)
    incident_id = report_data["incident_id"]

    secure_directory(REPORT_DIR)

    report_path = REPORT_DIR / f"{incident_id}.json"

    created = False

    try:
        with open_private_file(report_path, "x", encoding="utf-8") as file:

            created = True

            json.dump(
                report_data,
                file,
                indent=4
            )

    except FileExistsError:
        raise FileExistsError(
            "A report already exists for this incident."
        ) from None

    except OSError:

        if created:
            report_path.unlink(missing_ok=True)

        raise

    return report_path



MAX_LOCAL_REPORT_BYTES = 256 * 1024


def read_bounded_report(path):
    """Read a bounded JSON object from a private file."""

    with open_private_file(path, "rb") as file:
        content = file.read(MAX_LOCAL_REPORT_BYTES + 1)

    if len(content) > MAX_LOCAL_REPORT_BYTES:
        raise ValueError("Report exceeds size limit.")

    try:
        report = json.loads(content.decode("utf-8"))
    except (UnicodeError, RecursionError):
        raise ValueError("Invalid report content.") from None

    if not isinstance(report, dict):
        raise ValueError("Invalid report structure.")

    return report
