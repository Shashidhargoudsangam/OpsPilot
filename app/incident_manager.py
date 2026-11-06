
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
