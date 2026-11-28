"""CloudWatch log retrieval utilities for OpsPilot."""

from datetime import datetime, timezone

import boto3
from botocore.config import Config
from botocore.exceptions import (
    ClientError,
    NoCredentialsError,
    PartialCredentialsError,
    ProfileNotFound,
    EndpointConnectionError,
    ConnectTimeoutError,
    ReadTimeoutError,
)


def validate_log_request(
    log_group: str,
    lookback_minutes: int,
    max_events: int,
    filter_pattern: str = "ERROR",
) -> None:
    """Validate CloudWatch log retrieval parameters."""

    if not isinstance(log_group, str) or not log_group.strip():
        raise ValueError("Log group cannot be empty.")

    if (
        type(lookback_minutes) is not int
        or not 1 <= lookback_minutes <= 1440
    ):
        raise ValueError(
            "Log lookback must be between 1 and 1440 minutes."
        )

    if (
        type(max_events) is not int
        or not 1 <= max_events <= 1000
    ):
        raise ValueError(
            "Maximum log events must be between 1 and 1000."
        )

    if (
        not isinstance(filter_pattern, str)
        or not filter_pattern.strip()
    ):
        raise ValueError("Filter pattern cannot be empty.")


def calculate_time_window(
    lookback_minutes: int,
    *,
    now: datetime | None = None,
) -> tuple[int, int]:
    """Return the log search window in Unix milliseconds."""

    if (
        type(lookback_minutes) is not int
        or not 1 <= lookback_minutes <= 1440
    ):
        raise ValueError(
            "Log lookback must be between 1 and 1440 minutes."
        )

    if now is None:
        now = datetime.now(timezone.utc)

    if not isinstance(now, datetime):
        raise ValueError("Current time must be a datetime.")

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Current time must be timezone-aware.")

    end_time = int(now.timestamp() * 1000)

    start_time = end_time - (
        lookback_minutes * 60 * 1000
    )

    if start_time < 0:
        raise ValueError(
            "Log search window cannot precede the Unix epoch."
        )

    return start_time, end_time


def create_cloudwatch_client(
    region_name: str,
    *,
    profile_name: str | None = None,
):
    """Create a configured CloudWatch Logs client."""

    if (
        not isinstance(region_name, str)
        or not region_name.strip()
    ):
        raise ValueError("AWS region cannot be empty.")

    if profile_name is not None and (
        not isinstance(profile_name, str)
        or not profile_name.strip()
    ):
        raise ValueError("AWS profile cannot be empty.")

    session = boto3.Session(
        profile_name=(
            profile_name.strip()
            if profile_name is not None
            else None
        ),
        region_name=region_name.strip(),
    )

    client_config = Config(
        connect_timeout=5,
        read_timeout=10,
        retries={
            "mode": "standard",
            "total_max_attempts": 3,
        },
    )

    return session.client(
        "logs",
        config=client_config,
    )


def fetch_log_page(
    client,
    log_group: str,
    lookback_minutes: int = 60,
    max_events: int = 100,
    filter_pattern: str = "ERROR",
    *,
    now: datetime | None = None,
    next_token: str | None = None,
) -> dict:
    """Retrieve one page of matching CloudWatch log events."""

    validate_log_request(
        log_group,
        lookback_minutes,
        max_events,
        filter_pattern,
    )

    if next_token is not None and (
        not isinstance(next_token, str)
        or not next_token.strip()
    ):
        raise ValueError(
            "Pagination token cannot be empty."
        )

    start_time, end_time = calculate_time_window(
        lookback_minutes,
        now=now,
    )

    request = {
        "logGroupName": log_group.strip(),
        "startTime": start_time,
        "endTime": end_time,
        "filterPattern": filter_pattern,
        "limit": max_events,
    }

    if next_token is not None:
        request["nextToken"] = next_token

    return client.filter_log_events(**request)


def fetch_cloudwatch_logs(
    client,
    log_group: str,
    lookback_minutes: int = 60,
    max_events: int = 100,
    filter_pattern: str = "ERROR",
    *,
    max_pages: int = 10,
    now: datetime | None = None,
) -> dict:
    """Retrieve CloudWatch logs with bounded pagination."""

    validate_log_request(
        log_group,
        lookback_minutes,
        max_events,
        filter_pattern,
    )

    if (
        type(max_pages) is not int
        or not 1 <= max_pages <= 100
    ):
        raise ValueError(
            "Maximum pages must be between 1 and 100."
        )

    reference_time = (
        now if now is not None
        else datetime.now(timezone.utc)
    )

    start_time, end_time = calculate_time_window(
        lookback_minutes,
        now=reference_time,
    )

    events = []
    seen_tokens = set()
    next_token = None
    pages_fetched = 0
    stop_reason = "page_limit"

    for _ in range(max_pages):

        remaining = max_events - len(events)

        response = fetch_log_page(
            client=client,
            log_group=log_group,
            lookback_minutes=lookback_minutes,
            max_events=remaining,
            filter_pattern=filter_pattern,
            now=reference_time,
            next_token=next_token,
        )

        pages_fetched += 1

        page_events = response.get("events", [])

        events.extend(page_events[:remaining])

        returned_token = response.get("nextToken")

        if len(page_events) > remaining:
            stop_reason = "event_limit"
            break

        if returned_token is None:
            stop_reason = "exhausted"
            break

        if (
            not isinstance(returned_token, str)
            or not returned_token.strip()
        ):
            raise ValueError(
                "CloudWatch returned an invalid pagination token."
            )

        if len(events) >= max_events:
            stop_reason = "event_limit"
            break

        if returned_token in seen_tokens:
            stop_reason = "repeated_token"
            break

        seen_tokens.add(returned_token)
        next_token = returned_token

    return {
        "events": events,
        "event_count": len(events),
        "pages_fetched": pages_fetched,
        "complete": stop_reason == "exhausted",
        "stop_reason": stop_reason,
        "start_time": start_time,
        "end_time": end_time,
    }


def classify_cloudwatch_error(error: Exception) -> dict:
    """Classify failures without exposing raw AWS error messages."""

    code = type(error).__name__

    category = "unknown"
    message = "An unexpected CloudWatch error occurred."
    recommendation = "Review the application diagnostics safely."
    retryable = False

    if isinstance(
        error,
        (
            NoCredentialsError,
            PartialCredentialsError,
            ProfileNotFound,
        ),
    ):
        category = "authentication"
        message = "AWS authentication is unavailable."
        recommendation = "Verify the AWS profile and refresh AWS login."

    elif isinstance(
        error,
        (
            EndpointConnectionError,
            ConnectTimeoutError,
            ReadTimeoutError,
        ),
    ):
        category = "network"
        message = "CloudWatch could not be reached successfully."
        recommendation = "Check network connectivity and retry later."
        retryable = True

    elif isinstance(error, ClientError):

        aws_code = error.response.get(
            "Error", {}
        ).get("Code", "UnknownClientError")

        if isinstance(aws_code, str) and aws_code:
            code = aws_code

        if code in {
            "ExpiredToken",
            "ExpiredTokenException",
            "InvalidClientTokenId",
            "UnrecognizedClientException",
            "InvalidSignatureException",
        }:
            category = "authentication"
            message = "AWS credentials are expired or invalid."
            recommendation = "Refresh AWS login and verify credentials."

        elif code in {
            "AccessDenied",
            "AccessDeniedException",
            "UnauthorizedOperation",
        }:
            category = "authorization"
            message = "AWS denied access to CloudWatch logs."
            recommendation = "Review IAM permissions for the log group."

        elif code == "ResourceNotFoundException":
            category = "resource"
            message = "The requested CloudWatch resource was not found."
            recommendation = "Verify the log group name and AWS region."

        elif code in {
            "Throttling",
            "ThrottlingException",
            "TooManyRequestsException",
            "RequestLimitExceeded",
        }:
            category = "throttling"
            message = "AWS request limits were exceeded."
            recommendation = "Reduce request frequency and retry later."
            retryable = True

        elif code in {
            "ServiceUnavailableException",
            "ServiceUnavailable",
            "InternalFailure",
            "InternalServerError",
        }:
            category = "service"
            message = "CloudWatch is temporarily unavailable."
            recommendation = "Retry later after checking AWS service status."
            retryable = True

        elif code in {
            "InvalidParameterException",
            "ValidationException",
        }:
            category = "validation"
            message = "CloudWatch rejected the request parameters."
            recommendation = "Review the log retrieval configuration."

    elif isinstance(error, ValueError):
        category = "validation"
        message = "CloudWatch retrieval validation failed."
        recommendation = "Review the request parameters and response format."

    if category == "unknown":
        code = "UnknownCloudWatchError"

    return {
        "category": category,
        "code": code,
        "message": message,
        "recommendation": recommendation,
        "retryable": retryable,
    }


def retrieve_cloudwatch_logs(
    client,
    log_group: str,
    lookback_minutes: int = 60,
    max_events: int = 100,
    filter_pattern: str = "ERROR",
    *,
    max_pages: int = 10,
    now: datetime | None = None,
) -> dict:
    """Return a structured retrieval result or classified failure."""

    try:
        result = fetch_cloudwatch_logs(
            client=client,
            log_group=log_group,
            lookback_minutes=lookback_minutes,
            max_events=max_events,
            filter_pattern=filter_pattern,
            max_pages=max_pages,
            now=now,
        )

    except Exception as error:
        return {
            "success": False,
            "data": None,
            "error": classify_cloudwatch_error(error),
        }

    return {
        "success": True,
        "data": result,
        "error": None,
    }
