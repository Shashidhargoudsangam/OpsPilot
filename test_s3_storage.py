"""Permanent automated tests for OpsPilot S3 storage."""

from unittest.mock import patch

import pytest

from app.s3_storage import (
    validate_bucket_name,
    build_report_key,
    create_s3_client
)


@pytest.mark.parametrize(
    "bucket",
    [
        "abc",
        "123",
        "opspilot-reports",
        "opspilot-example-report-bucket",
        "a" * 63
    ]
)
def test_valid_bucket_names(bucket):

    assert validate_bucket_name(bucket) == bucket


@pytest.mark.parametrize(
    "bucket",
    [
        "",
        "ab",
        "a" * 64,
        "Uppercase",
        "bucket_name",
        "bucket.name",
        "-bucket",
        "bucket-",
        "bucket name",
        None,
        123,
        True
    ]
)
def test_invalid_bucket_names(bucket):

    with pytest.raises(ValueError):
        validate_bucket_name(bucket)


@pytest.mark.parametrize(
    "bucket",
    [
        "xn--example",
        "sthree-example",
        "amzn-s3-demo-example",
        "example-s3alias",
        "example--ol-s3",
        "example--x-s3",
        "example--table-s3"
    ]
)
def test_reserved_bucket_names(bucket):

    with pytest.raises(ValueError):
        validate_bucket_name(bucket)


@pytest.mark.parametrize(
    "incident_id",
    [
        "INC-001",
        "incident_2026",
        "A",
        "A" * 128
    ]
)
def test_valid_report_keys(incident_id):

    assert build_report_key(incident_id) == (
        f"reports/{incident_id}.json"
    )


@pytest.mark.parametrize(
    "incident_id",
    [
        "",
        "../outside",
        "/absolute",
        "folder/report",
        "report.json",
        "report name",
        "_report",
        "A" * 129,
        None,
        123
    ]
)
def test_invalid_report_keys(incident_id):

    with pytest.raises(ValueError):
        build_report_key(incident_id)


@pytest.mark.parametrize(
    "region,profile,expected_region,expected_profile",
    [
        (
            "ap-southeast-2",
            None,
            "ap-southeast-2",
            None
        ),
        (
            "ap-southeast-2",
            "opspilot",
            "ap-southeast-2",
            "opspilot"
        ),
        (
            " ap-southeast-2 ",
            " opspilot ",
            "ap-southeast-2",
            "opspilot"
        )
    ]
)
def test_s3_client_configuration(
    region,
    profile,
    expected_region,
    expected_profile
):

    with patch(
        "app.s3_storage.boto3.Session"
    ) as session:

        client = create_s3_client(
            region,
            profile_name=profile
        )

        session.assert_called_once_with(
            profile_name=expected_profile
        )

        factory = session.return_value.client

        factory.assert_called_once()

        args, kwargs = factory.call_args

        assert args == ("s3",)

        assert kwargs["region_name"] == expected_region

        config = kwargs["config"]

        assert config.connect_timeout == 5
        assert config.read_timeout == 10
        assert config.signature_version == "s3v4"

        assert config.retries == {
            "mode": "standard",
            "total_max_attempts": 3
        }

        assert client is factory.return_value


@pytest.mark.parametrize(
    "region",
    ["", "   ", None, 123, True]
)
def test_invalid_region_prevents_client_creation(region):

    with patch(
        "app.s3_storage.boto3.Session"
    ) as session:

        with pytest.raises(ValueError):
            create_s3_client(region)

        session.assert_not_called()


@pytest.mark.parametrize(
    "profile",
    ["", "   ", 123, True, []]
)
def test_invalid_profile_prevents_client_creation(profile):

    with patch(
        "app.s3_storage.boto3.Session"
    ) as session:

        with pytest.raises(ValueError):

            create_s3_client(
                "ap-southeast-2",
                profile_name=profile
            )

        session.assert_not_called()


from copy import deepcopy
from unittest.mock import Mock
from datetime import datetime
import json

from botocore.exceptions import ClientError

from app.s3_storage import (
    upload_configured_report,
    MAX_REPORT_BYTES
)


S3_TEST_BUCKET = "opspilot-test-reports"


@pytest.fixture
def configured_result():

    return {
        "incident_id": "INC-S3-001",
        "service": "payment",
        "severity": "high",
        "mode": "hybrid",
        "source": "cloudwatch",
        "collection_status": "completed",
        "collection_complete": True,
        "evidence_count": 1,
        "status": "completed",
        "ai_investigation": {
            "root_cause_hypothesis": "Database failure.",
            "supporting_evidence": [
                "ERROR Payment database failed."
            ],
            "recommendations": [
                "Check database connectivity."
            ],
            "confidence": "medium",
            "uncertainty": "Further verification required."
        },
        "error": None
    }


def test_upload_request_parameters(configured_result):

    client = Mock()

    upload_configured_report(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    client.put_object.assert_called_once()

    kwargs = client.put_object.call_args.kwargs

    assert kwargs["Bucket"] == S3_TEST_BUCKET
    assert kwargs["Key"] == "reports/INC-S3-001.json"
    assert kwargs["IfNoneMatch"] == "*"
    assert kwargs["ServerSideEncryption"] == "AES256"
    assert kwargs["ContentType"] == "application/json"
    assert isinstance(kwargs["Body"], bytes)


def test_upload_response_metadata(configured_result):

    client = Mock()

    response = upload_configured_report(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    body = client.put_object.call_args.kwargs["Body"]

    assert response == {
        "bucket": S3_TEST_BUCKET,
        "key": "reports/INC-S3-001.json",
        "uri": (
            f"s3://{S3_TEST_BUCKET}"
            "/reports/INC-S3-001.json"
        ),
        "size_bytes": len(body),
        "status": "uploaded"
    }


def test_uploaded_report_json(configured_result):

    client = Mock()

    upload_configured_report(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    body = client.put_object.call_args.kwargs["Body"]

    report = json.loads(body)

    assert report["incident_id"] == "INC-S3-001"
    assert report["mode"] == "hybrid"
    assert report["source"] == "cloudwatch"
    assert report["status"] == "completed"
    assert report["collection_complete"] is True
    assert report["evidence_count"] == 1

    timestamp = datetime.fromisoformat(
        report["created_at"]
    )

    assert timestamp.utcoffset().total_seconds() == 0


def test_upload_preserves_original_input(configured_result):

    original = deepcopy(configured_result)

    upload_configured_report(
        Mock(),
        S3_TEST_BUCKET,
        configured_result
    )

    assert configured_result == original


def test_upload_redacts_credentials(configured_result):

    configured_result["ai_investigation"][
        "supporting_evidence"
    ] = [
        "ERROR password=DemoSecret123"
    ]

    client = Mock()

    upload_configured_report(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    body = client.put_object.call_args.kwargs["Body"]

    assert b"DemoSecret123" not in body
    assert b"[REDACTED]" in body


@pytest.mark.parametrize(
    "bucket",
    [None, "", "InvalidBucket", "bucket.name"]
)
def test_upload_invalid_bucket(bucket, configured_result):

    client = Mock()

    with pytest.raises(ValueError):
        upload_configured_report(
            client, bucket, configured_result
        )

    client.put_object.assert_not_called()


@pytest.mark.parametrize(
    "incident_id",
    ["../outside", "folder/report", "", None]
)
def test_upload_invalid_identifier(
    incident_id, configured_result
):

    configured_result["incident_id"] = incident_id

    client = Mock()

    with pytest.raises(ValueError):
        upload_configured_report(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    client.put_object.assert_not_called()


@pytest.mark.parametrize(
    "result",
    [None, [], {}, "invalid"]
)
def test_upload_invalid_result(result):

    client = Mock()

    with pytest.raises(ValueError):
        upload_configured_report(
            client, S3_TEST_BUCKET, result
        )

    client.put_object.assert_not_called()


def test_upload_failed_investigation(configured_result):

    configured_result["status"] = "failed"
    configured_result["error"] = {
        "code": "InvestigationFailed"
    }

    client = Mock()

    with pytest.raises(ValueError):
        upload_configured_report(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    client.put_object.assert_not_called()


def test_upload_oversized_report(configured_result):

    configured_result["ai_investigation"][
        "recommendations"
    ] = ["A" * MAX_REPORT_BYTES]

    client = Mock()

    with pytest.raises(ValueError):
        upload_configured_report(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    client.put_object.assert_not_called()


def test_upload_duplicate_protection(configured_result):

    client = Mock()

    client.put_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "PreconditionFailed",
                "Message": "Object already exists."
            },
            "ResponseMetadata": {
                "HTTPStatusCode": 412
            }
        },
        "PutObject"
    )

    with pytest.raises(ClientError) as error:

        upload_configured_report(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    assert error.value.response["Error"]["Code"] == (
        "PreconditionFailed"
    )

    client.put_object.assert_called_once()

    assert client.put_object.call_args.kwargs[
        "IfNoneMatch"
    ] == "*"


@pytest.mark.parametrize(
    "status",
    ["insufficient_evidence", "incomplete"]
)
def test_upload_preserves_investigation_status(
    status, configured_result
):

    configured_result["status"] = status
    configured_result["evidence_count"] = 0

    analysis = configured_result["ai_investigation"]

    analysis["supporting_evidence"] = []
    analysis["confidence"] = "low"

    if status == "incomplete":

        configured_result["collection_status"] = (
            "incomplete"
        )

        configured_result["collection_complete"] = False

        analysis["uncertainty"] = (
            "Evidence collection was incomplete."
        )

    else:
        configured_result["collection_status"] = "empty"

    client = Mock()

    upload_configured_report(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    report = json.loads(
        client.put_object.call_args.kwargs["Body"]
    )

    assert report["status"] == status
    assert report["evidence_count"] == 0
    assert report["ai_investigation"]["confidence"] == "low"


from botocore.exceptions import (
    NoCredentialsError,
    PartialCredentialsError,
    ProfileNotFound,
    EndpointConnectionError,
    ConnectTimeoutError,
    ReadTimeoutError,
    ConnectionClosedError
)

from app.s3_storage import (
    classify_s3_error,
    upload_report_safely
)


AWS_ERROR_GROUPS = [
    (
        ["PreconditionFailed", "412"],
        "duplicate",
        "DuplicateReport",
        False,
        "duplicate"
    ),
    (
        ["ConditionalRequestConflict", "409"],
        "conflict",
        "ConcurrentWriteConflict",
        True,
        "outcome_unknown"
    ),
    (
        ["AccessDenied", "403"],
        "authorization",
        "AccessDenied",
        False,
        "failed"
    ),
    (
        ["NoSuchBucket"],
        "configuration",
        "BucketNotFound",
        False,
        "failed"
    ),
    (
        ["NoSuchKey", "NotFound", "404"],
        "not_found",
        "ReportNotFound",
        False,
        "failed"
    ),
    (
        [
            "ExpiredToken",
            "InvalidToken",
            "InvalidAccessKeyId",
            "SignatureDoesNotMatch",
            "TokenRefreshRequired"
        ],
        "authentication",
        "AuthenticationFailed",
        False,
        "failed"
    ),
    (
        [
            "SlowDown",
            "Throttling",
            "ThrottlingException",
            "TooManyRequestsException",
            "429"
        ],
        "throttling",
        "RequestThrottled",
        True,
        "failed"
    ),
    (
        [
            "ServiceUnavailable",
            "InternalError",
            "RequestTimeout",
            "500",
            "503"
        ],
        "service",
        "TemporaryServiceFailure",
        True,
        "outcome_unknown"
    ),
    (
        ["UnknownAWSCode"],
        "service",
        "S3RequestFailed",
        False,
        "outcome_unknown"
    )
]


AWS_ERROR_CASES = [
    (aws_code, category, code, retryable, status)
    for codes, category, code, retryable, status
    in AWS_ERROR_GROUPS
    for aws_code in codes
]


def make_s3_error(code):

    return ClientError(
        {
            "Error": {
                "Code": code,
                "Message": "Private DemoSecret123"
            }
        },
        "PutObject"
    )


def assert_safe_error(
    error, category, code, retryable
):

    assert set(error) == {
        "category",
        "code",
        "message",
        "recommendation",
        "retryable"
    }

    assert error["category"] == category
    assert error["code"] == code
    assert error["retryable"] is retryable

    assert isinstance(error["message"], str)
    assert error["message"].strip()

    assert isinstance(error["recommendation"], str)
    assert error["recommendation"].strip()

    assert "DemoSecret123" not in json.dumps(error)


@pytest.mark.parametrize(
    "aws_code,category,code,retryable,status",
    AWS_ERROR_CASES
)
def test_classify_aws_error(
    aws_code, category, code, retryable, status
):

    error = classify_s3_error(
        make_s3_error(aws_code)
    )

    assert_safe_error(
        error, category, code, retryable
    )


SDK_ERROR_CASES = [
    (
        NoCredentialsError(),
        "authentication",
        "CredentialsUnavailable",
        False,
        "failed"
    ),
    (
        PartialCredentialsError(
            provider="test",
            cred_var="DemoSecret123"
        ),
        "authentication",
        "CredentialsUnavailable",
        False,
        "failed"
    ),
    (
        ProfileNotFound(
            profile="DemoSecret123"
        ),
        "authentication",
        "CredentialsUnavailable",
        False,
        "failed"
    ),
    (
        EndpointConnectionError(
            endpoint_url="https://example.invalid"
        ),
        "network",
        "NetworkFailure",
        True,
        "outcome_unknown"
    ),
    (
        ConnectTimeoutError(
            endpoint_url="https://example.invalid"
        ),
        "network",
        "NetworkFailure",
        True,
        "outcome_unknown"
    ),
    (
        ReadTimeoutError(
            endpoint_url="https://example.invalid"
        ),
        "network",
        "NetworkFailure",
        True,
        "outcome_unknown"
    ),
    (
        ConnectionClosedError(
            endpoint_url="https://example.invalid"
        ),
        "network",
        "NetworkFailure",
        True,
        "outcome_unknown"
    ),
    (
        ValueError("Private DemoSecret123"),
        "validation",
        "InvalidStorageInput",
        False,
        "rejected"
    ),
    (
        RuntimeError("Private DemoSecret123"),
        "unexpected",
        "UnexpectedStorageFailure",
        False,
        "outcome_unknown"
    )
]


@pytest.mark.parametrize(
    "exception,category,code,retryable,status",
    SDK_ERROR_CASES
)
def test_classify_sdk_error(
    exception, category, code, retryable, status
):

    error = classify_s3_error(exception)

    assert_safe_error(
        error, category, code, retryable
    )


@pytest.mark.parametrize(
    "aws_code,category,code,retryable,status",
    AWS_ERROR_CASES
)
def test_safe_upload_aws_failure(
    aws_code,
    category,
    code,
    retryable,
    status,
    configured_result
):

    client = Mock()

    client.put_object.side_effect = (
        make_s3_error(aws_code)
    )

    response = upload_report_safely(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    assert response["success"] is False
    assert response["status"] == status
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        category,
        code,
        retryable
    )

    client.put_object.assert_called_once()


@pytest.mark.parametrize(
    "exception,category,code,retryable,status",
    SDK_ERROR_CASES
)
def test_safe_upload_sdk_failure(
    exception,
    category,
    code,
    retryable,
    status,
    configured_result
):

    client = Mock()

    with patch(
        "app.s3_storage.upload_configured_report",
        side_effect=exception
    ) as upload:

        response = upload_report_safely(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

        upload.assert_called_once_with(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    assert response["success"] is False
    assert response["status"] == status
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        category,
        code,
        retryable
    )

    assert not client.mock_calls


def test_safe_upload_success(configured_result):

    client = Mock()

    response = upload_report_safely(
        client,
        S3_TEST_BUCKET,
        configured_result
    )

    assert set(response) == {
        "success", "status", "data", "error"
    }

    assert response["success"] is True
    assert response["status"] == "uploaded"
    assert response["error"] is None

    assert response["data"]["uri"] == (
        f"s3://{S3_TEST_BUCKET}"
        "/reports/INC-S3-001.json"
    )

    client.put_object.assert_called_once()


@pytest.mark.parametrize(
    "bucket",
    [None, "", "InvalidBucket", "bucket.name"]
)
def test_safe_upload_invalid_input(
    bucket, configured_result
):

    client = Mock()

    response = upload_report_safely(
        client,
        bucket,
        configured_result
    )

    assert response["success"] is False
    assert response["status"] == "rejected"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "validation",
        "InvalidStorageInput",
        False
    )

    client.put_object.assert_not_called()


def test_safe_upload_classifier_fallback(
    configured_result
):

    client = Mock()

    client.put_object.side_effect = RuntimeError(
        "Private DemoSecret123"
    )

    fallback = classify_s3_error(
        RuntimeError("Storage classification failed.")
    )

    with patch(
        "app.s3_storage.classify_s3_error",
        side_effect=[
            RuntimeError("Private DemoSecret123"),
            fallback
        ]
    ) as classifier:

        response = upload_report_safely(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    assert classifier.call_count == 2
    assert response["success"] is False
    assert response["status"] == "outcome_unknown"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "unexpected",
        "UnexpectedStorageFailure",
        False
    )

    client.put_object.assert_called_once()


@pytest.mark.parametrize(
    "exception",
    [KeyboardInterrupt, SystemExit]
)
def test_safe_upload_control_flow_exceptions(
    exception, configured_result
):

    client = Mock()

    client.put_object.side_effect = exception

    with pytest.raises(exception):

        upload_report_safely(
            client,
            S3_TEST_BUCKET,
            configured_result
        )

    client.put_object.assert_called_once()


from app.report_storage import build_configured_report

from app.s3_storage import (
    retrieve_configured_report,
    retrieve_report_safely
)


@pytest.fixture
def stored_report(configured_result):

    return build_configured_report(
        configured_result
    )


def make_retrieval_client(body, length=None):

    stream = Mock()
    stream.read.return_value = body

    client = Mock()

    client.get_object.return_value = {
        "Body": stream,
        "ContentLength": (
            len(body) if length is None else length
        )
    }

    return client, stream


def test_retrieve_valid_report(stored_report):

    body = json.dumps(stored_report).encode("utf-8")

    client, stream = make_retrieval_client(body)

    result = retrieve_configured_report(
        client,
        S3_TEST_BUCKET,
        "INC-S3-001"
    )

    assert result == stored_report

    client.get_object.assert_called_once_with(
        Bucket=S3_TEST_BUCKET,
        Key="reports/INC-S3-001.json"
    )

    stream.read.assert_called_once_with(
        MAX_REPORT_BYTES + 1
    )

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "bucket",
    [None, "", "InvalidBucket", "bucket.name"]
)
def test_retrieve_invalid_bucket(bucket):

    client = Mock()

    with pytest.raises(ValueError):
        retrieve_configured_report(
            client, bucket, "INC-S3-001"
        )

    client.get_object.assert_not_called()


@pytest.mark.parametrize(
    "incident_id",
    [
        "",
        "../outside",
        "folder/report",
        None,
        "AKIAABCDEFGHIJKLMNOP"
    ]
)
def test_retrieve_unsafe_identifier(incident_id):

    client = Mock()

    with pytest.raises(ValueError):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            incident_id
        )

    client.get_object.assert_not_called()


def test_retrieve_missing_client():

    with pytest.raises(
        ValueError,
        match="S3 client is required"
    ):
        retrieve_configured_report(
            None,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )


@pytest.mark.parametrize(
    "response",
    [None, [], "invalid", 123]
)
def test_retrieve_invalid_response(response):

    client = Mock()

    client.get_object.return_value = response

    with pytest.raises(
        ValueError,
        match="Invalid S3 response"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )


@pytest.mark.parametrize(
    "response",
    [{}, {"Body": None}]
)
def test_retrieve_missing_body(response):

    client = Mock()

    client.get_object.return_value = response

    with pytest.raises(
        ValueError,
        match="Report body is missing"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )


@pytest.mark.parametrize(
    "length",
    [
        None,
        True,
        0,
        -1,
        "100",
        1.5,
        MAX_REPORT_BYTES + 1
    ]
)
def test_retrieve_invalid_content_length(length):

    client, stream = make_retrieval_client(b"{}")

    client.get_object.return_value[
        "ContentLength"
    ] = length

    with pytest.raises(
        ValueError,
        match="Invalid report size"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.read.assert_not_called()
    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "body,length",
    [
        (b"", 1),
        (b"{}", 3),
        ("{}", 2),
        (bytearray(b"{}"), 2),
        (b"A" * (MAX_REPORT_BYTES + 1),
         MAX_REPORT_BYTES)
    ]
)
def test_retrieve_invalid_body(body, length):

    client, stream = make_retrieval_client(
        body, length
    )

    with pytest.raises(
        ValueError,
        match="Invalid report body"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "body",
    [
        b"{invalid",
        b"not-json",
        bytes([255, 254])
    ]
)
def test_retrieve_invalid_json(body):

    client, stream = make_retrieval_client(body)

    with pytest.raises(
        ValueError,
        match="Invalid report JSON"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "value",
    [None, [], 123, True, "report"]
)
def test_retrieve_invalid_json_structure(value):

    body = json.dumps(value).encode("utf-8")

    client, stream = make_retrieval_client(body)

    with pytest.raises(
        ValueError,
        match="Invalid report structure"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


def test_retrieve_mismatched_identifier(stored_report):

    stored_report["incident_id"] = "INC-WRONG"

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    with pytest.raises(
        ValueError,
        match="Report identifier mismatch"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "timestamp",
    [
        None,
        123,
        "",
        "invalid",
        "2026-12-01T12:00:00",
        "2026-12-01T12:00:00+05:30"
    ]
)
def test_retrieve_invalid_timestamp(
    timestamp, stored_report
):

    stored_report["created_at"] = timestamp

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    with pytest.raises(ValueError):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-01T12:00:00+00:00",
        "2026-12-01T12:00:00Z"
    ]
)
def test_retrieve_preserves_timestamp(
    timestamp, stored_report
):

    stored_report["created_at"] = timestamp

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    result = retrieve_configured_report(
        client,
        S3_TEST_BUCKET,
        "INC-S3-001"
    )

    assert result["created_at"] == timestamp

    stream.close.assert_called_once()


def test_retrieve_unexpected_error_field(stored_report):

    stored_report["error"] = None

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    with pytest.raises(
        ValueError,
        match="Unexpected report field"
    ):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "status",
    ["failed", "unknown", None]
)
def test_retrieve_invalid_status(status, stored_report):

    stored_report["status"] = status

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    with pytest.raises(ValueError):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


def test_retrieve_redacts_credentials(stored_report):

    stored_report["ai_investigation"][
        "supporting_evidence"
    ] = ["ERROR password=DemoSecret123"]

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    result = retrieve_configured_report(
        client,
        S3_TEST_BUCKET,
        "INC-S3-001"
    )

    serialized = json.dumps(result)

    assert "DemoSecret123" not in serialized
    assert "[REDACTED]" in serialized

    stream.close.assert_called_once()


def test_retrieve_stream_read_failure():

    client, stream = make_retrieval_client(b"{}")

    stream.read.side_effect = RuntimeError(
        "Private DemoSecret123"
    )

    with pytest.raises(RuntimeError):
        retrieve_configured_report(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    stream.close.assert_called_once()


def test_safe_retrieval_success(stored_report):

    client, stream = make_retrieval_client(
        json.dumps(stored_report).encode("utf-8")
    )

    result = retrieve_report_safely(
        client,
        S3_TEST_BUCKET,
        "INC-S3-001"
    )

    assert result == {
        "success": True,
        "status": "retrieved",
        "data": stored_report,
        "error": None
    }

    stream.close.assert_called_once()


@pytest.mark.parametrize(
    "aws_code,category,code,retryable,upload_status",
    AWS_ERROR_CASES
)
def test_safe_retrieval_aws_errors(
    aws_code, category, code,
    retryable, upload_status
):

    client = Mock()

    client.get_object.side_effect = ClientError(
        {
            "Error": {
                "Code": aws_code,
                "Message": "Private DemoSecret123"
            }
        },
        "GetObject"
    )

    result = retrieve_report_safely(
        client,
        S3_TEST_BUCKET,
        "INC-S3-001"
    )

    assert result["success"] is False
    assert result["data"] is None

    assert result["status"] == (
        "not_found"
        if category == "not_found"
        else "failed"
    )

    assert_safe_error(
        result["error"],
        category,
        code,
        retryable
    )

    client.get_object.assert_called_once()


@pytest.mark.parametrize(
    "exception,category,code,retryable,upload_status",
    SDK_ERROR_CASES
)
def test_safe_retrieval_sdk_errors(
    exception, category, code,
    retryable, upload_status
):

    client = Mock()

    client.get_object.side_effect = exception

    result = retrieve_report_safely(
        client,
        S3_TEST_BUCKET,
        "INC-S3-001"
    )

    assert result["success"] is False
    assert result["data"] is None

    assert result["status"] == (
        "rejected"
        if category == "validation"
        else "failed"
    )

    assert_safe_error(
        result["error"],
        category,
        code,
        retryable
    )

    client.get_object.assert_called_once()


def test_safe_retrieval_invalid_input():

    client = Mock()

    result = retrieve_report_safely(
        client,
        S3_TEST_BUCKET,
        "../outside"
    )

    assert result["success"] is False
    assert result["status"] == "rejected"
    assert result["data"] is None

    assert_safe_error(
        result["error"],
        "validation",
        "InvalidStorageInput",
        False
    )

    client.get_object.assert_not_called()


def test_safe_retrieval_classifier_fallback():

    client = Mock()

    client.get_object.side_effect = RuntimeError(
        "Private DemoSecret123"
    )

    with patch(
        "app.s3_storage.classify_s3_error",
        side_effect=RuntimeError(
            "Private DemoSecret123"
        )
    ) as classifier:

        result = retrieve_report_safely(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    classifier.assert_called_once()

    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["data"] is None

    assert_safe_error(
        result["error"],
        "unexpected",
        "UnexpectedStorageFailure",
        False
    )


@pytest.mark.parametrize(
    "exception",
    [KeyboardInterrupt, SystemExit]
)
def test_safe_retrieval_control_flow(exception):

    client = Mock()

    client.get_object.side_effect = exception

    with pytest.raises(exception):
        retrieve_report_safely(
            client,
            S3_TEST_BUCKET,
            "INC-S3-001"
        )

    client.get_object.assert_called_once()


from datetime import datetime, timezone

from app.s3_storage import (
    list_configured_reports,
    list_reports_safely
)


def make_listing_object(
    incident_id="INC-LIST-001",
    size=100
):

    return {
        "Key": f"reports/{incident_id}.json",
        "Size": size,
        "LastModified": datetime(
            2026, 12, 1, 12, 0,
            tzinfo=timezone.utc
        )
    }


def make_listing_page(
    contents,
    truncated=False,
    token=None
):

    response = {
        "Contents": contents,
        "IsTruncated": truncated
    }

    if token is not None:
        response["NextContinuationToken"] = token

    return response


def test_listing_empty_bucket():

    client = Mock()

    client.list_objects_v2.return_value = {
        "IsTruncated": False
    }

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result == {
        "bucket": S3_TEST_BUCKET,
        "reports": [],
        "report_count": 0,
        "pages_fetched": 1,
        "skipped_count": 0,
        "complete": True,
        "stop_reason": "exhausted"
    }

    client.list_objects_v2.assert_called_once_with(
        Bucket=S3_TEST_BUCKET,
        Prefix="reports/",
        MaxKeys=100
    )

    client.get_object.assert_not_called()


def test_listing_single_page():

    client = Mock()

    item = make_listing_object()

    client.list_objects_v2.return_value = (
        make_listing_page([item])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 1
    assert result["pages_fetched"] == 1
    assert result["complete"] is True

    assert result["reports"] == [{
        "incident_id": "INC-LIST-001",
        "key": "reports/INC-LIST-001.json",
        "size_bytes": 100,
        "last_modified": (
            "2026-12-01T12:00:00+00:00"
        )
    }]

    client.get_object.assert_not_called()


def test_listing_multiple_pages():

    client = Mock()

    client.list_objects_v2.side_effect = [
        make_listing_page(
            [make_listing_object("INC-LIST-001")],
            True,
            "TOKEN-A"
        ),
        make_listing_page(
            [make_listing_object("INC-LIST-002")],
            True,
            "TOKEN-B"
        ),
        make_listing_page(
            [make_listing_object("INC-LIST-003")]
        )
    ]

    result = list_configured_reports(
        client,
        S3_TEST_BUCKET,
        max_reports=10
    )

    assert result["report_count"] == 3
    assert result["pages_fetched"] == 3
    assert result["complete"] is True
    assert result["stop_reason"] == "exhausted"

    requests = [
        call.kwargs
        for call in client.list_objects_v2.call_args_list
    ]

    assert "ContinuationToken" not in requests[0]
    assert requests[1]["ContinuationToken"] == "TOKEN-A"
    assert requests[2]["ContinuationToken"] == "TOKEN-B"

    assert [
        request["MaxKeys"]
        for request in requests
    ] == [10, 9, 8]

    client.get_object.assert_not_called()


def test_listing_report_limit():

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page(
            [
                make_listing_object("INC-LIST-001"),
                make_listing_object("INC-LIST-002")
            ],
            True,
            "TOKEN-A"
        )
    )

    result = list_configured_reports(
        client,
        S3_TEST_BUCKET,
        max_reports=2
    )

    assert result["report_count"] == 2
    assert result["complete"] is False
    assert result["stop_reason"] == "report_limit"

    client.list_objects_v2.assert_called_once()


def test_listing_exact_limit_exhausted():

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page(
            [make_listing_object()]
        )
    )

    result = list_configured_reports(
        client,
        S3_TEST_BUCKET,
        max_reports=1
    )

    assert result["report_count"] == 1
    assert result["complete"] is True
    assert result["stop_reason"] == "exhausted"


def test_listing_page_limit():

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page(
            [make_listing_object()],
            True,
            "TOKEN-A"
        )
    )

    result = list_configured_reports(
        client,
        S3_TEST_BUCKET,
        max_pages=1
    )

    assert result["pages_fetched"] == 1
    assert result["complete"] is False
    assert result["stop_reason"] == "page_limit"

    client.list_objects_v2.assert_called_once()


def test_listing_repeated_token():

    client = Mock()

    client.list_objects_v2.side_effect = [
        make_listing_page(
            [make_listing_object("INC-LIST-001")],
            True,
            "TOKEN-A"
        ),
        make_listing_page(
            [make_listing_object("INC-LIST-002")],
            True,
            "TOKEN-A"
        )
    ]

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 2
    assert result["pages_fetched"] == 2
    assert result["complete"] is False
    assert result["stop_reason"] == "repeated_token"

    assert client.list_objects_v2.call_count == 2


def test_listing_duplicate_objects():

    client = Mock()

    item = make_listing_object()

    client.list_objects_v2.side_effect = [
        make_listing_page(
            [item], True, "TOKEN-A"
        ),
        make_listing_page([item])
    ]

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 1
    assert result["skipped_count"] == 1
    assert result["complete"] is True


@pytest.mark.parametrize(
    "limit",
    [None, True, 0, -1, 1001, 1.5, "100"]
)
def test_listing_invalid_report_limit(limit):

    client = Mock()

    with pytest.raises(
        ValueError,
        match="Invalid report listing limit"
    ):
        list_configured_reports(
            client,
            S3_TEST_BUCKET,
            max_reports=limit
        )

    client.list_objects_v2.assert_not_called()


@pytest.mark.parametrize(
    "limit",
    [None, True, 0, -1, 101, 1.5, "10"]
)
def test_listing_invalid_page_limit(limit):

    client = Mock()

    with pytest.raises(
        ValueError,
        match="Invalid page limit"
    ):
        list_configured_reports(
            client,
            S3_TEST_BUCKET,
            max_pages=limit
        )

    client.list_objects_v2.assert_not_called()


@pytest.mark.parametrize(
    "max_reports,max_pages",
    [(1, 1), (1000, 100)]
)
def test_listing_valid_limit_boundaries(
    max_reports, max_pages
):

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page([])
    )

    result = list_configured_reports(
        client,
        S3_TEST_BUCKET,
        max_reports=max_reports,
        max_pages=max_pages
    )

    assert result["complete"] is True

    client.list_objects_v2.assert_called_once_with(
        Bucket=S3_TEST_BUCKET,
        Prefix="reports/",
        MaxKeys=max_reports
    )


@pytest.mark.parametrize(
    "bucket",
    [None, "", "InvalidBucket", "bucket.name"]
)
def test_listing_invalid_bucket(bucket):

    client = Mock()

    with pytest.raises(ValueError):
        list_configured_reports(client, bucket)

    client.list_objects_v2.assert_not_called()


def test_listing_missing_client():

    with pytest.raises(
        ValueError,
        match="S3 client is required"
    ):
        list_configured_reports(
            None, S3_TEST_BUCKET
        )


@pytest.mark.parametrize(
    "response",
    [None, [], "invalid", 123]
)
def test_listing_invalid_response(response):

    client = Mock()

    client.list_objects_v2.return_value = response

    with pytest.raises(
        ValueError,
        match="Invalid S3 listing response"
    ):
        list_configured_reports(
            client, S3_TEST_BUCKET
        )


@pytest.mark.parametrize(
    "contents",
    [None, {}, "invalid", 123, ()]
)
def test_listing_invalid_collection(contents):

    client = Mock()

    client.list_objects_v2.return_value = {
        "Contents": contents,
        "IsTruncated": False
    }

    with pytest.raises(
        ValueError,
        match="Invalid S3 object collection"
    ):
        list_configured_reports(
            client, S3_TEST_BUCKET
        )


@pytest.mark.parametrize(
    "truncated",
    [None, 0, 1, "false", []]
)
def test_listing_invalid_pagination_status(
    truncated
):

    client = Mock()

    client.list_objects_v2.return_value = {
        "Contents": [],
        "IsTruncated": truncated
    }

    with pytest.raises(
        ValueError,
        match="Invalid pagination status"
    ):
        list_configured_reports(
            client, S3_TEST_BUCKET
        )


def test_listing_oversized_page():

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page([
            make_listing_object("INC-LIST-001"),
            make_listing_object("INC-LIST-002")
        ])
    )

    with pytest.raises(
        ValueError,
        match="S3 page exceeds requested limit"
    ):
        list_configured_reports(
            client,
            S3_TEST_BUCKET,
            max_reports=1
        )


@pytest.mark.parametrize(
    "token",
    [None, "", "   ", 123, True, []]
)
def test_listing_invalid_continuation_token(token):

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page([], True, token)
    )

    with pytest.raises(
        ValueError,
        match="Invalid continuation token"
    ):
        list_configured_reports(
            client, S3_TEST_BUCKET
        )

    client.list_objects_v2.assert_called_once()


@pytest.mark.parametrize(
    "item",
    [None, [], "invalid", 123]
)
def test_listing_skips_invalid_objects(item):

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page([item])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 0
    assert result["skipped_count"] == 1
    assert result["complete"] is True


@pytest.mark.parametrize(
    "key",
    [
        None,
        123,
        "other/INC-001.json",
        "reports/INC-001.txt",
        "reports/.json",
        "reports/../outside.json",
        "reports/folder/INC-001.json",
        "reports/AKIAABCDEFGHIJKLMNOP.json"
    ]
)
def test_listing_skips_unsafe_keys(key):

    client = Mock()

    item = make_listing_object()
    item["Key"] = key

    client.list_objects_v2.return_value = (
        make_listing_page([item])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 0
    assert result["skipped_count"] == 1


@pytest.mark.parametrize(
    "size",
    [
        None, True, 0, -1,
        "100", 1.5,
        MAX_REPORT_BYTES + 1
    ]
)
def test_listing_skips_invalid_sizes(size):

    client = Mock()

    item = make_listing_object(size=size)

    client.list_objects_v2.return_value = (
        make_listing_page([item])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 0
    assert result["skipped_count"] == 1


@pytest.mark.parametrize(
    "modified",
    [
        None,
        "2026-12-01",
        123,
        datetime(2026, 12, 1)
    ]
)
def test_listing_skips_invalid_timestamps(
    modified
):

    client = Mock()

    item = make_listing_object()
    item["LastModified"] = modified

    client.list_objects_v2.return_value = (
        make_listing_page([item])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 0
    assert result["skipped_count"] == 1


@pytest.mark.parametrize(
    "size",
    [1, MAX_REPORT_BYTES]
)
def test_listing_valid_size_boundaries(size):

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page([
            make_listing_object(size=size)
        ])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 1
    assert result["skipped_count"] == 0
    assert result["reports"][0]["size_bytes"] == size


def test_listing_mixed_valid_invalid_objects():

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page([
            make_listing_object("INC-LIST-001"),
            None,
            make_listing_object("INC-LIST-001"),
            make_listing_object("../outside"),
            make_listing_object("INC-LIST-002")
        ])
    )

    result = list_configured_reports(
        client, S3_TEST_BUCKET
    )

    assert result["report_count"] == 2
    assert result["skipped_count"] == 3
    assert result["complete"] is True

    assert [
        item["incident_id"]
        for item in result["reports"]
    ] == [
        "INC-LIST-001",
        "INC-LIST-002"
    ]

    client.get_object.assert_not_called()
    client.put_object.assert_not_called()


@pytest.mark.parametrize(
    "items,status,count",
    [
        ([], "empty", 0),
        ([make_listing_object()], "completed", 1),
        ([None], "empty", 0)
    ]
)
def test_safe_listing_success(items, status, count):

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page(items)
    )

    response = list_reports_safely(
        client, S3_TEST_BUCKET
    )

    assert set(response) == {
        "success", "status", "data", "error"
    }

    assert response["success"] is True
    assert response["status"] == status
    assert response["error"] is None
    assert response["data"]["complete"] is True
    assert response["data"]["report_count"] == count

    client.list_objects_v2.assert_called_once()
    client.get_object.assert_not_called()
    client.put_object.assert_not_called()


@pytest.mark.parametrize(
    "max_reports,max_pages,reason",
    [
        (1, 10, "report_limit"),
        (100, 1, "page_limit")
    ]
)
def test_safe_listing_incomplete_limits(
    max_reports, max_pages, reason
):

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page(
            [make_listing_object()],
            True,
            "TOKEN-A"
        )
    )

    response = list_reports_safely(
        client,
        S3_TEST_BUCKET,
        max_reports=max_reports,
        max_pages=max_pages
    )

    assert response["success"] is True
    assert response["status"] == "incomplete"
    assert response["error"] is None

    data = response["data"]

    assert data["complete"] is False
    assert data["stop_reason"] == reason
    assert data["report_count"] == 1

    client.list_objects_v2.assert_called_once()


def test_safe_listing_repeated_token():

    client = Mock()

    client.list_objects_v2.side_effect = [
        make_listing_page(
            [make_listing_object("INC-LIST-001")],
            True,
            "TOKEN-A"
        ),
        make_listing_page(
            [make_listing_object("INC-LIST-002")],
            True,
            "TOKEN-A"
        )
    ]

    response = list_reports_safely(
        client, S3_TEST_BUCKET
    )

    assert response["success"] is True
    assert response["status"] == "incomplete"
    assert response["error"] is None

    assert response["data"]["stop_reason"] == (
        "repeated_token"
    )

    assert response["data"]["report_count"] == 2
    assert response["data"]["complete"] is False

    assert client.list_objects_v2.call_count == 2


def test_safe_listing_incomplete_without_reports():

    client = Mock()

    client.list_objects_v2.return_value = (
        make_listing_page(
            [], True, "TOKEN-A"
        )
    )

    response = list_reports_safely(
        client,
        S3_TEST_BUCKET,
        max_pages=1
    )

    assert response["success"] is True
    assert response["status"] == "incomplete"
    assert response["data"]["report_count"] == 0
    assert response["data"]["complete"] is False


@pytest.mark.parametrize(
    "aws_code,category,code,retryable,upload_status",
    AWS_ERROR_CASES
)
def test_safe_listing_aws_errors(
    aws_code, category, code,
    retryable, upload_status
):

    client = Mock()

    client.list_objects_v2.side_effect = ClientError(
        {
            "Error": {
                "Code": aws_code,
                "Message": "Private DemoSecret123"
            }
        },
        "ListObjectsV2"
    )

    response = list_reports_safely(
        client, S3_TEST_BUCKET
    )

    assert response["success"] is False
    assert response["status"] == "failed"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        category,
        code,
        retryable
    )

    client.list_objects_v2.assert_called_once()
    client.get_object.assert_not_called()


@pytest.mark.parametrize(
    "exception,category,code,retryable,upload_status",
    SDK_ERROR_CASES
)
def test_safe_listing_sdk_errors(
    exception, category, code,
    retryable, upload_status
):

    client = Mock()

    client.list_objects_v2.side_effect = exception

    response = list_reports_safely(
        client, S3_TEST_BUCKET
    )

    assert response["success"] is False
    assert response["data"] is None

    assert response["status"] == (
        "rejected"
        if category == "validation"
        else "failed"
    )

    assert_safe_error(
        response["error"],
        category,
        code,
        retryable
    )

    client.list_objects_v2.assert_called_once()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_reports": 0},
        {"max_reports": 1001},
        {"max_reports": True},
        {"max_pages": 0},
        {"max_pages": 101},
        {"max_pages": True}
    ]
)
def test_safe_listing_invalid_limits(kwargs):

    client = Mock()

    response = list_reports_safely(
        client,
        S3_TEST_BUCKET,
        **kwargs
    )

    assert response["success"] is False
    assert response["status"] == "rejected"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "validation",
        "InvalidStorageInput",
        False
    )

    client.list_objects_v2.assert_not_called()


@pytest.mark.parametrize(
    "bucket",
    [None, "", "InvalidBucket", "bucket.name"]
)
def test_safe_listing_invalid_bucket(bucket):

    client = Mock()

    response = list_reports_safely(
        client, bucket
    )

    assert response["success"] is False
    assert response["status"] == "rejected"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "validation",
        "InvalidStorageInput",
        False
    )

    client.list_objects_v2.assert_not_called()


def test_safe_listing_missing_client():

    response = list_reports_safely(
        None, S3_TEST_BUCKET
    )

    assert response["success"] is False
    assert response["status"] == "rejected"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "validation",
        "InvalidStorageInput",
        False
    )


@pytest.mark.parametrize(
    "invalid_response",
    [
        None,
        [],
        {},
        {"Contents": None, "IsTruncated": False},
        {"Contents": [], "IsTruncated": True}
    ]
)
def test_safe_listing_malformed_response(
    invalid_response
):

    client = Mock()

    client.list_objects_v2.return_value = (
        invalid_response
    )

    response = list_reports_safely(
        client, S3_TEST_BUCKET
    )

    assert response["success"] is False
    assert response["status"] == "rejected"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "validation",
        "InvalidStorageInput",
        False
    )

    client.list_objects_v2.assert_called_once()


def test_safe_listing_classifier_fallback():

    client = Mock()

    client.list_objects_v2.side_effect = (
        RuntimeError("Private DemoSecret123")
    )

    with patch(
        "app.s3_storage.classify_s3_error",
        side_effect=RuntimeError(
            "Private DemoSecret123"
        )
    ) as classifier:

        response = list_reports_safely(
            client, S3_TEST_BUCKET
        )

    classifier.assert_called_once()

    assert response["success"] is False
    assert response["status"] == "failed"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "unexpected",
        "UnexpectedStorageFailure",
        False
    )


@pytest.mark.parametrize(
    "exception",
    [KeyboardInterrupt, SystemExit]
)
def test_safe_listing_control_flow(exception):

    client = Mock()

    client.list_objects_v2.side_effect = exception

    with pytest.raises(exception):

        list_reports_safely(
            client, S3_TEST_BUCKET
        )

    client.list_objects_v2.assert_called_once()


def test_safe_listing_second_page_failure():

    client = Mock()

    client.list_objects_v2.side_effect = [
        make_listing_page(
            [make_listing_object()],
            True,
            "TOKEN-A"
        ),
        RuntimeError("Private DemoSecret123")
    ]

    response = list_reports_safely(
        client, S3_TEST_BUCKET
    )

    assert response["success"] is False
    assert response["status"] == "failed"
    assert response["data"] is None

    assert_safe_error(
        response["error"],
        "unexpected",
        "UnexpectedStorageFailure",
        False
    )

    assert client.list_objects_v2.call_count == 2
    client.get_object.assert_not_called()


def make_coverage_report(incident_id):

    return {
        "incident_id": incident_id,
        "service": "payment",
        "severity": "high",
        "mode": "hybrid",
        "source": "cloudwatch",
        "collection_status": "completed",
        "collection_complete": True,
        "evidence_count": 1,
        "status": "completed",
        "ai_investigation": {
            "root_cause_hypothesis": (
                "Possible database failure."
            ),
            "supporting_evidence": [
                "ERROR Database connection failed"
            ],
            "recommendations": [
                "Check database connectivity."
            ],
            "confidence": "medium",
            "uncertainty": (
                "Root cause requires verification."
            )
        },
        "error": None
    }


def test_upload_coverage_sensitive_identifier():

    client = Mock()

    result = make_coverage_report(
        "AKIAABCDEFGHIJKLMNOP"
    )

    with pytest.raises(
        ValueError,
        match="Unsafe report identifier"
    ):
        upload_configured_report(
            client,
            S3_TEST_BUCKET,
            result
        )

    client.put_object.assert_not_called()


def test_upload_coverage_missing_client():

    result = make_coverage_report(
        "INC-COVERAGE-001"
    )

    with pytest.raises(
        ValueError,
        match="S3 client is required"
    ):
        upload_configured_report(
            None,
            S3_TEST_BUCKET,
            result
        )
