import pytest
from pydantic import ValidationError

from app.models import Incident


def test_incident_rejects_empty_incident_id():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="",
            service="payment-service",
            severity="high",
            summary="Payment requests are failing"
        )


def test_incident_rejects_whitespace_incident_id():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="   ",
            service="payment-service",
            severity="high",
            summary="Payment requests are failing"
        )


def test_incident_rejects_empty_service():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-001",
            service="",
            severity="high",
            summary="Payment requests are failing"
        )


def test_incident_rejects_empty_summary():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-001",
            service="payment-service",
            severity="high",
            summary=""
        )


def test_incident_trims_whitespace():

    incident = Incident(
        incident_id="  TEST-001  ",
        service="  payment-service  ",
        severity="high",
        summary="  Payment requests are failing  "
    )

    assert incident.incident_id == "TEST-001"
    assert incident.service == "payment-service"
    assert incident.summary == "Payment requests are failing"


def test_incident_rejects_whitespace_service():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-002",
            service="   ",
            severity="high",
            summary="Payment requests are failing"
        )


def test_incident_rejects_whitespace_summary():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-003",
            service="payment-service",
            severity="high",
            summary="   "
        )


def test_incident_rejects_invalid_severity():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-004",
            service="payment-service",
            severity="urgent",
            summary="Payment requests are failing"
        )


def test_incident_rejects_integer_service():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-005",
            service=123,
            severity="high",
            summary="Payment requests are failing"
        )


def test_incident_rejects_extremely_long_summary():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-006",
            service="payment-service",
            severity="high",
            summary="A" * 10000
        )


def test_incident_accepts_summary_at_maximum_length():

    incident = Incident(
        incident_id="TEST-007",
        service="payment-service",
        severity="high",
        summary="A" * 2000
    )

    assert len(incident.summary) == 2000


def test_incident_rejects_summary_above_maximum_length():

    with pytest.raises(ValidationError):
        Incident(
            incident_id="TEST-008",
            service="payment-service",
            severity="high",
            summary="A" * 2001
        )
