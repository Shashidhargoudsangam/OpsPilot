"""Permanent configured incident integration tests."""

import json
from dataclasses import replace
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError

from app.config import AppConfig
from app.models import Incident, Evidence, AIInvestigation

from app.incident_manager import (
    investigate_configured_incident,
    process_configured_incident
)


@pytest.fixture
def incident():
    return Incident(
        incident_id="INC-INTEGRATION-001",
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


@pytest.fixture
def report_dir(tmp_path, monkeypatch):
    directory = tmp_path / "reports"

    monkeypatch.setattr(
        "app.report_storage.REPORT_DIR",
        directory
    )

    return directory


def collection_result(
    config, evidence, status="completed"
):
    items = list(evidence)

    return {
        "mode": config.mode,
        "source": (
            "local_logs"
            if config.mode == "local"
            else "cloudwatch"
        ),
        "success": status != "failed",
        "status": status,
        "complete": status in ("completed", "empty"),
        "evidence": items,
        "evidence_count": len(items),
        "error": None
    }


def analysis_result(evidence):
    return AIInvestigation(
        root_cause_hypothesis="Possible database failure.",
        supporting_evidence=[
            item.description for item in evidence
        ],
        recommendations=["Check database connectivity."],
        confidence="medium" if evidence else "low",
        uncertainty="Further verification required."
    )


@pytest.mark.parametrize(
    "mode",
    ["local", "hybrid"]
)
@pytest.mark.parametrize(
    "status,count,support,expected",
    [
        ("completed", 1, True, "completed"),
        ("completed", 1, False, "insufficient_evidence"),
        ("empty", 0, False, "insufficient_evidence"),
        ("incomplete", 1, True, "incomplete"),
        ("incomplete", 0, False, "incomplete"),
        ("failed", 0, False, "failed")
    ]
)
def test_investigation_status_matrix(
    incident, config, hybrid_config, evidence,
    mode, status, count, support, expected
):
    selected = config if mode == "local" else hybrid_config
    items = [evidence] * count
    client = Mock() if mode == "hybrid" else None

    collection = collection_result(
        selected, items, status
    )

    analysis = analysis_result(
        items if support else []
    )

    with patch(
        "app.incident_manager.collect_incident_evidence",
        return_value=collection
    ) as collector, patch(
        "app.incident_manager.investigate_with_secure_ai",
        return_value=analysis
    ) as ai:

        result = investigate_configured_incident(
            incident,
            selected,
            cloudwatch_client=client
        )

    collector.assert_called_once_with(
        incident,
        selected,
        cloudwatch_client=client
    )

    assert result["status"] == expected
    assert result["collection_status"] == status
    assert result["evidence_count"] == count
    assert result["mode"] == mode

    if status == "failed":
        ai.assert_not_called()
        assert result["ai_investigation"] is None
        assert result["error"]["code"] == (
            "EvidenceCollectionFailed"
        )
    else:
        ai.assert_called_once_with(
            incident,
            items,
            routing_mode=selected.routing_mode
        )

        assert result["error"] is None

        if status == "incomplete":
            assert result["collection_complete"] is False

            assert result["ai_investigation"]["confidence"] == "low"

            assert result["ai_investigation"]["uncertainty"].startswith(
                "Evidence collection was incomplete."
            )


@pytest.mark.parametrize(
    "value",
    [None, [], "invalid", 123, True, {}]
)
def test_invalid_collection_object(
    incident, config, value
):
    with patch(
        "app.incident_manager.collect_incident_evidence",
        return_value=value
    ), patch(
        "app.incident_manager.investigate_with_secure_ai"
    ) as ai:

        result = investigate_configured_incident(
            incident, config
        )

    ai.assert_not_called()

    assert result["status"] == "failed"
    assert result["error"]["code"] == (
        "InvalidCollectionResult"
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("success", None),
        ("success", 1),
        ("success", False),
        ("complete", None),
        ("complete", 1),
        ("complete", False),
        ("evidence_count", True),
        ("evidence_count", -1),
        ("evidence_count", 2),
        ("evidence_count", "1"),
        ("evidence", None),
        ("evidence", [None]),
        ("evidence", ()),
        ("mode", "hybrid"),
        ("source", "cloudwatch"),
        ("status", "unknown"),
        ("status", "empty"),
        ("status", "failed"),
        ("status", "incomplete")
    ]
)
def test_invalid_collection_fields(
    incident, config, evidence, field, value
):
    collection = collection_result(
        config, [evidence]
    )

    collection[field] = value

    with patch(
        "app.incident_manager.collect_incident_evidence",
        return_value=collection
    ), patch(
        "app.incident_manager.investigate_with_secure_ai"
    ) as ai:

        result = investigate_configured_incident(
            incident, config
        )

    ai.assert_not_called()

    assert result["status"] == "failed"
    assert result["error"]["code"] == (
        "InvalidCollectionResult"
    )


@pytest.mark.parametrize(
    "exception_type",
    [
        RuntimeError,
        TypeError,
        ValueError,
        OSError,
        PermissionError,
        KeyError,
        AttributeError,
        TimeoutError
    ]
)
def test_unexpected_collection_failure(
    incident, config, exception_type
):
    with patch(
        "app.incident_manager.collect_incident_evidence",
        side_effect=exception_type("DemoPrivate123")
    ), patch(
        "app.incident_manager.investigate_with_secure_ai"
    ) as ai, patch(
        "app.incident_manager.save_configured_report"
    ) as storage:

        result = process_configured_incident(
            incident, config
        )

    ai.assert_not_called()
    storage.assert_not_called()

    assert result["status"] == "failed"
    assert result["collection_status"] == "failed"
    assert result["persistence_status"] == "skipped"
    assert result["error"]["code"] == (
        "UnexpectedCollectionFailure"
    )

    assert "DemoPrivate123" not in str(result)


@pytest.mark.parametrize(
    "exception_type",
    [KeyboardInterrupt, SystemExit]
)
def test_control_flow_exceptions_propagate(
    incident, config, exception_type
):
    with patch(
        "app.incident_manager.collect_incident_evidence",
        side_effect=exception_type()
    ):

        with pytest.raises(exception_type):
            investigate_configured_incident(
                incident, config
            )


@pytest.mark.parametrize(
    "exception_type,code",
    [
        (ValueError, "InvestigationInputRejected"),
        (RuntimeError, "AIInvestigationFailed")
    ]
)
def test_ai_failure(
    incident, config, evidence, exception_type, code
):
    with patch(
        "app.incident_manager.collect_incident_evidence",
        return_value=collection_result(
            config, [evidence]
        )
    ), patch(
        "app.incident_manager.investigate_with_secure_ai",
        side_effect=exception_type("DemoPrivate123")
    ), patch(
        "app.incident_manager.save_configured_report"
    ) as storage:

        result = process_configured_incident(
            incident, config
        )

    storage.assert_not_called()

    assert result["status"] == "failed"
    assert result["error"]["code"] == code
    assert result["persistence_status"] == "skipped"
    assert "DemoPrivate123" not in str(result)


@pytest.mark.parametrize(
    "exception_type,status,code",
    [
        (FileExistsError, "duplicate", "DuplicateReport"),
        (ValueError, "rejected", "ReportValidationFailed"),
        (OSError, "failed", "ReportStorageFailed")
    ]
)
def test_persistence_failure(
    incident, config, evidence,
    exception_type, status, code
):
    with patch(
        "app.incident_manager.collect_incident_evidence",
        return_value=collection_result(
            config, [evidence]
        )
    ), patch(
        "app.incident_manager.investigate_with_secure_ai",
        return_value=analysis_result([evidence])
    ), patch(
        "app.incident_manager.save_configured_report",
        side_effect=exception_type("DemoPrivate123")
    ):

        result = process_configured_incident(
            incident, config
        )

    assert result["status"] == "completed"
    assert result["persistence_status"] == status
    assert result["persistence_error"]["code"] == code
    assert result["report_path"] is None
    assert "DemoPrivate123" not in str(result)


@pytest.mark.parametrize(
    "identifier",
    [
        "../outside",
        "folder/report",
        "incident.json",
        "token=DemoPrivate123"
    ]
)
def test_unsafe_identifier_before_collection(
    incident, config, identifier
):
    item = incident.model_copy(
        update={"incident_id": identifier}
    )

    with patch(
        "app.incident_manager.collect_incident_evidence"
    ) as collector:

        with pytest.raises(ValueError):
            process_configured_incident(
                item, config
            )

    collector.assert_not_called()


@pytest.mark.parametrize(
    "invalid",
    [None, {}, 123, True]
)
def test_invalid_configuration(incident, invalid):
    with patch(
        "app.incident_manager.collect_incident_evidence"
    ) as collector:

        with pytest.raises(ValueError):
            investigate_configured_incident(
                incident, invalid
            )

    collector.assert_not_called()


def test_invalid_incident(config):
    with patch(
        "app.incident_manager.collect_incident_evidence"
    ) as collector:

        with pytest.raises(ValueError):
            investigate_configured_incident(
                None, config
            )

    collector.assert_not_called()


def mock_ai_response(**kwargs):
    payload = json.loads(
        kwargs["messages"][1]["content"]
    )

    return {
        "message": {
            "content": json.dumps({
                "root_cause_hypothesis": (
                    "Possible database failure."
                ),
                "supporting_evidence": (
                    payload["evidence"][:1]
                ),
                "recommendations": [
                    "Check database connectivity."
                ],
                "confidence": "medium",
                "uncertainty": (
                    "Further verification required."
                )
            })
        }
    }


def cloud_event(
    message="ERROR Payment database failed"
):
    return {
        "eventId": "EVENT-001",
        "logStreamName": "payment-server-01",
        "timestamp": 1795953599000,
        "message": message
    }


@pytest.mark.parametrize(
    "scenario,status,count,ai_calls",
    [
        ("normal", "completed", 1, 1),
        ("sensitive", "completed", 1, 1),
        ("duplicate", "completed", 1, 1),
        ("empty", "insufficient_evidence", 0, 0),
        ("unrelated", "insufficient_evidence", 0, 0),
        ("partial", "incomplete", 1, 1)
    ]
)
def test_cloud_end_to_end(
    incident, hybrid_config, report_dir,
    scenario, status, count, ai_calls
):
    events = [cloud_event()]

    if scenario == "sensitive":
        events = [
            cloud_event(
                "ERROR Payment password=DemoPrivate123"
            )
        ]

    elif scenario == "duplicate":
        events = [cloud_event(), cloud_event()]

    elif scenario == "empty":
        events = []

    elif scenario == "unrelated":
        events = [{
            **cloud_event("ERROR Inventory failed"),
            "logStreamName": "inventory-server"
        }]

    elif scenario == "partial":
        events.append({
            "eventId": "EVENT-002",
            "logStreamName": "payment-server-02",
            "timestamp": 1795953599000
        })

    client = Mock()

    client.filter_log_events.return_value = {
        "events": events
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=mock_ai_response
    ) as chat:

        result = process_configured_incident(
            incident,
            hybrid_config,
            cloudwatch_client=client
        )

    assert result["status"] == status
    assert result["evidence_count"] == count
    assert result["persistence_status"] == "saved"
    assert chat.call_count == ai_calls

    client.filter_log_events.assert_called_once()

    request = client.filter_log_events.call_args.kwargs

    assert request["logGroupName"] == hybrid_config.log_group
    assert request["filterPattern"] == "ERROR"
    assert request["limit"] == 100
    assert request["startTime"] < request["endTime"]

    path = report_dir / (
        incident.incident_id + ".json"
    )

    assert path.is_file()

    text = path.read_text()
    stored = json.loads(text)

    assert stored["status"] == status
    assert stored["evidence_count"] == count
    assert "DemoPrivate123" not in text
    assert "DemoPrivate123" not in str(result)

    if scenario == "sensitive":
        assert "[REDACTED]" in text
        assert "DemoPrivate123" not in str(
            chat.call_args_list
        )

    if scenario == "partial":
        assert stored["collection_complete"] is False

        assert stored["ai_investigation"]["confidence"] == "low"


def test_cloud_access_denied(
    incident, hybrid_config, report_dir
):
    client = Mock()

    client.filter_log_events.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDeniedException",
                "Message": "DemoPrivate123"
            }
        },
        "FilterLogEvents"
    )

    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        result = process_configured_incident(
            incident,
            hybrid_config,
            cloudwatch_client=client
        )

    chat.assert_not_called()

    assert result["status"] == "failed"
    assert result["persistence_status"] == "skipped"
    assert not report_dir.exists()
    assert "DemoPrivate123" not in str(result)


def test_cloud_missing_client(
    incident, hybrid_config, report_dir
):
    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        result = process_configured_incident(
            incident, hybrid_config
        )

    chat.assert_not_called()

    assert result["status"] == "failed"
    assert result["persistence_status"] == "skipped"
    assert not report_dir.exists()


def test_local_end_to_end(
    incident, config, evidence, report_dir
):
    with patch(
        "app.evidence_router.collect_log_evidence",
        return_value=[evidence]
    ) as collector, patch(
        "app.ai_investigator.ollama.chat",
        side_effect=mock_ai_response
    ) as chat:

        result = process_configured_incident(
            incident, config
        )

    collector.assert_called_once_with("payment")
    chat.assert_called_once()

    assert result["status"] == "completed"
    assert result["source"] == "local_logs"
    assert result["persistence_status"] == "saved"

    assert len(list(report_dir.glob("*.json"))) == 1


def test_end_to_end_duplicate_protection(
    incident, config, evidence, report_dir
):
    with patch(
        "app.evidence_router.collect_log_evidence",
        return_value=[evidence]
    ), patch(
        "app.ai_investigator.ollama.chat",
        side_effect=mock_ai_response
    ):

        first = process_configured_incident(
            incident, config
        )

        assert first["persistence_status"] == "saved"

        path = report_dir / (
            incident.incident_id + ".json"
        )

        original = path.read_bytes()

        second = process_configured_incident(
            incident, config
        )

    assert second["persistence_status"] == "duplicate"
    assert path.read_bytes() == original
    assert len(list(report_dir.glob("*.json"))) == 1
