"""Permanent tests for OpsPilot evidence routing."""

from dataclasses import replace
from unittest.mock import Mock, patch

import pytest

from app.models import Incident, Evidence
from app.config import AppConfig

from app.evidence_router import (
    build_routing_failure,
    collect_local_evidence,
    collect_hybrid_evidence,
    collect_incident_evidence
)


@pytest.fixture
def incident():
    return Incident(
        incident_id="INC-ROUTER-001",
        service="payment",
        severity="high",
        summary="Payment service failed."
    )


@pytest.fixture
def config():
    return AppConfig(
        mode="local",
        aws_region="ap-southeast-2",
        log_group="",
        report_bucket="",
        routing_mode="fast",
        log_lookback_minutes=60,
        max_log_events=100
    )


@pytest.fixture
def hybrid_config(config):
    return replace(
        config,
        mode="hybrid",
        log_group="/opspilot/payment-service",
        report_bucket="opspilot-test-bucket"
    )


@pytest.fixture
def evidence():
    return Evidence(
        source="logs",
        description="ERROR Payment database failed",
        relevant=True
    )


@pytest.mark.parametrize(
    "retryable",
    [False, True]
)
def test_failure_contract(retryable):
    result = build_routing_failure(
        mode="local",
        source="local_logs",
        code="TestFailure",
        message="Collection failed.",
        recommendation="Check the evidence source.",
        retryable=retryable
    )

    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["mode"] == "local"
    assert result["source"] == "local_logs"
    assert result["complete"] is False
    assert result["evidence"] == []
    assert result["evidence_metadata"] == []
    assert result["evidence_count"] == 0
    assert result["retrieval"] is None
    assert result["processing"] is None
    assert result["error"]["category"] == "collection"
    assert result["error"]["code"] == "TestFailure"
    assert result["error"]["retryable"] is retryable


def test_default_retryable():
    result = build_routing_failure(
        mode="local",
        source="local_logs",
        code="TestFailure",
        message="Collection failed.",
        recommendation="Check the source."
    )

    assert result["error"]["retryable"] is False


@pytest.mark.parametrize(
    "count",
    [0, 1, 3]
)
def test_local_collection(evidence, count):
    items = [evidence] * count

    with patch(
        "app.evidence_router.collect_log_evidence",
        return_value=items
    ) as collector:

        result = collect_local_evidence("payment")

    collector.assert_called_once_with("payment")

    assert result["success"] is True
    assert result["mode"] == "local"
    assert result["source"] == "local_logs"
    assert result["complete"] is True
    assert result["evidence"] == items
    assert result["evidence_count"] == count
    assert result["evidence_metadata"] == []
    assert result["error"] is None

    expected = "completed" if count else "empty"

    assert result["status"] == expected


def test_local_service_whitespace(evidence):
    with patch(
        "app.evidence_router.collect_log_evidence",
        return_value=[evidence]
    ) as collector:

        result = collect_local_evidence("  payment  ")

    collector.assert_called_once_with("payment")

    assert result["status"] == "completed"


@pytest.mark.parametrize(
    "service",
    ["", "   ", None, 123, True, [], {}]
)
def test_invalid_local_service(service):
    with patch(
        "app.evidence_router.collect_log_evidence"
    ) as collector:

        result = collect_local_evidence(service)

    collector.assert_not_called()

    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["error"]["code"] == "InvalidServiceName"


@pytest.mark.parametrize(
    "exception_type,code",
    [
        (FileNotFoundError, "LocalLogFileNotFound"),
        (PermissionError, "LocalLogReadError"),
        (OSError, "LocalLogReadError")
    ]
)
def test_local_file_failure(exception_type, code):
    with patch(
        "app.evidence_router.collect_log_evidence",
        side_effect=exception_type("private-test-path")
    ):

        result = collect_local_evidence("payment")

    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["complete"] is False
    assert result["evidence_count"] == 0
    assert result["error"]["code"] == code
    assert "private-test-path" not in str(result)


@pytest.mark.parametrize(
    "status,success,complete,count",
    [
        ("completed", True, True, 1),
        ("empty", True, True, 0),
        ("incomplete", True, False, 1),
        ("incomplete", True, False, 0),
        ("failed", False, False, 0)
    ]
)
def test_hybrid_collection_status(
    incident,
    hybrid_config,
    evidence,
    status,
    success,
    complete,
    count
):
    client = Mock()

    original = {
        "success": success,
        "status": status,
        "complete": complete,
        "evidence": [evidence] * count,
        "evidence_count": count,
        "evidence_metadata": [],
        "retrieval": None,
        "processing": None,
        "error": None if success else {
            "code": "TestFailure"
        }
    }

    snapshot = original.copy()

    with patch(
        "app.evidence_router.collect_cloudwatch_evidence",
        return_value=original
    ) as collector:

        result = collect_hybrid_evidence(
            incident,
            hybrid_config,
            cloudwatch_client=client
        )

    collector.assert_called_once_with(
        client=client,
        log_group=hybrid_config.log_group,
        service=incident.service,
        lookback_minutes=60,
        max_events=100
    )

    assert result == {
        **original,
        "mode": "hybrid",
        "source": "cloudwatch"
    }

    assert result is not original
    assert original == snapshot
    assert "mode" not in original
    assert "source" not in original


def test_missing_cloudwatch_client(
    incident,
    hybrid_config
):
    with patch(
        "app.evidence_router.collect_cloudwatch_evidence"
    ) as collector:

        result = collect_hybrid_evidence(
            incident,
            hybrid_config
        )

    collector.assert_not_called()

    assert result["status"] == "failed"
    assert result["success"] is False
    assert result["error"]["code"] == (
        "CloudWatchClientRequired"
    )


@pytest.mark.parametrize(
    "with_client",
    [False, True]
)
def test_local_routing_isolation(
    incident,
    config,
    with_client
):
    client = Mock() if with_client else None

    expected = {"status": "completed"}

    with patch(
        "app.evidence_router.collect_local_evidence",
        return_value=expected
    ) as local, patch(
        "app.evidence_router.collect_hybrid_evidence"
    ) as hybrid:

        result = collect_incident_evidence(
            incident,
            config,
            cloudwatch_client=client
        )

    local.assert_called_once_with(incident.service)
    hybrid.assert_not_called()

    assert result == expected


@pytest.mark.parametrize(
    "with_client",
    [False, True]
)
def test_hybrid_routing_isolation(
    incident,
    hybrid_config,
    with_client
):
    client = Mock() if with_client else None

    expected = {"status": "completed"}

    with patch(
        "app.evidence_router.collect_local_evidence"
    ) as local, patch(
        "app.evidence_router.collect_hybrid_evidence",
        return_value=expected
    ) as hybrid:

        result = collect_incident_evidence(
            incident,
            hybrid_config,
            cloudwatch_client=client
        )

    local.assert_not_called()

    hybrid.assert_called_once_with(
        incident,
        hybrid_config,
        cloudwatch_client=client
    )

    assert result == expected


def test_unsupported_execution_mode(
    incident,
    config
):
    invalid = replace(config, mode="unsupported")

    with patch(
        "app.evidence_router.collect_local_evidence"
    ) as local, patch(
        "app.evidence_router.collect_hybrid_evidence"
    ) as hybrid:

        result = collect_incident_evidence(
            incident,
            invalid
        )

    local.assert_not_called()
    hybrid.assert_not_called()

    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["mode"] == "unknown"
    assert result["source"] == "unknown"
    assert result["error"]["code"] == (
        "UnsupportedExecutionMode"
    )


def test_custom_cloudwatch_configuration(
    incident,
    hybrid_config
):
    config = replace(
        hybrid_config,
        log_lookback_minutes=30,
        max_log_events=50
    )

    client = Mock()

    with patch(
        "app.evidence_router.collect_cloudwatch_evidence",
        return_value={"status": "empty"}
    ) as collector:

        collect_hybrid_evidence(
            incident,
            config,
            cloudwatch_client=client
        )

    collector.assert_called_once_with(
        client=client,
        log_group=config.log_group,
        service=incident.service,
        lookback_minutes=30,
        max_events=50
    )
