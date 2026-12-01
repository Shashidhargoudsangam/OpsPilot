"""Permanent routed incident manager tests."""

from copy import deepcopy
from dataclasses import replace
from unittest.mock import Mock, patch

import pytest

from app.config import AppConfig
from app.models import Incident
from app.report_storage import REPORT_DIR
from app.incident_manager import process_routed_incident


@pytest.fixture
def routed_incident():

    return Incident(
        incident_id="INC-ROUTED-001",
        service="payment",
        severity="high",
        summary="Payment database connection failed."
    )


@pytest.fixture
def routed_config():

    return AppConfig(
        mode="local",
        aws_region="ap-southeast-2",
        log_group="/opspilot/payment-service",
        report_bucket="opspilot-test-reports",
        routing_mode="legacy",
        log_lookback_minutes=60,
        max_log_events=100
    )


def make_routed_investigation(mode, status):

    result = {
        "incident_id": "INC-ROUTED-001",
        "service": "payment",
        "severity": "high",
        "mode": mode,
        "source": (
            "local_logs"
            if mode == "local"
            else "cloudwatch"
        ),
        "collection_status": "completed",
        "collection_complete": True,
        "evidence_count": 1,
        "status": status,
        "ai_investigation": {
            "root_cause_hypothesis": (
                "Possible database connection failure."
            ),
            "supporting_evidence": [
                "ERROR Database connection failed"
            ],
            "recommendations": [
                "Check database connectivity."
            ],
            "confidence": "medium",
            "uncertainty": "Further verification required."
        },
        "error": None
    }

    if status == "insufficient_evidence":
        result["evidence_count"] = 0
        result["collection_status"] = "empty"
        result["ai_investigation"]["supporting_evidence"] = []
        result["ai_investigation"]["confidence"] = "low"

    elif status == "incomplete":
        result["collection_status"] = "incomplete"
        result["collection_complete"] = False
        result["ai_investigation"]["confidence"] = "low"
        result["ai_investigation"]["uncertainty"] = (
            "Evidence collection was incomplete."
        )

    elif status == "failed":
        result["collection_status"] = "failed"
        result["collection_complete"] = False
        result["evidence_count"] = 0
        result["ai_investigation"] = None
        result["error"] = {
            "code": "CollectionFailed",
            "message": "Evidence collection failed."
        }

    return result


def expected_routed_location(mode):

    if mode == "local":
        return str(
            REPORT_DIR / "INC-ROUTED-001.json"
        )

    return (
        "s3://opspilot-test-reports/"
        "reports/INC-ROUTED-001.json"
    )


@pytest.mark.parametrize("mode", ["local", "hybrid"])
@pytest.mark.parametrize(
    "investigation_status",
    ["completed", "insufficient_evidence", "incomplete"]
)
@pytest.mark.parametrize(
    "persistence_status",
    ["saved", "duplicate", "rejected", "failed",
     "outcome_unknown"]
)
def test_routed_status_matrix(
    routed_incident,
    routed_config,
    mode,
    investigation_status,
    persistence_status
):

    config = replace(routed_config, mode=mode)

    investigation = make_routed_investigation(
        mode, investigation_status
    )

    original = deepcopy(investigation)

    backend = "local" if mode == "local" else "s3"

    location = (
        expected_routed_location(mode)
        if persistence_status == "saved"
        else None
    )

    error = (
        None
        if persistence_status == "saved"
        else {
            "code": "SimulatedStorageFailure",
            "message": "Storage operation unsuccessful."
        }
    )

    persistence = {
        "backend": backend,
        "status": persistence_status,
        "location": location,
        "error": error
    }

    cloudwatch = Mock()
    s3 = Mock()

    with patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=investigation
    ) as investigate, patch(
        "app.incident_manager.persist_incident_report",
        return_value=persistence
    ) as persist:

        response = process_routed_incident(
            routed_incident,
            config,
            cloudwatch_client=cloudwatch,
            s3_client=s3
        )

    investigate.assert_called_once_with(
        routed_incident,
        config,
        cloudwatch_client=cloudwatch
    )

    persist.assert_called_once_with(
        investigation,
        config,
        s3_client=s3
    )

    assert response == {
        **original,
        "storage_backend": backend,
        "persistence_status": persistence_status,
        "persistence_error": error,
        "report_location": location,
        "report_path": (
            location if mode == "local" else None
        )
    }

    assert investigation == original

    cloudwatch.filter_log_events.assert_not_called()
    s3.put_object.assert_not_called()


@pytest.mark.parametrize("mode", ["local", "hybrid"])
def test_routed_failed_investigation_skips_storage(
    routed_incident,
    routed_config,
    mode
):

    config = replace(routed_config, mode=mode)

    investigation = make_routed_investigation(
        mode, "failed"
    )

    original = deepcopy(investigation)

    with patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=investigation
    ) as investigate, patch(
        "app.incident_manager.persist_incident_report"
    ) as persist:

        response = process_routed_incident(
            routed_incident,
            config
        )

    investigate.assert_called_once_with(
        routed_incident,
        config,
        cloudwatch_client=None
    )

    persist.assert_not_called()

    assert response == {
        **original,
        "storage_backend": (
            "local" if mode == "local" else "s3"
        ),
        "persistence_status": "skipped",
        "persistence_error": None,
        "report_location": None,
        "report_path": None
    }

    assert investigation == original


# ===== INPUT VALIDATION =====

@pytest.mark.parametrize(
    "config",
    [None, {}, "local", 123]
)
def test_final_invalid_config(routed_incident, config):

    with patch(
        "app.incident_manager.investigate_configured_incident"
    ) as investigate, patch(
        "app.incident_manager.persist_incident_report"
    ) as persist:

        with pytest.raises(
            ValueError,
            match="Invalid application configuration"
        ):
            process_routed_incident(
                routed_incident, config
            )

    investigate.assert_not_called()
    persist.assert_not_called()


@pytest.mark.parametrize(
    "mode",
    ["cloud", "", "unsupported", None]
)
def test_final_invalid_mode(
    routed_incident, routed_config, mode
):

    config = replace(routed_config, mode=mode)

    with patch(
        "app.incident_manager.investigate_configured_incident"
    ) as investigate:

        with pytest.raises(
            ValueError,
            match="Unsupported execution mode"
        ):
            process_routed_incident(
                routed_incident, config
            )

    investigate.assert_not_called()


@pytest.mark.parametrize(
    "incident_id",
    [
        "../unsafe",
        "INC/001",
        "INC 001",
        "INC.001",
        "A" * 129,
        "AKIAABCDEFGHIJKLMNOP"
    ]
)
def test_final_unsafe_identifier(
    routed_incident, routed_config, incident_id
):

    routed_incident.incident_id = incident_id

    with patch(
        "app.incident_manager.investigate_configured_incident"
    ) as investigate, patch(
        "app.incident_manager.persist_incident_report"
    ) as persist:

        with pytest.raises(ValueError):
            process_routed_incident(
                routed_incident, routed_config
            )

    investigate.assert_not_called()
    persist.assert_not_called()


@pytest.mark.parametrize(
    "incident",
    [None, {}, "invalid", 123]
)
def test_final_invalid_incident(
    routed_config, incident
):

    with patch(
        "app.incident_manager.investigate_configured_incident"
    ) as investigate:

        with pytest.raises(ValueError):
            process_routed_incident(
                incident, routed_config
            )

    investigate.assert_not_called()


# ===== DEFENSIVE RESPONSE VALIDATION =====

def make_final_persistence(mode="hybrid", **changes):

    response = {
        "backend": "s3" if mode == "hybrid" else "local",
        "status": "saved",
        "location": expected_routed_location(mode),
        "error": None
    }

    response.update(changes)

    return response


def assert_final_unknown(
    response,
    code="InvalidPersistenceResponse"
):

    assert response["status"] == "completed"
    assert response["persistence_status"] == "outcome_unknown"
    assert response["report_location"] is None
    assert response["report_path"] is None

    assert response["persistence_error"] == {
        "code": code,
        "message": "Report persistence could not be verified."
    }


def run_final_response(
    incident, config, persistence
):

    investigation = make_routed_investigation(
        config.mode, "completed"
    )

    original = deepcopy(investigation)

    with patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=investigation
    ), patch(
        "app.incident_manager.persist_incident_report",
        return_value=persistence
    ) as persist:

        response = process_routed_incident(
            incident, config
        )

    persist.assert_called_once()
    assert investigation == original

    return response


@pytest.mark.parametrize(
    "persistence",
    [None, [], "invalid", 123, {}]
)
def test_final_invalid_response_type(
    routed_incident, routed_config, persistence
):

    response = run_final_response(
        routed_incident, routed_config, persistence
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "field",
    ["backend", "status", "location", "error"]
)
def test_final_missing_response_field(
    routed_incident, routed_config, field
):

    persistence = make_final_persistence("local")
    del persistence[field]

    response = run_final_response(
        routed_incident, routed_config, persistence
    )

    assert_final_unknown(response)


def test_final_extra_response_field(
    routed_incident, routed_config
):

    persistence = make_final_persistence(
        "local", internal_debug="private"
    )

    response = run_final_response(
        routed_incident, routed_config, persistence
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "backend",
    ["local", "unknown", None, 123]
)
def test_final_wrong_backend(
    routed_incident, routed_config, backend
):

    config = replace(routed_config, mode="hybrid")

    response = run_final_response(
        routed_incident,
        config,
        make_final_persistence(backend=backend)
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "status",
    ["uploaded", "skipped", "unknown", None, 123]
)
def test_final_invalid_status(
    routed_incident, routed_config, status
):

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence("local", status=status)
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "location",
    [None, "", "   ", 123, [], {}]
)
def test_final_invalid_saved_location(
    routed_incident, routed_config, location
):

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence("local", location=location)
    )

    assert_final_unknown(response)


def test_final_saved_with_error(
    routed_incident, routed_config
):

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence(
            "local", error={"code": "UnexpectedError"}
        )
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "location",
    [
        "https://example.com/report.json",
        "s3://wrong-bucket/reports/INC-ROUTED-001.json",
        "s3://opspilot-test-reports/reports/WRONG.json",
        "reports/INC-ROUTED-001.json"
    ]
)
def test_final_wrong_cloud_location(
    routed_incident, routed_config, location
):

    config = replace(routed_config, mode="hybrid")

    response = run_final_response(
        routed_incident,
        config,
        make_final_persistence(location=location)
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "location",
    [
        "/tmp/wrong-report.json",
        "reports/WRONG.json",
        "s3://wrong-bucket/report.json"
    ]
)
def test_final_wrong_local_location(
    routed_incident, routed_config, location
):

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence("local", location=location)
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "bucket",
    ["InvalidBucket", ""]
)
def test_final_invalid_cloud_bucket(
    routed_incident, routed_config, bucket
):

    config = replace(
        routed_config,
        mode="hybrid",
        report_bucket=bucket
    )

    response = run_final_response(
        routed_incident,
        config,
        make_final_persistence()
    )

    assert_final_unknown(response)


@pytest.mark.parametrize(
    "error",
    [
        None,
        [],
        "invalid",
        {},
        {"code": None},
        {"code": 123},
        {"code": ""},
        {"code": "   "}
    ]
)
def test_final_invalid_failure_error(
    routed_incident, routed_config, error
):

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence(
            "local",
            status="failed",
            location=None,
            error=error
        )
    )

    assert_final_unknown(response)


def test_final_failure_with_location(
    routed_incident, routed_config
):

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence(
            "local",
            status="failed",
            error={"code": "StorageFailure"}
        )
    )

    assert_final_unknown(response)


def test_final_error_redaction(
    routed_incident, routed_config
):

    error = {
        "code": "AccessDenied",
        "message": "password=DemoPrivate123",
        "recommendation": "token=DemoToken456",
        "retryable": False,
        "category": {"private": "data"},
        "internal_debug": "PrivateDebug789"
    }

    response = run_final_response(
        routed_incident,
        routed_config,
        make_final_persistence(
            "local",
            status="failed",
            location=None,
            error=error
        )
    )

    assert response["persistence_status"] == "failed"

    assert set(response["persistence_error"]) == {
        "code", "message", "recommendation", "retryable"
    }

    for secret in (
        "DemoPrivate123",
        "DemoToken456",
        "PrivateDebug789"
    ):
        assert secret not in str(response)


@pytest.mark.parametrize(
    "exception",
    [RuntimeError, ValueError, TypeError, OSError]
)
def test_final_unexpected_router_exception(
    routed_incident, routed_config, exception
):

    investigation = make_routed_investigation(
        "local", "completed"
    )

    with patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=investigation
    ), patch(
        "app.incident_manager.persist_incident_report",
        side_effect=exception("password=DemoPrivate123")
    ):

        response = process_routed_incident(
            routed_incident, routed_config
        )

    assert_final_unknown(
        response, "UnexpectedPersistenceFailure"
    )

    assert "DemoPrivate123" not in str(response)


@pytest.mark.parametrize(
    "exception",
    [KeyboardInterrupt, SystemExit]
)
def test_final_control_flow(
    routed_incident, routed_config, exception
):

    with patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=make_routed_investigation(
            "local", "completed"
        )
    ), patch(
        "app.incident_manager.persist_incident_report",
        side_effect=exception()
    ):

        with pytest.raises(exception):
            process_routed_incident(
                routed_incident, routed_config
            )


# ===== STORAGE INTEGRATION =====

import json
import io

from datetime import datetime, timezone
from botocore.exceptions import ClientError

from app.s3_storage import (
    retrieve_report_safely,
    list_reports_safely
)


def test_final_local_integration(
    routed_incident, routed_config, tmp_path
):

    investigation = make_routed_investigation(
        "local", "completed"
    )

    original = deepcopy(investigation)

    with patch(
        "app.report_storage.REPORT_DIR", tmp_path
    ), patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=investigation
    ):

        first = process_routed_incident(
            routed_incident, routed_config
        )

        assert first["persistence_status"] == "saved"

        report_path = tmp_path / "INC-ROUTED-001.json"

        assert report_path.is_file()
        assert first["report_path"] == str(report_path)

        initial_bytes = report_path.read_bytes()
        stored = json.loads(initial_bytes)

        assert stored["incident_id"] == routed_incident.incident_id
        assert stored["status"] == "completed"

        second = process_routed_incident(
            routed_incident, routed_config
        )

        assert second["persistence_status"] == "duplicate"
        assert second["report_location"] is None
        assert report_path.read_bytes() == initial_bytes

    assert investigation == original


def test_final_simulated_s3_integration(
    routed_incident, routed_config
):

    config = replace(routed_config, mode="hybrid")

    investigation = make_routed_investigation(
        "hybrid", "completed"
    )

    investigation["ai_investigation"]["recommendations"] = [
        "Remove password=DemoPrivate123"
    ]

    original = deepcopy(investigation)

    objects = {}
    client = Mock()

    def put_object(**request):

        assert request["Bucket"] == config.report_bucket
        assert request["IfNoneMatch"] == "*"
        assert request["ServerSideEncryption"] == "AES256"

        key = request["Key"]

        if key in objects:
            raise ClientError(
                {"Error": {"Code": "PreconditionFailed"}},
                "PutObject"
            )

        objects[key] = request["Body"]

        return {}

    def get_object(**request):

        assert request["Bucket"] == config.report_bucket

        key = request["Key"]

        if key not in objects:
            raise ClientError(
                {"Error": {"Code": "NoSuchKey"}},
                "GetObject"
            )

        body = objects[key]

        return {
            "Body": io.BytesIO(body),
            "ContentLength": len(body)
        }

    def list_objects(**request):

        assert request["Bucket"] == config.report_bucket
        assert request["Prefix"] == "reports/"

        return {
            "Contents": [
                {
                    "Key": key,
                    "Size": len(body),
                    "LastModified": datetime.now(timezone.utc)
                }
                for key, body in objects.items()
            ],
            "IsTruncated": False
        }

    client.put_object.side_effect = put_object
    client.get_object.side_effect = get_object
    client.list_objects_v2.side_effect = list_objects

    empty = list_reports_safely(
        client, config.report_bucket
    )

    assert empty["success"] is True
    assert empty["status"] == "empty"

    with patch(
        "app.incident_manager.investigate_configured_incident",
        return_value=investigation
    ), patch(
        "app.storage_router.save_configured_report"
    ) as local_save:

        first = process_routed_incident(
            routed_incident,
            config,
            s3_client=client
        )

        assert first["persistence_status"] == "saved"
        assert first["report_path"] is None
        assert first["report_location"] == expected_routed_location(
            "hybrid"
        )

        key = "reports/INC-ROUTED-001.json"
        initial_bytes = objects[key]

        assert b"DemoPrivate123" not in initial_bytes

        second = process_routed_incident(
            routed_incident,
            config,
            s3_client=client
        )

        assert second["persistence_status"] == "duplicate"
        assert objects[key] == initial_bytes

        local_save.assert_not_called()

    client.get_object.assert_not_called()

    listing = list_reports_safely(
        client, config.report_bucket
    )

    assert listing["success"] is True
    assert listing["data"]["report_count"] == 1
    assert listing["data"]["complete"] is True

    client.get_object.assert_not_called()

    retrieved = retrieve_report_safely(
        client,
        config.report_bucket,
        routed_incident.incident_id
    )

    assert retrieved["success"] is True
    assert retrieved["status"] == "retrieved"
    assert "DemoPrivate123" not in str(retrieved)

    missing = retrieve_report_safely(
        client,
        config.report_bucket,
        "INC-MISSING-001"
    )

    assert missing["success"] is False
    assert missing["status"] == "not_found"

    assert investigation == original
    assert len(objects) == 1
    assert client.put_object.call_count == 2
    assert client.get_object.call_count == 2
    assert client.list_objects_v2.call_count == 2
