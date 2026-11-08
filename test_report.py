
import app.report_generator as report_generator

from app.models import Incident, Evidence


def test_generate_incident_report(monkeypatch):

    # Step 1: Create a test incident
    incident = Incident(
        incident_id="TEST-REPORT-001",
        service="authentication-service",
        severity="high",
        summary="Users are unable to log in"
    )

    # Step 2: Provide controlled evidence
    sample_evidence = [
        Evidence(
            source="logs",
            description="Authentication service returned HTTP 500",
            relevant=True
        ),
        Evidence(
            source="logs",
            description="Login database connection failed",
            relevant=True
        )
    ]

    # Step 3: Mock evidence collection
    monkeypatch.setattr(
        report_generator,
        "collect_log_evidence",
        lambda service: sample_evidence
    )

    # Step 4: Generate incident report
    report = report_generator.generate_incident_report(
        incident
    )

    # Step 5: Verify report details
    assert report.incident_id == "TEST-REPORT-001"
    assert len(report.evidence) == 2
    assert report.root_cause_hypothesis
    assert report.recommendations
    assert all(item.relevant for item in report.evidence)


def test_generate_incident_report_without_evidence(monkeypatch):

    incident = Incident(
        incident_id="TEST-REPORT-002",
        service="authentication-service",
        severity="high",
        summary="Users are unable to log in"
    )

    # Simulate no matching evidence
    monkeypatch.setattr(
        report_generator,
        "collect_log_evidence",
        lambda service: []
    )

    report = report_generator.generate_incident_report(
        incident
    )

    assert report.incident_id == "TEST-REPORT-002"
    assert report.evidence == []

    assert (
        "No matching error logs were found"
        in report.root_cause_hypothesis
    )

    assert (
        "Further investigation is required"
        in report.root_cause_hypothesis
    )

    assert len(report.recommendations) == 3
