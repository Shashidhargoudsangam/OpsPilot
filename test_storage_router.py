"""Permanent storage router tests."""

from pathlib import Path
from unittest.mock import patch

import pytest

from app.storage_router import persist_local_report


@pytest.fixture
def router_result():

    return {
        "incident_id": "INC-ROUTER-001",
        "service": "payment",
        "severity": "high",
        "mode": "local",
        "source": "local_logs",
        "collection_status": "completed",
        "collection_complete": True,
        "evidence_count": 1,
        "status": "completed",
        "ai_investigation": {
            "root_cause_hypothesis": (
                "Possible database failure."
            ),
            "supporting_evidence": [
                "ERROR Payment database failed"
            ],
            "recommendations": [
                "Check database connectivity."
            ],
            "confidence": "medium",
            "uncertainty": "Further verification required."
        },
        "error": None
    }


@pytest.mark.parametrize(
    "status",
    [
        "completed",
        "insufficient_evidence",
        "incomplete"
    ]
)
def test_local_storage_success(
    router_result,
    status
):

    router_result["status"] = status

    expected_path = Path(
        "reports/INC-ROUTER-001.json"
    )

    with patch(
        "app.storage_router.save_configured_report",
        return_value=expected_path
    ) as save:

        response = persist_local_report(
            router_result
        )

    save.assert_called_once_with(router_result)

    assert response == {
        "backend": "local",
        "status": "saved",
        "location": str(expected_path),
        "error": None
    }


@pytest.mark.parametrize(
    "exception,status,code",
    [
        (
            FileExistsError,
            "duplicate",
            "DuplicateReport"
        ),
        (
            ValueError,
            "rejected",
            "ReportValidationFailed"
        ),
        (
            PermissionError,
            "failed",
            "ReportStorageFailed"
        ),
        (
            OSError,
            "failed",
            "ReportStorageFailed"
        ),
        (
            RuntimeError,
            "outcome_unknown",
            "UnexpectedLocalStorageFailure"
        ),
        (
            TypeError,
            "outcome_unknown",
            "UnexpectedLocalStorageFailure"
        ),
        (
            KeyError,
            "outcome_unknown",
            "UnexpectedLocalStorageFailure"
        ),
        (
            AttributeError,
            "outcome_unknown",
            "UnexpectedLocalStorageFailure"
        ),
        (
            TimeoutError,
            "failed",
            "ReportStorageFailed"
        )
    ]
)
def test_local_storage_failure(
    router_result,
    exception,
    status,
    code
):

    private_message = "password=DemoPrivate123"

    with patch(
        "app.storage_router.save_configured_report",
        side_effect=exception(private_message)
    ) as save:

        response = persist_local_report(
            router_result
        )

    save.assert_called_once_with(router_result)

    assert response["backend"] == "local"
    assert response["status"] == status
    assert response["location"] is None
    assert response["error"]["code"] == code

    assert isinstance(
        response["error"]["message"],
        str
    )

    assert "DemoPrivate123" not in str(response)


@pytest.mark.parametrize(
    "exception",
    [KeyboardInterrupt, SystemExit]
)
def test_local_storage_control_flow(
    router_result,
    exception
):

    with patch(
        "app.storage_router.save_configured_report",
        side_effect=exception()
    ):

        with pytest.raises(exception):

            persist_local_report(router_result)


def test_local_storage_invalid_path_conversion(
    router_result
):

    class InvalidPath:

        def __str__(self):

            raise RuntimeError(
                "password=DemoPrivate123"
            )

    with patch(
        "app.storage_router.save_configured_report",
        return_value=InvalidPath()
    ):

        response = persist_local_report(
            router_result
        )

    assert response["backend"] == "local"
    assert response["status"] == "outcome_unknown"
    assert response["location"] is None

    assert response["error"]["code"] == (
        "UnexpectedLocalStorageFailure"
    )

    assert "DemoPrivate123" not in str(response)


from unittest.mock import Mock
from app.config import AppConfig
from app.storage_router import persist_cloud_report


@pytest.fixture
def cloud_router_config():

    return AppConfig(
        mode="hybrid",
        aws_region="ap-southeast-2",
        log_group="/opspilot/payment-service",
        report_bucket="opspilot-test-reports",
        routing_mode="legacy",
        log_lookback_minutes=60,
        max_log_events=100
    )


@pytest.fixture
def cloud_router_result(router_result):

    router_result["mode"] = "hybrid"
    router_result["source"] = "cloudwatch"

    return router_result


def test_cloud_router_success(
    cloud_router_config,
    cloud_router_result
):

    client = Mock()

    uri = (
        "s3://opspilot-test-reports/"
        "reports/INC-ROUTER-001.json"
    )

    upload = {
        "success": True,
        "status": "uploaded",
        "data": {"uri": uri},
        "error": None
    }

    with patch(
        "app.storage_router.upload_report_safely",
        return_value=upload
    ) as save:

        response = persist_cloud_report(
            cloud_router_result,
            cloud_router_config,
            s3_client=client
        )

    save.assert_called_once_with(
        client,
        cloud_router_config.report_bucket,
        cloud_router_result
    )

    assert response == {
        "backend": "s3",
        "status": "saved",
        "location": uri,
        "error": None
    }


def test_cloud_router_missing_client(
    cloud_router_config,
    cloud_router_result
):

    with patch(
        "app.storage_router.upload_report_safely"
    ) as save:

        response = persist_cloud_report(
            cloud_router_result,
            cloud_router_config
        )

    save.assert_not_called()

    assert response["backend"] == "s3"
    assert response["status"] == "rejected"
    assert response["location"] is None
    assert response["error"]["code"] == (
        "S3ClientRequired"
    )


@pytest.mark.parametrize(
    "status,code,retryable",
    [
        ("duplicate", "DuplicateReport", False),
        ("rejected", "InvalidStorageInput", False),
        ("failed", "AccessDenied", False),
        ("failed", "CredentialsUnavailable", False),
        ("failed", "RequestThrottled", True),
        ("outcome_unknown", "NetworkFailure", True),
        ("outcome_unknown", "ConcurrentWriteConflict", True),
        ("outcome_unknown", "TemporaryServiceFailure", True)
    ]
)
def test_cloud_router_failure_status(
    cloud_router_config,
    cloud_router_result,
    status,
    code,
    retryable
):

    client = Mock()

    upload = {
        "success": False,
        "status": status,
        "data": None,
        "error": {
            "code": code,
            "message": "Storage request unsuccessful.",
            "retryable": retryable
        }
    }

    with patch(
        "app.storage_router.upload_report_safely",
        return_value=upload
    ) as save:

        response = persist_cloud_report(
            cloud_router_result,
            cloud_router_config,
            s3_client=client
        )

    save.assert_called_once()

    assert response["backend"] == "s3"
    assert response["status"] == status
    assert response["location"] is None
    assert response["error"]["code"] == code
    assert response["error"]["retryable"] is retryable


def test_cloud_router_error_redaction(
    cloud_router_config,
    cloud_router_result
):

    upload = {
        "success": False,
        "status": "failed",
        "data": None,
        "error": {
            "code": "AccessDenied",
            "category": "authorization",
            "message": "password=DemoPrivate123",
            "recommendation": "token=DemoToken456",
            "retryable": False,
            "internal_debug": "PrivateDebug789",
            "raw_response": {"private": "data"}
        }
    }

    with patch(
        "app.storage_router.upload_report_safely",
        return_value=upload
    ):

        response = persist_cloud_report(
            cloud_router_result,
            cloud_router_config,
            s3_client=Mock()
        )

    assert response["status"] == "failed"

    assert set(response["error"]) == {
        "code",
        "category",
        "message",
        "recommendation",
        "retryable"
    }

    for secret in [
        "DemoPrivate123",
        "DemoToken456",
        "PrivateDebug789"
    ]:
        assert secret not in str(response)


@pytest.mark.parametrize(
    "exception",
    [RuntimeError, TypeError, ValueError, OSError]
)
def test_cloud_router_unexpected_exception(
    cloud_router_config,
    cloud_router_result,
    exception
):

    with patch(
        "app.storage_router.upload_report_safely",
        side_effect=exception("password=DemoPrivate123")
    ):

        response = persist_cloud_report(
            cloud_router_result,
            cloud_router_config,
            s3_client=Mock()
        )

    assert response["backend"] == "s3"
    assert response["status"] == "outcome_unknown"
    assert response["location"] is None

    assert response["error"]["code"] == (
        "InvalidStorageResponse"
    )

    assert "DemoPrivate123" not in str(response)


@pytest.mark.parametrize(
    "exception",
    [KeyboardInterrupt, SystemExit]
)
def test_cloud_router_control_flow(
    cloud_router_config,
    cloud_router_result,
    exception
):

    with patch(
        "app.storage_router.upload_report_safely",
        side_effect=exception()
    ):

        with pytest.raises(exception):

            persist_cloud_report(
                cloud_router_result,
                cloud_router_config,
                s3_client=Mock()
            )


ROUTER_EXPECTED_URI = (
    "s3://opspilot-test-reports/"
    "reports/INC-ROUTER-001.json"
)


def make_router_upload(**changes):

    response = {
        "success": True,
        "status": "uploaded",
        "data": {"uri": ROUTER_EXPECTED_URI},
        "error": None
    }

    response.update(changes)

    return response


def assert_unknown_cloud_response(response):

    assert response == {
        "backend": "s3",
        "status": "outcome_unknown",
        "location": None,
        "error": {
            "code": "InvalidStorageResponse",
            "message": (
                "Cloud report persistence could not be verified."
            )
        }
    }


def check_malformed_cloud_response(
    upload,
    config,
    result
):

    client = Mock()

    with patch(
        "app.storage_router.upload_report_safely",
        return_value=upload
    ) as save, patch(
        "app.storage_router.save_configured_report"
    ) as local_save:

        response = persist_cloud_report(
            result,
            config,
            s3_client=client
        )

    save.assert_called_once_with(
        client,
        config.report_bucket,
        result
    )

    local_save.assert_not_called()

    assert_unknown_cloud_response(response)


@pytest.mark.parametrize(
    "upload",
    [None, [], "invalid", 123, {}]
)
def test_cloud_malformed_response_type(
    cloud_router_config,
    cloud_router_result,
    upload
):

    check_malformed_cloud_response(
        upload,
        cloud_router_config,
        cloud_router_result
    )


@pytest.mark.parametrize(
    "success",
    [None, 0, 1, "true", "false"]
)
def test_cloud_malformed_success_flag(
    cloud_router_config,
    cloud_router_result,
    success
):

    check_malformed_cloud_response(
        make_router_upload(success=success),
        cloud_router_config,
        cloud_router_result
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "saved"},
        {"status": None},
        {"error": {"code": "UnexpectedError"}},
        {"data": None},
        {"data": []},
        {"data": "invalid"},
        {"data": {}}
    ]
)
def test_cloud_malformed_success_response(
    cloud_router_config,
    cloud_router_result,
    changes
):

    check_malformed_cloud_response(
        make_router_upload(**changes),
        cloud_router_config,
        cloud_router_result
    )


@pytest.mark.parametrize(
    "uri",
    [
        None,
        "",
        "https://example.com/report.json",
        "s3://wrong-bucket/reports/INC-ROUTER-001.json",
        "s3://opspilot-test-reports/reports/WRONG-ID.json"
    ]
)
def test_cloud_malformed_uri(
    cloud_router_config,
    cloud_router_result,
    uri
):

    check_malformed_cloud_response(
        make_router_upload(data={"uri": uri}),
        cloud_router_config,
        cloud_router_result
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "unknown"},
        {"status": "uploaded"},
        {"data": {"uri": ROUTER_EXPECTED_URI}},
        {"error": None},
        {"error": []},
        {"error": {}},
        {"error": {"code": 123}},
        {"error": {"code": "   "}}
    ]
)
def test_cloud_malformed_failure_response(
    cloud_router_config,
    cloud_router_result,
    changes
):

    upload = {
        "success": False,
        "status": "failed",
        "data": None,
        "error": {"code": "AccessDenied"}
    }

    upload.update(changes)

    check_malformed_cloud_response(
        upload,
        cloud_router_config,
        cloud_router_result
    )


@pytest.mark.parametrize(
    "bucket,incident_id",
    [
        ("InvalidBucket", "INC-ROUTER-001"),
        ("", "INC-ROUTER-001"),
        ("opspilot-test-reports", "../unsafe"),
        ("opspilot-test-reports", None)
    ]
)
def test_cloud_malformed_expected_location(
    cloud_router_config,
    cloud_router_result,
    bucket,
    incident_id
):

    from dataclasses import replace

    config = replace(
        cloud_router_config,
        report_bucket=bucket
    )

    cloud_router_result["incident_id"] = incident_id

    check_malformed_cloud_response(
        make_router_upload(),
        config,
        cloud_router_result
    )


from dataclasses import replace
from app.storage_router import persist_incident_report


@pytest.fixture
def local_router_config(cloud_router_config):

    return replace(
        cloud_router_config,
        mode="local"
    )


@pytest.mark.parametrize(
    "status",
    ["completed", "insufficient_evidence", "incomplete"]
)
def test_routing_local(
    local_router_config,
    router_result,
    status
):

    router_result["status"] = status

    expected = {
        "backend": "local",
        "status": "saved",
        "location": "reports/INC-ROUTER-001.json",
        "error": None
    }

    with patch(
        "app.storage_router.persist_local_report",
        return_value=expected
    ) as local, patch(
        "app.storage_router.persist_cloud_report"
    ) as cloud:

        response = persist_incident_report(
            router_result,
            local_router_config,
            s3_client=Mock()
        )

    local.assert_called_once_with(router_result)
    cloud.assert_not_called()

    assert response == expected


@pytest.mark.parametrize(
    "status",
    ["completed", "insufficient_evidence", "incomplete"]
)
def test_routing_hybrid(
    cloud_router_config,
    cloud_router_result,
    status
):

    cloud_router_result["status"] = status

    client = Mock()

    expected = {
        "backend": "s3",
        "status": "saved",
        "location": ROUTER_EXPECTED_URI,
        "error": None
    }

    with patch(
        "app.storage_router.persist_cloud_report",
        return_value=expected
    ) as cloud, patch(
        "app.storage_router.persist_local_report"
    ) as local:

        response = persist_incident_report(
            cloud_router_result,
            cloud_router_config,
            s3_client=client
        )

    cloud.assert_called_once_with(
        cloud_router_result,
        cloud_router_config,
        s3_client=client
    )

    local.assert_not_called()

    assert response == expected


@pytest.mark.parametrize(
    "mode,backend",
    [("local", "local"), ("hybrid", "s3")]
)
def test_routing_failed_investigation(
    cloud_router_config,
    router_result,
    mode,
    backend
):

    config = replace(
        cloud_router_config,
        mode=mode
    )

    router_result["mode"] = mode
    router_result["status"] = "failed"

    with patch(
        "app.storage_router.persist_local_report"
    ) as local, patch(
        "app.storage_router.persist_cloud_report"
    ) as cloud:

        response = persist_incident_report(
            router_result,
            config,
            s3_client=Mock()
        )

    local.assert_not_called()
    cloud.assert_not_called()

    assert response == {
        "backend": backend,
        "status": "skipped",
        "location": None,
        "error": None
    }


def assert_routing_rejected(result, config, message):

    with patch(
        "app.storage_router.persist_local_report"
    ) as local, patch(
        "app.storage_router.persist_cloud_report"
    ) as cloud:

        with pytest.raises(ValueError, match=message):

            persist_incident_report(
                result,
                config,
                s3_client=Mock()
            )

    local.assert_not_called()
    cloud.assert_not_called()


@pytest.mark.parametrize(
    "config",
    [None, {}, "local", 123]
)
def test_routing_invalid_configuration(
    router_result,
    config
):

    assert_routing_rejected(
        router_result,
        config,
        "Invalid application configuration"
    )


@pytest.mark.parametrize(
    "result",
    [None, [], "invalid", 123]
)
def test_routing_invalid_result(
    local_router_config,
    result
):

    assert_routing_rejected(
        result,
        local_router_config,
        "Invalid investigation result"
    )


@pytest.mark.parametrize(
    "mode",
    ["cloud", "", "unsupported"]
)
def test_routing_unsupported_mode(
    local_router_config,
    router_result,
    mode
):

    config = replace(
        local_router_config,
        mode=mode
    )

    assert_routing_rejected(
        router_result,
        config,
        "Unsupported storage mode"
    )


@pytest.mark.parametrize(
    "config_mode,result_mode",
    [
        ("local", "hybrid"),
        ("hybrid", "local"),
        ("local", None),
        ("hybrid", "unsupported")
    ]
)
def test_routing_mode_mismatch(
    cloud_router_config,
    router_result,
    config_mode,
    result_mode
):

    config = replace(
        cloud_router_config,
        mode=config_mode
    )

    router_result["mode"] = result_mode

    assert_routing_rejected(
        router_result,
        config,
        "Investigation mode mismatch"
    )
