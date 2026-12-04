"""Final meaningful boundary tests for Day 35."""

from unittest.mock import patch

import pytest

from app.models import Incident, AIInvestigation
from app.config import AppConfig
from app.report_storage import save_ai_report
from app.incident_manager import process_configured_incident
from app.evidence_security import sanitize_incident


def test_legacy_report_open_failure(tmp_path, monkeypatch):
    report_dir = tmp_path / "reports"

    monkeypatch.setattr(
        "app.report_storage.REPORT_DIR",
        report_dir
    )

    analysis = AIInvestigation(
        root_cause_hypothesis="Possible database failure.",
        supporting_evidence=["ERROR Database failed"],
        recommendations=["Check database connectivity."],
        confidence="medium",
        uncertainty="Further verification required."
    )

    with patch(
        "app.report_storage.open_private_file",
        side_effect=PermissionError("Simulated denial")
    ), patch(
        "app.report_storage.Path.unlink"
    ) as unlink:

        with pytest.raises(PermissionError):
            save_ai_report("INC-FINAL-001", analysis)

        unlink.assert_not_called()

    assert report_dir.is_dir()
    assert list(report_dir.iterdir()) == []


def test_changed_identifier_rejected_before_collection():
    incident = Incident.model_construct(
        incident_id="  INC-FINAL-002  ",
        service="payment",
        severity="high",
        summary="Payment service failed."
    )

    config = AppConfig(
        mode="local",
        aws_region="ap-southeast-2",
        log_group="",
        report_bucket="",
        routing_mode="fast",
        log_lookback_minutes=60,
        max_log_events=100
    )

    safe = sanitize_incident(incident)

    assert safe.incident_id == "INC-FINAL-002"
    assert safe.incident_id != incident.incident_id

    with patch(
        "app.incident_manager.collect_incident_evidence"
    ) as collector, patch(
        "app.incident_manager.investigate_with_secure_ai"
    ) as ai, patch(
        "app.incident_manager.save_configured_report"
    ) as storage:

        with pytest.raises(
            ValueError,
            match="Invalid incident identifier."
        ):
            process_configured_incident(
                incident,
                config
            )

    collector.assert_not_called()
    ai.assert_not_called()
    storage.assert_not_called()
