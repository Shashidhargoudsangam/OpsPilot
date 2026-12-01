
from app.models import Incident
from app.investigator import collect_log_evidence
from app.ai_investigator import (
    prepare_ai_input,
    investigate_with_ai
)
from app.report_storage import save_ai_report


def process_incident(incident: Incident) -> dict:
    """
    Process an incident from evidence collection
    to AI investigation and report storage.
    """

    # Step 1: Collect evidence
    evidence_items = collect_log_evidence(incident.service)

    # Step 2: Prepare AI input
    ai_input = prepare_ai_input(incident, evidence_items)

    # Step 3: Investigate incident
    ai_analysis = investigate_with_ai(ai_input)

    # Step 4: Save investigation report
    saved_path = save_ai_report(
        incident.incident_id,
        ai_analysis
    )

    # Step 5: Determine report status
    status = (
        "completed"
        if ai_analysis.supporting_evidence
        else "insufficient_evidence"
    )

    # Step 6: Return processing result
    return {
        "incident_id": incident.incident_id,
        "service": incident.service,
        "severity": incident.severity,
        "evidence_count": len(evidence_items),
        "status": status,
        "root_cause_hypothesis": (
            ai_analysis.root_cause_hypothesis
        ),
        "confidence": ai_analysis.confidence,
        "report_path": str(saved_path)
    }


from app.config import AppConfig
from app.evidence_router import collect_incident_evidence
from app.ai_investigator import investigate_with_secure_ai
from app.evidence_security import sanitize_incident
from app.models import Evidence


def investigate_configured_incident(
    incident: Incident,
    config: AppConfig,
    *,
    cloudwatch_client=None
) -> dict:
    """Investigate an incident using configured evidence sources."""

    if not isinstance(config, AppConfig):
        raise ValueError("Invalid application configuration.")

    safe_incident = sanitize_incident(incident)

    result = {
        "incident_id": safe_incident.incident_id,
        "service": safe_incident.service,
        "severity": safe_incident.severity,
        "mode": config.mode,
        "source": None,
        "collection_status": None,
        "collection_complete": False,
        "evidence_count": 0,
        "status": "failed",
        "ai_investigation": None,
        "error": None
    }

    try:
        collection = collect_incident_evidence(
            incident,
            config,
            cloudwatch_client=cloudwatch_client
        )

    except Exception:

        result["source"] = {
            "local": "local_logs",
            "hybrid": "cloudwatch"
        }.get(config.mode)

        result["collection_status"] = "failed"

        result["error"] = {
            "code": "UnexpectedCollectionFailure",
            "message": (
                "Evidence collection could not be completed."
            )
        }

        return result

    if not isinstance(collection, dict):
        result["error"] = {
            "code": "InvalidCollectionResult",
            "message": "Evidence collection returned invalid data."
        }
        return result

    status = collection.get("status")
    complete = collection.get("complete")
    success = collection.get("success")
    evidence = collection.get("evidence")
    count = collection.get("evidence_count")

    expected_source = {
        "local": "local_logs",
        "hybrid": "cloudwatch"
    }.get(config.mode)

    valid_collection = (
        type(success) is bool
        and type(complete) is bool
        and type(count) is int
        and isinstance(evidence, list)
        and all(
            isinstance(item, Evidence)
            for item in evidence
        )
        and count == len(evidence)
        and collection.get("mode") == config.mode
        and expected_source is not None
        and collection.get("source") == expected_source
        and (
            (
                status == "completed"
                and success
                and complete
                and count > 0
            )
            or (
                status == "empty"
                and success
                and complete
                and count == 0
            )
            or (
                status == "incomplete"
                and success
                and not complete
            )
            or (
                status == "failed"
                and not success
                and not complete
                and count == 0
            )
        )
    )

    if not valid_collection:
        result["error"] = {
            "code": "InvalidCollectionResult",
            "message": "Evidence collection returned invalid data."
        }
        return result

    result.update({
        "source": expected_source,
        "collection_status": status,
        "collection_complete": complete,
        "evidence_count": count
    })

    if status == "failed":
        result["error"] = {
            "code": "EvidenceCollectionFailed",
            "message": "Evidence could not be collected."
        }
        return result

    try:
        analysis = investigate_with_secure_ai(
            incident,
            evidence,
            routing_mode=config.routing_mode
        )

    except ValueError:
        result["error"] = {
            "code": "InvestigationInputRejected",
            "message": "Investigation input failed validation."
        }
        return result

    except RuntimeError:
        result["error"] = {
            "code": "AIInvestigationFailed",
            "message": "AI investigation could not be completed."
        }
        return result

    if status == "incomplete":

        analysis = analysis.model_copy(
            update={
                "confidence": "low",
                "uncertainty": (
                    "Evidence collection was incomplete. "
                    + analysis.uncertainty
                )
            }
        )

        result["status"] = "incomplete"

    elif not analysis.supporting_evidence:

        result["status"] = "insufficient_evidence"

    else:

        result["status"] = "completed"

    result["ai_investigation"] = analysis.model_dump()

    return result


from app.report_storage import (
    validate_report_id,
    save_configured_report
)


def process_configured_incident(
    incident: Incident,
    config: AppConfig,
    *,
    cloudwatch_client=None
) -> dict:
    """Investigate an incident and persist its validated report."""

    safe_incident = sanitize_incident(incident)

    validate_report_id(safe_incident.incident_id)

    if safe_incident.incident_id != incident.incident_id:
        raise ValueError("Invalid incident identifier.")

    investigation = investigate_configured_incident(
        incident,
        config,
        cloudwatch_client=cloudwatch_client
    )

    result = {
        **investigation,
        "persistence_status": "skipped",
        "persistence_error": None,
        "report_path": None
    }

    if investigation["status"] == "failed":
        return result

    try:

        saved_path = save_configured_report(
            investigation
        )

    except FileExistsError:

        result["persistence_status"] = "duplicate"

        result["persistence_error"] = {
            "code": "DuplicateReport",
            "message": "A report already exists for this incident."
        }

    except ValueError:

        result["persistence_status"] = "rejected"

        result["persistence_error"] = {
            "code": "ReportValidationFailed",
            "message": "The investigation report failed validation."
        }

    except OSError:

        result["persistence_status"] = "failed"

        result["persistence_error"] = {
            "code": "ReportStorageFailed",
            "message": "The investigation report could not be saved."
        }

    else:

        result["persistence_status"] = "saved"

        result["report_path"] = str(saved_path)

    return result


from app.storage_router import persist_incident_report


def process_routed_incident(
    incident: Incident,
    config: AppConfig,
    *,
    cloudwatch_client=None,
    s3_client=None
) -> dict:
    """Investigate and safely persist using configured routing."""

    if not isinstance(config, AppConfig):
        raise ValueError("Invalid application configuration.")

    if config.mode not in ("local", "hybrid"):
        raise ValueError("Unsupported execution mode.")

    safe_incident = sanitize_incident(incident)

    validate_report_id(safe_incident.incident_id)

    if safe_incident.incident_id != incident.incident_id:
        raise ValueError("Invalid incident identifier.")

    backend = (
        "local" if config.mode == "local" else "s3"
    )

    investigation = investigate_configured_incident(
        incident,
        config,
        cloudwatch_client=cloudwatch_client
    )

    result = {
        **investigation,
        "storage_backend": backend,
        "persistence_status": "skipped",
        "persistence_error": None,
        "report_location": None,
        "report_path": None
    }

    if investigation["status"] == "failed":
        return result

    def unknown_outcome(code):
        result["persistence_status"] = "outcome_unknown"
        result["persistence_error"] = {
            "code": code,
            "message": "Report persistence could not be verified."
        }
        return result

    try:
        persistence = persist_incident_report(
            investigation,
            config,
            s3_client=s3_client
        )

    except Exception:
        return unknown_outcome(
            "UnexpectedPersistenceFailure"
        )

    if not isinstance(persistence, dict):
        return unknown_outcome(
            "InvalidPersistenceResponse"
        )

    if set(persistence) != {
        "backend", "status", "location", "error"
    }:
        return unknown_outcome(
            "InvalidPersistenceResponse"
        )

    if persistence["backend"] != backend:
        return unknown_outcome(
            "InvalidPersistenceResponse"
        )

    status = persistence["status"]
    location = persistence["location"]
    error = persistence["error"]

    if status not in (
        "saved",
        "duplicate",
        "rejected",
        "failed",
        "outcome_unknown"
    ):
        return unknown_outcome(
            "InvalidPersistenceResponse"
        )

    if status == "saved":

        if (
            not isinstance(location, str)
            or not location.strip()
            or error is not None
        ):
            return unknown_outcome(
                "InvalidPersistenceResponse"
            )

        if backend == "s3":

            from app.s3_storage import (
                build_report_key,
                validate_bucket_name
            )

            try:
                bucket = validate_bucket_name(
                    config.report_bucket
                )
                key = build_report_key(
                    safe_incident.incident_id
                )
            except ValueError:
                return unknown_outcome(
                    "InvalidPersistenceResponse"
                )

            if location != f"s3://{bucket}/{key}":
                return unknown_outcome(
                    "InvalidPersistenceResponse"
                )

        else:

            from pathlib import Path
            from app.report_storage import REPORT_DIR

            expected_path = (
                REPORT_DIR /
                f"{safe_incident.incident_id}.json"
            )

            if Path(location) != expected_path:
                return unknown_outcome(
                    "InvalidPersistenceResponse"
                )

    else:

        if (
            location is not None
            or not isinstance(error, dict)
            or not isinstance(error.get("code"), str)
            or not error["code"].strip()
        ):
            return unknown_outcome(
                "InvalidPersistenceResponse"
            )

        from app.evidence_security import (
            redact_sensitive_text
        )

        error = {
            key: redact_sensitive_text(value)
            if isinstance(value, str) else value
            for key, value in error.items()
            if key in (
                "code",
                "category",
                "message",
                "recommendation",
                "retryable"
            )
            and type(value) in (str, bool)
        }

    result["persistence_status"] = status
    result["persistence_error"] = error
    result["report_location"] = location

    if backend == "local" and status == "saved":
        result["report_path"] = location

    return result
