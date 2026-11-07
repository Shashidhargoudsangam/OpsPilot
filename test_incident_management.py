import app.incident_manager as incident_manager
import app.report_storage as report_storage

from app.models import Incident, Evidence, AIInvestigation


def test_multiple_incident_management(tmp_path, monkeypatch):

    # Step 1: Isolate report storage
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

    # Step 2: Create three incidents
    incidents = [
        Incident(
            incident_id="INC-501",
            service="payment-service",
            severity="high",
            summary="Payment requests are failing"
        ),
        Incident(
            incident_id="INC-502",
            service="authentication-service",
            severity="critical",
            summary="Users cannot log in"
        ),
        Incident(
            incident_id="INC-503",
            service="inventory-service",
            severity="medium",
            summary="Inventory updates are delayed"
        )
    ]

    # Step 3: Mock evidence collection
    def fake_collect_evidence(service):

        if service == "payment-service":
            return [
                Evidence(
                    source="logs",
                    description="Database connection failed",
                    relevant=True
                )
            ]

        return []

    monkeypatch.setattr(
        incident_manager,
        "collect_log_evidence",
        fake_collect_evidence
    )

    # Step 4: Mock AI investigation
    def fake_investigation(ai_input):

        evidence = ai_input["evidence"]

        if evidence:
            return AIInvestigation(
                root_cause_hypothesis=(
                    "Database connectivity is affecting payments."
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

    # Step 5: Process all incidents
    results = []

    for incident in incidents:

        result = incident_manager.process_incident(incident)

        results.append(result)

    # Step 6: Verify incident processing
    assert len(results) == 3

    assert results[0]["status"] == "completed"
    assert results[0]["evidence_count"] == 1

    assert results[1]["status"] == "insufficient_evidence"
    assert results[1]["evidence_count"] == 0

    assert results[2]["status"] == "insufficient_evidence"
    assert results[2]["evidence_count"] == 0

    # Step 7: Verify saved reports
    saved_reports = report_storage.list_ai_reports()

    assert len(saved_reports) == 3

    # Step 8: Verify incident IDs
    saved_ids = {
        report["incident_id"]
        for report in saved_reports
    }

    assert saved_ids == {
        "INC-501",
        "INC-502",
        "INC-503"
    }

    # Step 9: Verify report statuses
    statuses = {
        report["incident_id"]: report["status"]
        for report in saved_reports
    }

    assert statuses["INC-501"] == "completed"
    assert statuses["INC-502"] == "insufficient_evidence"
    assert statuses["INC-503"] == "insufficient_evidence"