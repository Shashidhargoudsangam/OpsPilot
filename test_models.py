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
