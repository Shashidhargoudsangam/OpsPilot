import app.incident_manager as incident_manager
import app.report_storage as report_storage

from app.models import Incident, Evidence, AIInvestigation


def test_incident_manager(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create incident
    incident = Incident(
        incident_id="INC-401",
        service="payment-service",
        severity="high",
        summary="Payment requests are failing"
    )

    # Step 3: Create controlled evidence
    evidence = [
        Evidence(
            source="logs",
            description="Database connection failed",
            relevant=True
        )
    ]

    def fake_collect_evidence(service):
        return evidence

    monkeypatch.setattr(
        incident_manager,
        "collect_log_evidence",
        fake_collect_evidence
    )

    # Step 4: Create controlled AI response
    def fake_investigation(ai_input):

        return AIInvestigation(
            root_cause_hypothesis=(
                "Database connectivity is affecting payments."
            ),
            supporting_evidence=ai_input["evidence"],
            recommendations=[
                "Check database connectivity."
            ],
            confidence="medium",
            uncertainty=(
                "Further database investigation is required."
            )
        )

    monkeypatch.setattr(
        incident_manager,
        "investigate_with_ai",
        fake_investigation
    )

    # Step 5: Connect actual report storage
    monkeypatch.setattr(
        incident_manager,
        "save_ai_report",
        report_storage.save_ai_report
    )

    # Step 6: Process incident
    result = incident_manager.process_incident(incident)

    # Step 7: Verify processing result
    assert result["incident_id"] == "INC-401"
    assert result["service"] == "payment-service"
    assert result["severity"] == "high"
    assert result["evidence_count"] == 1
    assert result["status"] == "completed"
    assert result["confidence"] == "medium"

    # Step 8: Verify saved report
    saved_report = report_storage.read_ai_report("INC-401")

    assert saved_report["incident_id"] == "INC-401"
    assert saved_report["status"] == "completed"

    assert (
        saved_report["ai_investigation"]["confidence"]
        == "medium"
    )