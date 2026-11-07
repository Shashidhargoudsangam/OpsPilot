
import app.incident_manager as incident_manager
import app.report_storage as report_storage

from app.models import Incident, AIInvestigation


def test_multiple_incidents(tmp_path, monkeypatch):

    # Step 1: Store test reports in temporary storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    monkeypatch.setattr(
        incident_manager,
        "save_ai_report",
        report_storage.save_ai_report
    )

    # Step 2: Prepare three test incidents
    incidents = [
        Incident(
            incident_id="TEST-101",
            service="payment-service",
            severity="high",
            summary="Payment requests are failing"
        ),
        Incident(
            incident_id="TEST-102",
            service="authentication-service",
            severity="critical",
            summary="Users cannot log in"
        ),
        Incident(
            incident_id="TEST-103",
            service="inventory-service",
            severity="medium",
            summary="Inventory updates are delayed"
        )
    ]

    # Step 3: Mock AI investigation
    def fake_investigation(ai_input):

        evidence = ai_input["evidence"]

        if evidence:
            return AIInvestigation(
                root_cause_hypothesis=(
                    "Database connectivity issues may be affecting the service."
                ),
                supporting_evidence=evidence,
                recommendations=[
                    "Check database connectivity."
                ],
                confidence="medium",
                uncertainty="Further verification is required."
            )

        return AIInvestigation(
            root_cause_hypothesis=(
                "Insufficient evidence to determine the root cause."
            ),
            supporting_evidence=[],
            recommendations=[
                "Collect application logs."
            ],
            confidence="low",
            uncertainty="No matching evidence was supplied."
        )

    monkeypatch.setattr(
        incident_manager,
        "investigate_with_ai",
        fake_investigation
    )

    # Step 4: Process all incidents
    results = [
        incident_manager.process_incident(incident)
        for incident in incidents
    ]

    # Step 5: Verify results
    assert len(results) == 3

    assert results[0]["incident_id"] == "TEST-101"
    assert results[0]["evidence_count"] == 4
    assert results[0]["status"] == "completed"

    assert results[1]["incident_id"] == "TEST-102"
    assert results[1]["evidence_count"] == 0
    assert results[1]["status"] == "insufficient_evidence"

    assert results[2]["incident_id"] == "TEST-103"
    assert results[2]["evidence_count"] == 0
    assert results[2]["status"] == "insufficient_evidence"

    # Step 6: Verify all reports were saved
    saved_reports = report_storage.list_ai_reports()

    assert len(saved_reports) == 3
    assert {
        report["incident_id"]
        for report in saved_reports
    } == {"TEST-101", "TEST-102", "TEST-103"}
