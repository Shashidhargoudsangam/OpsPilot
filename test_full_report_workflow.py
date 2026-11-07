import app.ai_investigator as ai_investigator
import app.report_storage as report_storage

from app.models import Incident, AIInvestigation
from app.investigator import collect_log_evidence
from app.ai_investigator import prepare_ai_input


def test_full_report_workflow(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create incident
    incident = Incident(
        incident_id="INC-301",
        service="payment-service",
        severity="high",
        summary="Payment requests are failing"
    )

    # Step 3: Collect real log evidence
    evidence_items = collect_log_evidence(
        incident.service
    )

    assert len(evidence_items) > 0

    # Step 4: Prepare AI input
    ai_input = prepare_ai_input(
        incident,
        evidence_items
    )

    assert ai_input["incident_id"] == "INC-301"
    assert ai_input["service"] == "payment-service"
    assert len(ai_input["evidence"]) > 0

    # Step 5: Create a controlled AI response
    def fake_investigation(ai_input):

        return AIInvestigation(
            root_cause_hypothesis=(
                "Database connection failures are affecting "
                "payment processing."
            ),
            supporting_evidence=ai_input["evidence"],
            recommendations=[
                "Check database connectivity.",
                "Review database connection settings."
            ],
            confidence="medium",
            uncertainty=(
                "The database issue requires further verification."
            )
        )

    # Replace the real AI call with our controlled response
    monkeypatch.setattr(
        ai_investigator,
        "investigate_with_ai",
        fake_investigation
    )

    # Step 6: Run investigation
    ai_analysis = ai_investigator.investigate_with_ai(
        ai_input
    )

    assert ai_analysis.confidence == "medium"
    assert len(ai_analysis.supporting_evidence) > 0

    # Step 7: Save report
    saved_path = report_storage.save_ai_report(
        incident.incident_id,
        ai_analysis
    )

    assert saved_path.exists()

    # Step 8: Read saved report
    saved_report = report_storage.read_ai_report(
        incident.incident_id
    )

    # Step 9: Verify report
    assert saved_report["incident_id"] == "INC-301"

    assert saved_report["ai_investigation"][
        "root_cause_hypothesis"
    ] == ai_analysis.root_cause_hypothesis

    assert saved_report["status"] == "completed"

    assert saved_report["created_at"] is not None