from app.models import Incident
from app.investigator import collect_log_evidence
from app.ai_investigator import (
    prepare_ai_input,
    investigate_with_ai
)
from app.report_storage import (
    save_ai_report,
    read_ai_report
)
import app.report_storage as report_storage


def test_ai_investigation_without_evidence(
    tmp_path,
    monkeypatch
):
    """
    Test that an incident without matching logs
    produces a safe investigation and saved report.
    """

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create incident
    incident = Incident(
        incident_id="INC-002",
        service="authentication-service",
        severity="high",
        summary="Users are unable to log in"
    )

    # Step 3: Collect evidence
    evidence_items = collect_log_evidence(
        incident.service
    )

    assert evidence_items == []

    # Step 4: Prepare AI input
    ai_input = prepare_ai_input(
        incident,
        evidence_items
    )

    # Step 5: Investigate
    ai_analysis = investigate_with_ai(ai_input)

    # Verify the safe no-evidence response
    assert ai_analysis.confidence == "low"
    assert ai_analysis.supporting_evidence == []
    assert ai_analysis.root_cause_hypothesis

    # Step 6: Save report
    saved_path = save_ai_report(
        incident.incident_id,
        ai_analysis
    )

    # Verify the report was saved
    assert saved_path.exists()
    assert saved_path.parent == tmp_path

    # Step 7: Read and validate saved report
    saved_report = read_ai_report(
        incident.incident_id
    )

    assert saved_report["incident_id"] == "INC-002"
    assert saved_report["status"] == "insufficient_evidence"