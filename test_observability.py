"""Consolidated observability regression tests."""

import json
import logging
from unittest.mock import Mock, patch

import pytest

from app import observability as obs


@pytest.fixture(autouse=True)
def isolated_monitoring(tmp_path, monkeypatch):

    logger = logging.getLogger(
        "opspilot.operations"
    )

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    monkeypatch.setattr(
        obs,
        "EVENT_FILE",
        tmp_path / "operations.jsonl"
    )

    yield

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def event(
    outcome="completed",
    duration=100,
    persistence="saved"
):

    return obs.record_event(
        "investigation",
        "local",
        outcome,
        duration,
        persistence=persistence
    )


def test_structured_event():

    result = event()

    assert obs.valid_event(result)
    assert result["outcome"] == "completed"
    assert result["duration_ms"] == 100

    assert obs.read_recent_events() == [result]


def test_unique_correlation_ids():

    assert (
        event()["correlation_id"]
        != event()["correlation_id"]
    )


def test_unknown_labels_are_sanitized():

    result = obs.record_event(
        "investigation",
        "password=SecretDemo",
        "token=SecretDemo",
        10,
        persistence="SecretDemo"
    )

    assert "SecretDemo" not in str(result)
    assert result["mode"] == "unknown"
    assert result["outcome"] == "unknown"


@pytest.mark.parametrize(
    "duration",
    [-1, float("nan"), float("inf"), True, "100", None]
)
def test_invalid_duration(duration):

    with pytest.raises(ValueError):
        event(duration=duration)


@pytest.mark.parametrize(
    "count", [-1, 101, True, "4", None]
)
def test_invalid_evidence_count(count):

    result = obs.record_event(
        "investigation",
        "local",
        "completed",
        10,
        evidence_count=count
    )

    assert result["evidence_count"] == 0


@pytest.mark.parametrize(
    "limit", [0, -1, 1001, True, "10"]
)
def test_invalid_read_limit(limit):

    with pytest.raises(ValueError):
        obs.read_recent_events(limit)


def test_empty_metrics():

    metrics = obs.summarize_events([])

    assert metrics["total_investigations"] == 0
    assert metrics["completion_rate"] is None
    assert metrics["average_duration_ms"] is None
    assert metrics["p95_duration_ms"] is None


def test_metrics_calculation():

    events = [
        event("completed", 100),
        event("completed", 200),
        event("failed", 300, "skipped"),
        event("rejected", 400, "not_applicable")
    ]

    metrics = obs.summarize_events(events)

    assert metrics["total_investigations"] == 4
    assert metrics["completed"] == 2
    assert metrics["failed"] == 1
    assert metrics["rejected"] == 1
    assert metrics["completion_rate"] == 50
    assert metrics["average_duration_ms"] == 250
    assert metrics["p95_duration_ms"] == 400
    assert metrics["reports_saved"] == 2


def test_storage_metrics_are_separate():

    events = [
        event("completed", 10, "failed"),
        event("completed", 20, "outcome_unknown"),
        event("completed", 30, "duplicate")
    ]

    metrics = obs.summarize_events(events)

    assert metrics["completion_rate"] == 100
    assert metrics["storage_failures"] == 2
    assert metrics["reports_saved"] == 0


def test_non_investigation_operations():

    result = obs.record_event(
        "report_listing", "local", "empty", 10
    )

    metrics = obs.summarize_events([result])

    assert metrics["total_operations"] == 1
    assert metrics["total_investigations"] == 0


def test_warning_thresholds():

    events = [
        event("failed", 70000, "failed")
        for _ in range(5)
    ]

    warnings = obs.monitoring_warnings(
        obs.summarize_events(events)
    )

    assert len(warnings) == 4


def test_malformed_records_are_skipped():

    expected = event()

    with obs.EVENT_FILE.open("a") as file:

        file.write("invalid json" + chr(10))
        file.write("{}" + chr(10))
        file.write("null" + chr(10))

    assert obs.read_recent_events() == [expected]


def test_bounded_recent_events():

    events = [
        event(duration=index)
        for index in range(10)
    ]

    assert obs.read_recent_events(3) == events[-3:]


def test_rotation(monkeypatch):

    monkeypatch.setattr(
        obs, "MAX_LOG_BYTES", 2048
    )

    for index in range(100):
        event(duration=index)

    paths = list(
        obs.EVENT_FILE.parent.glob(
            "operations.jsonl*"
        )
    )

    assert 1 < len(paths) <= 4

    assert all(
        path.stat().st_size <= 2048
        for path in paths
    )

    assert obs.read_recent_events()


def test_operation_preserves_result():

    config = Mock(mode="local")

    expected = {
        "status": "completed",
        "persistence_status": "saved",
        "evidence_count": 4
    }

    @obs.observe_operation("investigation", 0)
    def run(config):
        return expected

    assert run(config) is expected

    result = obs.read_recent_events()[0]

    assert result["outcome"] == "completed"
    assert result["persistence"] == "saved"
    assert result["evidence_count"] == 4


@pytest.mark.parametrize(
    "error,outcome",
    [
        (ValueError, "rejected"),
        (RuntimeError, "failed")
    ]
)
def test_operation_preserves_exception(error, outcome):

    @obs.observe_operation("investigation", 0)
    def run(config):
        raise error("password=PrivateDemo")

    with pytest.raises(error):
        run(Mock(mode="local"))

    result = obs.read_recent_events()[0]

    assert result["outcome"] == outcome
    assert "PrivateDemo" not in str(result)


def test_monitoring_failure_is_nonfatal():

    @obs.observe_operation("investigation", 0)
    def run(config):
        return {"status": "completed"}

    with patch.object(
        obs,
        "record_event",
        side_effect=OSError("Disk failure")
    ):

        assert run(
            Mock(mode="local")
        ) == {"status": "completed"}


def test_ollama_health_success():

    with patch.object(
        obs, "build_opener"
    ) as opener:

        response = (
            opener.return_value.open.return_value
            .__enter__.return_value
        )

        response.status = 200

        assert obs.check_ollama() == "reachable"


def test_ollama_health_failure():

    with patch.object(
        obs, "build_opener"
    ) as opener:

        opener.return_value.open.side_effect = (
            OSError("Unavailable")
        )

        assert obs.check_ollama() == "unavailable"


def test_system_health():

    with patch.object(
        obs,
        "check_ollama",
        return_value="reachable"
    ):

        result = obs.get_system_health()

    assert result["application"] == "running"
    assert result["ollama"] == "reachable"
    assert result["aws"] == "not_checked"


def test_dashboard_service_monitoring():

    from app.dashboard_service import (
        submit_dashboard_incident
    )

    config = Mock(mode="local")

    expected = {
        "status": "completed",
        "persistence_status": "saved",
        "evidence_count": 4
    }

    with patch(
        "app.dashboard_service.process_routed_incident",
        return_value=expected
    ):

        result = submit_dashboard_incident(
            "INC-MONITOR-001",
            "payment-service",
            "high",
            "Database connection failure",
            config
        )

    assert result == expected

    recorded = obs.read_recent_events()

    assert len(recorded) == 1
    assert recorded[0]["outcome"] == "completed"
    assert recorded[0]["persistence"] == "saved"


def test_monitoring_dashboard(monkeypatch):

    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv(
        "OPSPILOT_MODE", "local"
    )

    event()

    app = AppTest.from_file(
        "dashboard.py"
    ).run(timeout=20)

    assert not app.exception

    button = next(
        button for button in app.button
        if button.label
        == "Refresh monitoring metrics"
    )

    button.click().run(timeout=20)

    assert not app.exception

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Investigations"] == "1"
    assert metrics["Reports saved"] == "1"
