
import pytest
from pydantic import ValidationError

from app.models import Incident, Evidence, IncidentReport


def test_incident_model():

    incident = Incident(
        incident_id="TEST-001",
        service="payment-service",
        severity="high",
        summary="Payment requests are failing"
    )

    assert incident.incident_id == "TEST-001"
    assert incident.service == "payment-service"
    assert incident.severity == "high"
    assert incident.summary == "Payment requests are failing"


def test_evidence_model():

    evidence = Evidence(
        source="logs",
        description="Payment requests are returning HTTP 500 errors",
        relevant=True
    )

    assert evidence.source == "logs"
    assert evidence.relevant is True
    assert "HTTP 500" in evidence.description


def test_incident_report_model():

    evidence = Evidence(
        source="logs",
        description="Payment database connection failed",
        relevant=True
    )

    report = IncidentReport(
        incident_id="TEST-001",
        root_cause_hypothesis="Database connection issue",
        evidence=[evidence],
        recommendations=[
            "Check database connectivity",
            "Review recent database errors"
        ]
    )

    assert report.incident_id == "TEST-001"
    assert len(report.evidence) == 1
    assert len(report.recommendations) == 2


def test_invalid_evidence_source():

    with pytest.raises(ValidationError):
        Evidence(
            source="database",
            description="Database connection failed",
            relevant=True
        )
