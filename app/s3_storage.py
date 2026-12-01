"""AWS S3 storage utilities for OpsPilot reports."""

import re

import boto3
from botocore.config import Config

from app.report_storage import validate_report_id


REPORT_PREFIX = "reports/"


def validate_bucket_name(bucket_name: str) -> str:
    """Validate a supported general-purpose bucket name."""

    if not isinstance(bucket_name, str):
        raise ValueError("Invalid S3 bucket name.")

    if not re.fullmatch(
        r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]",
        bucket_name
    ):
        raise ValueError("Invalid S3 bucket name.")

    if bucket_name.startswith(
        ("xn--", "sthree-", "amzn-s3-demo-")
    ):
        raise ValueError("Reserved S3 bucket prefix.")

    if bucket_name.endswith(
        ("-s3alias", "--ol-s3", "--x-s3", "--table-s3")
    ):
        raise ValueError("Reserved S3 bucket suffix.")

    return bucket_name


def build_report_key(incident_id: str) -> str:
    """Construct a safe S3 object key."""

    incident_id = validate_report_id(incident_id)

    return f"{REPORT_PREFIX}{incident_id}.json"


def create_s3_client(
    region_name: str,
    *,
    profile_name: str | None = None
):
    """Create an S3 client with bounded network settings."""

    if not isinstance(region_name, str):
        raise ValueError("Invalid AWS region.")

    if not region_name.strip():
        raise ValueError("Invalid AWS region.")

    if profile_name is not None:
        if (
            not isinstance(profile_name, str)
            or not profile_name.strip()
        ):
            raise ValueError("Invalid AWS profile.")

        profile_name = profile_name.strip()

    session = boto3.Session(
        profile_name=profile_name
    )

    return session.client(
        "s3",
        region_name=region_name.strip(),
        config=Config(
            connect_timeout=5,
            read_timeout=10,
            retries={
                "mode": "standard",
                "total_max_attempts": 3
            },
            signature_version="s3v4"
        )
    )


import json

from app.report_storage import build_configured_report
from app.evidence_security import redact_sensitive_text


MAX_REPORT_BYTES = 256 * 1024


def upload_configured_report(
    client,
    bucket_name: str,
    result: dict
) -> dict:
    """Upload a validated report without overwriting objects."""

    bucket_name = validate_bucket_name(bucket_name)

    report = build_configured_report(result)

    incident_id = report["incident_id"]

    if redact_sensitive_text(incident_id) != incident_id:
        raise ValueError("Unsafe report identifier.")

    key = build_report_key(incident_id)

    body = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")

    if len(body) > MAX_REPORT_BYTES:
        raise ValueError("Report exceeds upload size limit.")

    if client is None:
        raise ValueError("S3 client is required.")

    client.put_object(
        Bucket=bucket_name,
        Key=key,
        Body=body,
        ContentType="application/json",
        ServerSideEncryption="AES256",
        IfNoneMatch="*"
    )

    return {
        "bucket": bucket_name,
        "key": key,
        "uri": f"s3://{bucket_name}/{key}",
        "size_bytes": len(body),
        "status": "uploaded"
    }


from botocore.exceptions import (
    ClientError,
    NoCredentialsError,
    PartialCredentialsError,
    ProfileNotFound,
    EndpointConnectionError,
    ConnectTimeoutError,
    ReadTimeoutError,
    ConnectionClosedError
)


def classify_s3_error(error: Exception) -> dict:
    """Convert storage exceptions into safe error metadata."""

    def failure(category, code, message, recommendation,
                retryable=False):
        return {
            "category": category,
            "code": code,
            "message": message,
            "recommendation": recommendation,
            "retryable": retryable
        }

    if isinstance(error, ClientError):

        details = error.response.get("Error", {})
        code = details.get("Code")

        if code in ("PreconditionFailed", "412"):
            return failure(
                "duplicate",
                "DuplicateReport",
                "A report already exists for this incident.",
                "Verify the existing report before retrying."
            )

        if code in ("ConditionalRequestConflict", "409"):
            return failure(
                "conflict",
                "ConcurrentWriteConflict",
                "A concurrent storage operation conflicted.",
                "Verify the object before a controlled retry.",
                True
            )

        if code in ("AccessDenied", "403"):
            return failure(
                "authorization",
                "AccessDenied",
                "S3 access was denied.",
                "Verify the application IAM permissions."
            )

        if code == "NoSuchBucket":
            return failure(
                "configuration",
                "BucketNotFound",
                "The configured report bucket was not found.",
                "Verify the bucket name and region."
            )

        if code in ("NoSuchKey", "NotFound", "404"):
            return failure(
                "not_found",
                "ReportNotFound",
                "The requested report was not found.",
                "Verify the incident identifier."
            )

        if code in (
            "ExpiredToken",
            "InvalidToken",
            "InvalidAccessKeyId",
            "SignatureDoesNotMatch",
            "TokenRefreshRequired"
        ):
            return failure(
                "authentication",
                "AuthenticationFailed",
                "AWS authentication is unavailable or invalid.",
                "Refresh the AWS login session."
            )

        if code in (
            "SlowDown",
            "Throttling",
            "ThrottlingException",
            "TooManyRequestsException",
            "429"
        ):
            return failure(
                "throttling",
                "RequestThrottled",
                "AWS temporarily limited storage requests.",
                "Reduce request frequency and retry later.",
                True
            )

        if code in (
            "ServiceUnavailable",
            "InternalError",
            "RequestTimeout",
            "500",
            "503"
        ):
            return failure(
                "service",
                "TemporaryServiceFailure",
                "AWS storage is temporarily unavailable.",
                "Verify operation outcome before retrying.",
                True
            )

        return failure(
            "service",
            "S3RequestFailed",
            "AWS rejected the storage request.",
            "Review the storage configuration."
        )

    if isinstance(error, (
        NoCredentialsError,
        PartialCredentialsError,
        ProfileNotFound
    )):
        return failure(
            "authentication",
            "CredentialsUnavailable",
            "AWS credentials are unavailable.",
            "Verify the configured AWS login profile."
        )

    if isinstance(error, (
        EndpointConnectionError,
        ConnectTimeoutError,
        ReadTimeoutError,
        ConnectionClosedError
    )):
        return failure(
            "network",
            "NetworkFailure",
            "The S3 connection could not be completed.",
            "Verify connectivity and operation outcome.",
            True
        )

    if isinstance(error, ValueError):
        return failure(
            "validation",
            "InvalidStorageInput",
            "Storage input failed validation.",
            "Verify the report and storage configuration."
        )

    return failure(
        "unexpected",
        "UnexpectedStorageFailure",
        "The storage operation could not be completed.",
        "Review the application configuration."
    )


def upload_report_safely(
    client,
    bucket_name: str,
    result: dict
) -> dict:
    """Upload a report and return a safe structured response."""

    try:
        data = upload_configured_report(
            client,
            bucket_name,
            result
        )

    except Exception as error:

        try:
            failure = classify_s3_error(error)
        except Exception:
            failure = classify_s3_error(
                RuntimeError("Storage classification failed.")
            )

        category = failure["category"]

        if category == "duplicate":
            status = "duplicate"

        elif category == "validation":
            status = "rejected"

        elif category in (
            "network",
            "conflict",
            "service",
            "unexpected"
        ):
            status = "outcome_unknown"

        else:
            status = "failed"

        return {
            "success": False,
            "status": status,
            "data": None,
            "error": failure
        }

    return {
        "success": True,
        "status": "uploaded",
        "data": data,
        "error": None
    }


from datetime import datetime, timedelta


def retrieve_configured_report(
    client,
    bucket_name: str,
    incident_id: str
) -> dict:
    """Retrieve and validate a bounded S3 report."""

    bucket_name = validate_bucket_name(bucket_name)
    key = build_report_key(incident_id)

    if redact_sensitive_text(incident_id) != incident_id:
        raise ValueError("Unsafe report identifier.")

    if client is None:
        raise ValueError("S3 client is required.")

    response = client.get_object(
        Bucket=bucket_name,
        Key=key
    )

    if not isinstance(response, dict):
        raise ValueError("Invalid S3 response.")

    stream = response.get("Body")

    if stream is None:
        raise ValueError("Report body is missing.")

    try:
        length = response.get("ContentLength")

        if (
            type(length) is not int
            or not 0 < length <= MAX_REPORT_BYTES
        ):
            raise ValueError("Invalid report size.")

        body = stream.read(MAX_REPORT_BYTES + 1)

        if (
            not isinstance(body, bytes)
            or len(body) != length
            or len(body) > MAX_REPORT_BYTES
        ):
            raise ValueError("Invalid report body.")

    finally:
        stream.close()

    try:
        report = json.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError):
        raise ValueError("Invalid report JSON.") from None

    if not isinstance(report, dict):
        raise ValueError("Invalid report structure.")

    if report.get("incident_id") != incident_id:
        raise ValueError("Report identifier mismatch.")

    timestamp = report.get("created_at")

    if not isinstance(timestamp, str):
        raise ValueError("Invalid report timestamp.")

    try:
        created_at = datetime.fromisoformat(timestamp)
    except ValueError:
        raise ValueError("Invalid report timestamp.") from None

    if created_at.utcoffset() != timedelta(0):
        raise ValueError("Report timestamp must use UTC.")

    candidate = {
        name: value
        for name, value in report.items()
        if name != "created_at"
    }

    if "error" in candidate:
        raise ValueError("Unexpected report field.")

    candidate["error"] = None

    validated = build_configured_report(candidate)

    validated["created_at"] = timestamp

    return validated


def retrieve_report_safely(
    client,
    bucket_name: str,
    incident_id: str
) -> dict:
    """Retrieve a report with structured error handling."""

    try:
        data = retrieve_configured_report(
            client,
            bucket_name,
            incident_id
        )

    except Exception as error:

        try:
            failure = classify_s3_error(error)

        except Exception:
            failure = {
                "category": "unexpected",
                "code": "UnexpectedStorageFailure",
                "message": "Report retrieval could not be completed.",
                "recommendation": "Review the storage configuration.",
                "retryable": False
            }

        category = failure["category"]

        if category == "not_found":
            status = "not_found"

        elif category == "validation":
            status = "rejected"

        else:
            status = "failed"

        return {
            "success": False,
            "status": status,
            "data": None,
            "error": failure
        }

    return {
        "success": True,
        "status": "retrieved",
        "data": data,
        "error": None
    }


def list_configured_reports(
    client,
    bucket_name: str,
    *,
    max_reports: int = 100,
    max_pages: int = 10
) -> dict:
    """List report metadata with bounded pagination."""

    bucket_name = validate_bucket_name(bucket_name)

    if type(max_reports) is not int or not 1 <= max_reports <= 1000:
        raise ValueError("Invalid report listing limit.")

    if type(max_pages) is not int or not 1 <= max_pages <= 100:
        raise ValueError("Invalid page limit.")

    if client is None:
        raise ValueError("S3 client is required.")

    reports = []
    seen_keys = set()
    seen_tokens = set()
    token = None
    pages_fetched = 0
    skipped_count = 0
    complete = False
    stop_reason = "page_limit"

    while pages_fetched < max_pages:

        remaining = max_reports - len(reports)

        request = {
            "Bucket": bucket_name,
            "Prefix": REPORT_PREFIX,
            "MaxKeys": min(remaining, 1000)
        }

        if token is not None:
            request["ContinuationToken"] = token

        response = client.list_objects_v2(**request)

        pages_fetched += 1

        if not isinstance(response, dict):
            raise ValueError("Invalid S3 listing response.")

        contents = response.get("Contents", [])
        truncated = response.get("IsTruncated")

        if not isinstance(contents, list):
            raise ValueError("Invalid S3 object collection.")

        if type(truncated) is not bool:
            raise ValueError("Invalid pagination status.")

        if len(contents) > request["MaxKeys"]:
            raise ValueError("S3 page exceeds requested limit.")

        for item in contents:

            if not isinstance(item, dict):
                skipped_count += 1
                continue

            key = item.get("Key")
            size = item.get("Size")
            modified = item.get("LastModified")

            if (
                not isinstance(key, str)
                or not key.startswith(REPORT_PREFIX)
                or not key.endswith(".json")
                or type(size) is not int
                or not 0 < size <= MAX_REPORT_BYTES
                or not isinstance(modified, datetime)
                or modified.utcoffset() is None
            ):
                skipped_count += 1
                continue

            incident_id = key[len(REPORT_PREFIX):-5]

            try:
                expected_key = build_report_key(incident_id)

                if (
                    expected_key != key
                    or redact_sensitive_text(incident_id) != incident_id
                ):
                    raise ValueError("Unsafe object key.")

            except ValueError:
                skipped_count += 1
                continue

            if key in seen_keys:
                skipped_count += 1
                continue

            seen_keys.add(key)

            reports.append({
                "incident_id": incident_id,
                "key": key,
                "size_bytes": size,
                "last_modified": modified.isoformat()
            })

        if not truncated:
            complete = True
            stop_reason = "exhausted"
            break

        next_token = response.get("NextContinuationToken")

        if not isinstance(next_token, str) or not next_token.strip():
            raise ValueError("Invalid continuation token.")

        if next_token in seen_tokens:
            stop_reason = "repeated_token"
            break

        if len(reports) >= max_reports:
            stop_reason = "report_limit"
            break

        seen_tokens.add(next_token)
        token = next_token

    return {
        "bucket": bucket_name,
        "reports": reports,
        "report_count": len(reports),
        "pages_fetched": pages_fetched,
        "skipped_count": skipped_count,
        "complete": complete,
        "stop_reason": stop_reason
    }


def list_reports_safely(
    client,
    bucket_name: str,
    *,
    max_reports: int = 100,
    max_pages: int = 10
) -> dict:
    """List reports with structured error handling."""

    try:
        data = list_configured_reports(
            client,
            bucket_name,
            max_reports=max_reports,
            max_pages=max_pages
        )

    except Exception as error:

        try:
            failure = classify_s3_error(error)

        except Exception:
            failure = {
                "category": "unexpected",
                "code": "UnexpectedStorageFailure",
                "message": "Report listing could not be completed.",
                "recommendation": "Review the storage configuration.",
                "retryable": False
            }

        status = (
            "rejected"
            if failure["category"] == "validation"
            else "failed"
        )

        return {
            "success": False,
            "status": status,
            "data": None,
            "error": failure
        }

    if not data["complete"]:
        status = "incomplete"

    elif data["report_count"] == 0:
        status = "empty"

    else:
        status = "completed"

    return {
        "success": True,
        "status": status,
        "data": data,
        "error": None
    }
