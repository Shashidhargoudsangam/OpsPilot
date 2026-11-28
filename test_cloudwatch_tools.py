"""Permanent tests for the OpsPilot CloudWatch adapter."""

from datetime import datetime, timedelta, timezone

import pytest

from app.cloudwatch_tools import (
    validate_log_request,
    calculate_time_window,
)


FIXED_TIME = datetime(
    2026, 11, 28, 4, 0, 0,
    tzinfo=timezone.utc,
)

LOG_GROUP = "/opspilot/payment-service"


# ==========================================
# INPUT VALIDATION TESTS
# ==========================================


@pytest.mark.parametrize(
    "value",
    ["", "   ", None, 123],
)
def test_invalid_log_group(value):
    with pytest.raises(ValueError, match="Log group"):
        validate_log_request(value, 60, 100)


@pytest.mark.parametrize(
    "value",
    [0, -1, 1441, "60", True, 1.5],
)
def test_invalid_lookback(value):
    with pytest.raises(ValueError, match="lookback"):
        validate_log_request(LOG_GROUP, value, 100)


@pytest.mark.parametrize(
    "value",
    [0, -1, 1001, "100", True, 2.5],
)
def test_invalid_max_events(value):
    with pytest.raises(ValueError, match="Maximum log events"):
        validate_log_request(LOG_GROUP, 60, value)


@pytest.mark.parametrize(
    "value",
    ["", "   ", None, 123],
)
def test_invalid_filter_pattern(value):
    with pytest.raises(ValueError, match="Filter pattern"):
        validate_log_request(
            LOG_GROUP,
            60,
            100,
            value,
        )


@pytest.mark.parametrize(
    "lookback,max_events",
    [
        (1, 1),
        (1, 1000),
        (1440, 1),
        (1440, 1000),
        (60, 100),
    ],
)
def test_valid_request_boundaries(
    lookback,
    max_events,
):
    assert validate_log_request(
        LOG_GROUP,
        lookback,
        max_events,
        "ERROR",
    ) is None


def test_default_filter_pattern():
    assert validate_log_request(
        LOG_GROUP,
        60,
        100,
    ) is None


# ==========================================
# TIMESTAMP VALIDATION TESTS
# ==========================================


@pytest.mark.parametrize(
    "minutes",
    [1, 15, 30, 60, 120, 1440],
)
def test_valid_time_window(minutes):

    start, end = calculate_time_window(
        minutes,
        now=FIXED_TIME,
    )

    assert type(start) is int
    assert type(end) is int
    assert start < end
    assert end - start == minutes * 60 * 1000


@pytest.mark.parametrize(
    "value",
    [0, -1, 1441, "60", True, 1.5, None],
)
def test_invalid_time_window_lookback(value):

    with pytest.raises(ValueError, match="lookback"):
        calculate_time_window(
            value,
            now=FIXED_TIME,
        )


def test_timezone_consistency():

    ist = timezone(
        timedelta(hours=5, minutes=30)
    )

    ist_time = FIXED_TIME.astimezone(ist)

    assert calculate_time_window(
        60,
        now=FIXED_TIME,
    ) == calculate_time_window(
        60,
        now=ist_time,
    )


@pytest.mark.parametrize(
    "value",
    [
        datetime(2026, 11, 28),
        "2026-11-28",
        123,
    ],
)
def test_invalid_reference_time(value):

    with pytest.raises(ValueError):
        calculate_time_window(
            60,
            now=value,
        )


def test_window_before_unix_epoch():

    reference = datetime(
        1970, 1, 1,
        tzinfo=timezone.utc,
    )

    with pytest.raises(ValueError, match="Unix epoch"):
        calculate_time_window(
            1,
            now=reference,
        )


def test_exact_unix_epoch_boundary():

    reference = datetime(
        1970, 1, 1, 0, 1,
        tzinfo=timezone.utc,
    )

    assert calculate_time_window(
        1,
        now=reference,
    ) == (0, 60000)


def test_reproducible_time_window():

    first = calculate_time_window(
        60,
        now=FIXED_TIME,
    )

    second = calculate_time_window(
        60,
        now=FIXED_TIME,
    )

    assert first == second


# ==========================================
# AWS CLIENT FACTORY TESTS
# ==========================================

from unittest.mock import Mock, patch

from app.cloudwatch_tools import (
    create_cloudwatch_client,
    fetch_log_page,
)


@pytest.mark.parametrize(
    "value",
    ["", "   ", None, 123, True],
)
def test_invalid_aws_region(value):

    with patch(
        "app.cloudwatch_tools.boto3.Session"
    ) as session:

        with pytest.raises(ValueError, match="AWS region"):
            create_cloudwatch_client(value)

        session.assert_not_called()


@pytest.mark.parametrize(
    "value",
    ["", "   ", 123, True],
)
def test_invalid_aws_profile(value):

    with patch(
        "app.cloudwatch_tools.boto3.Session"
    ) as session:

        with pytest.raises(ValueError, match="AWS profile"):
            create_cloudwatch_client(
                "ap-southeast-2",
                profile_name=value,
            )

        session.assert_not_called()


@pytest.mark.parametrize(
    "region,profile,expected_region,expected_profile",
    [
        (
            "ap-southeast-2", "opspilot",
            "ap-southeast-2", "opspilot",
        ),
        (
            "ap-southeast-2", None,
            "ap-southeast-2", None,
        ),
        (
            " ap-southeast-2 ", " opspilot ",
            "ap-southeast-2", "opspilot",
        ),
        (
            "ap-south-1", "opspilot",
            "ap-south-1", "opspilot",
        ),
    ],
)
def test_valid_cloudwatch_client(
    region,
    profile,
    expected_region,
    expected_profile,
):

    with patch(
        "app.cloudwatch_tools.boto3.Session"
    ) as session:

        client = create_cloudwatch_client(
            region,
            profile_name=profile,
        )

        session.assert_called_once_with(
            region_name=expected_region,
            profile_name=expected_profile,
        )

        factory = session.return_value.client

        factory.assert_called_once()

        assert factory.call_args.args == ("logs",)

        config = factory.call_args.kwargs["config"]

        assert config.connect_timeout == 5
        assert config.read_timeout == 10
        assert config.retries["mode"] == "standard"
        assert config.retries["total_max_attempts"] == 3

        assert client is factory.return_value


# ==========================================
# SINGLE-PAGE RETRIEVAL TESTS
# ==========================================


@pytest.mark.parametrize(
    "response",
    [
        {"events": []},
        {"events": [{"message": "ERROR Database failed"}]},
        {
            "events": [
                {"message": "ERROR Database failed"},
                {"message": "ERROR HTTP 500"},
            ]
        },
        {"events": [], "nextToken": "page-2"},
    ],
)
def test_fetch_log_page_responses(response):

    client = Mock()

    client.filter_log_events.return_value = response

    result = fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    assert result == response

    start, end = calculate_time_window(
        60,
        now=FIXED_TIME,
    )

    client.filter_log_events.assert_called_once_with(
        logGroupName=LOG_GROUP,
        startTime=start,
        endTime=end,
        filterPattern="ERROR",
        limit=100,
    )


@pytest.mark.parametrize(
    "group,limit,pattern",
    [
        (LOG_GROUP, 100, "WARNING"),
        (LOG_GROUP, 25, "ERROR"),
        (" " + LOG_GROUP + " ", 100, "ERROR"),
    ],
)
def test_custom_log_request(
    group,
    limit,
    pattern,
):

    client = Mock()

    client.filter_log_events.return_value = {
        "events": []
    }

    fetch_log_page(
        client,
        group,
        max_events=limit,
        filter_pattern=pattern,
        now=FIXED_TIME,
    )

    request = client.filter_log_events.call_args.kwargs

    assert request["logGroupName"] == LOG_GROUP
    assert request["limit"] == limit
    assert request["filterPattern"] == pattern


@pytest.mark.parametrize(
    "overrides",
    [
        {"log_group": ""},
        {"lookback_minutes": 0},
        {"max_events": 1001},
        {"filter_pattern": ""},
    ],
)
def test_invalid_log_page_request(overrides):

    client = Mock()

    parameters = {
        "client": client,
        "log_group": LOG_GROUP,
        "now": FIXED_TIME,
    }

    parameters.update(overrides)

    with pytest.raises(ValueError):
        fetch_log_page(**parameters)

    client.filter_log_events.assert_not_called()


# ==========================================
# PAGINATION TOKEN TESTS
# ==========================================


def test_first_page_without_token():

    client = Mock()

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    request = client.filter_log_events.call_args.kwargs

    assert "nextToken" not in request


def test_second_page_with_token():

    client = Mock()

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
        next_token="mock-page-2",
    )

    request = client.filter_log_events.call_args.kwargs

    assert request["nextToken"] == "mock-page-2"


def test_pagination_fixed_timestamps():

    client = Mock()

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
        next_token="mock-page-2",
    )

    first, second = [
        call.kwargs
        for call in client.filter_log_events.call_args_list
    ]

    assert first["startTime"] == second["startTime"]
    assert first["endTime"] == second["endTime"]


def test_pagination_request_consistency():

    client = Mock()

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
        next_token="mock-page-2",
    )

    assert client.filter_log_events.call_count == 2

    first, second = [
        call.kwargs
        for call in client.filter_log_events.call_args_list
    ]

    assert first == {
        key: value
        for key, value in second.items()
        if key != "nextToken"
    }


@pytest.mark.parametrize(
    "token",
    ["", "   ", 123, True],
)
def test_invalid_pagination_token(token):

    client = Mock()

    with pytest.raises(ValueError, match="Pagination token"):
        fetch_log_page(
            client,
            LOG_GROUP,
            now=FIXED_TIME,
            next_token=token,
        )

    client.filter_log_events.assert_not_called()


def test_opaque_pagination_token():

    client = Mock()

    token = "opaque-token-123+/="

    fetch_log_page(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
        next_token=token,
    )

    request = client.filter_log_events.call_args.kwargs

    assert request["nextToken"] == token


# ==========================================
# BOUNDED PAGINATION TESTS
# ==========================================

from app.cloudwatch_tools import fetch_cloudwatch_logs


@pytest.fixture
def paginated_retrieval():

    client = Mock()

    events = [
        {"message": f"ERROR Event {number}"}
        for number in range(1, 6)
    ]

    client.filter_log_events.side_effect = [
        {
            "events": events[:2],
            "nextToken": "page-2",
        },
        {
            "events": events[2:4],
            "nextToken": "page-3",
        },
        {
            "events": events[4:],
        },
    ]

    result = fetch_cloudwatch_logs(
        client,
        LOG_GROUP,
        max_events=10,
        now=FIXED_TIME,
    )

    return client, result, events


def test_multi_page_retrieval(paginated_retrieval):

    _, result, _ = paginated_retrieval

    assert result["event_count"] == 5


def test_multi_page_event_order(paginated_retrieval):

    _, result, events = paginated_retrieval

    assert result["events"] == events


def test_multi_page_count(paginated_retrieval):

    _, result, _ = paginated_retrieval

    assert result["pages_fetched"] == 3


def test_multi_page_completion(paginated_retrieval):

    _, result, _ = paginated_retrieval

    assert result["complete"] is True


def test_multi_page_stop_reason(paginated_retrieval):

    _, result, _ = paginated_retrieval

    assert result["stop_reason"] == "exhausted"


def test_multi_page_call_count(paginated_retrieval):

    client, _, _ = paginated_retrieval

    assert client.filter_log_events.call_count == 3


def test_multi_page_remaining_limits(paginated_retrieval):

    client, _, _ = paginated_retrieval

    limits = [
        call.kwargs["limit"]
        for call in client.filter_log_events.call_args_list
    ]

    assert limits == [10, 8, 6]


def test_multi_page_token_sequence(paginated_retrieval):

    client, _, _ = paginated_retrieval

    tokens = [
        call.kwargs.get("nextToken")
        for call in client.filter_log_events.call_args_list
    ]

    assert tokens == [None, "page-2", "page-3"]


def test_multi_page_fixed_window(paginated_retrieval):

    client, _, _ = paginated_retrieval

    windows = {
        (
            call.kwargs["startTime"],
            call.kwargs["endTime"],
        )
        for call in client.filter_log_events.call_args_list
    }

    assert len(windows) == 1


def test_multi_page_window_duration(paginated_retrieval):

    _, result, _ = paginated_retrieval

    assert (
        result["end_time"] - result["start_time"]
        == 60 * 60 * 1000
    )


# ==========================================
# PAGINATION EDGE CASES
# ==========================================


EVENT_A = {"message": "ERROR Event A"}
EVENT_B = {"message": "ERROR Event B"}
EVENT_C = {"message": "ERROR Event C"}


@pytest.mark.parametrize(
    "responses,max_events,max_pages,"
    "expected_count,expected_pages,expected_reason",
    [
        pytest.param(
            [{"events": []}],
            100, 10, 0, 1, "exhausted",
            id="empty-final-page",
        ),
        pytest.param(
            [
                {"events": [], "nextToken": "A"},
                {"events": [EVENT_A, EVENT_B]},
            ],
            100, 10, 2, 2, "exhausted",
            id="empty-intermediate-page",
        ),
        pytest.param(
            [
                {"events": [EVENT_A], "nextToken": "A"},
                {"events": [EVENT_B], "nextToken": "A"},
            ],
            100, 10, 2, 2, "repeated_token",
            id="repeated-token",
        ),
        pytest.param(
            [
                {"events": [EVENT_A], "nextToken": "A"},
                {"events": [EVENT_B], "nextToken": "B"},
                {"events": [EVENT_C], "nextToken": "A"},
            ],
            100, 10, 3, 3, "repeated_token",
            id="circular-token",
        ),
        pytest.param(
            [
                {
                    "events": [EVENT_A, EVENT_B],
                    "nextToken": "A",
                }
            ],
            2, 10, 2, 1, "event_limit",
            id="event-limit-with-next-page",
        ),
        pytest.param(
            [{"events": [EVENT_A, EVENT_B]}],
            2, 10, 2, 1, "exhausted",
            id="exact-limit-without-token",
        ),
        pytest.param(
            [{"events": [EVENT_A, EVENT_B, EVENT_C]}],
            2, 10, 2, 1, "event_limit",
            id="oversized-response",
        ),
        pytest.param(
            [
                {"events": [EVENT_A], "nextToken": "A"},
                {"events": [EVENT_B], "nextToken": "B"},
            ],
            100, 2, 2, 2, "page_limit",
            id="maximum-page-limit",
        ),
        pytest.param(
            [
                {"events": [], "nextToken": "A"},
                {"events": [], "nextToken": "B"},
                {"events": [], "nextToken": "C"},
            ],
            100, 3, 0, 3, "page_limit",
            id="multiple-empty-pages",
        ),
    ],
)
def test_pagination_edge_cases(
    responses,
    max_events,
    max_pages,
    expected_count,
    expected_pages,
    expected_reason,
):

    client = Mock()

    client.filter_log_events.side_effect = responses

    result = fetch_cloudwatch_logs(
        client,
        LOG_GROUP,
        max_events=max_events,
        max_pages=max_pages,
        now=FIXED_TIME,
    )

    assert result["event_count"] == expected_count
    assert len(result["events"]) == expected_count
    assert result["pages_fetched"] == expected_pages
    assert result["stop_reason"] == expected_reason

    assert result["complete"] is (
        expected_reason == "exhausted"
    )

    assert (
        client.filter_log_events.call_count
        == expected_pages
    )

    assert result["event_count"] <= max_events
    assert result["pages_fetched"] <= max_pages


# ==========================================
# PAGINATION LIMIT VALIDATION
# ==========================================


@pytest.mark.parametrize(
    "value",
    [0, -1, 101, "10", True, 1.5],
)
def test_invalid_max_pages(value):

    client = Mock()

    with pytest.raises(ValueError, match="Maximum pages"):
        fetch_cloudwatch_logs(
            client,
            LOG_GROUP,
            max_pages=value,
            now=FIXED_TIME,
        )

    client.filter_log_events.assert_not_called()


@pytest.mark.parametrize(
    "token",
    ["", "   ", 123, True],
)
def test_invalid_returned_pagination_token(token):

    client = Mock()

    client.filter_log_events.return_value = {
        "events": [],
        "nextToken": token,
    }

    with pytest.raises(
        ValueError,
        match="invalid pagination token",
    ):
        fetch_cloudwatch_logs(
            client,
            LOG_GROUP,
            now=FIXED_TIME,
        )

    client.filter_log_events.assert_called_once()


@pytest.mark.parametrize(
    "value",
    [1, 100],
)
def test_valid_max_pages_boundaries(value):

    client = Mock()

    client.filter_log_events.return_value = {
        "events": []
    }

    result = fetch_cloudwatch_logs(
        client,
        LOG_GROUP,
        max_pages=value,
        now=FIXED_TIME,
    )

    assert result["complete"] is True
    assert result["pages_fetched"] == 1
    assert result["stop_reason"] == "exhausted"

    client.filter_log_events.assert_called_once()


# ==========================================
# AWS EXCEPTION HANDLING TESTS
# ==========================================

from botocore.exceptions import (
    ClientError,
    NoCredentialsError,
    PartialCredentialsError,
    EndpointConnectionError,
    ConnectTimeoutError,
    ReadTimeoutError,
)

from app.cloudwatch_tools import (
    classify_cloudwatch_error,
    retrieve_cloudwatch_logs,
)


MOCK_ENDPOINT = "https://mock.example.com"

SENSITIVE_MARKER = "MOCK-SENSITIVE-DATA"


def make_aws_error(code):

    return ClientError(
        {
            "Error": {
                "Code": code,
                "Message": SENSITIVE_MARKER,
            }
        },
        "FilterLogEvents",
    )


@pytest.mark.parametrize(
    "error",
    [
        NoCredentialsError(),
        PartialCredentialsError(
            provider="mock",
            cred_var="mock-secret-key",
        ),
        make_aws_error("ExpiredToken"),
        make_aws_error("AccessDeniedException"),
        make_aws_error("ResourceNotFoundException"),
        make_aws_error("ThrottlingException"),
        EndpointConnectionError(
            endpoint_url=MOCK_ENDPOINT,
        ),
        ConnectTimeoutError(
            endpoint_url=MOCK_ENDPOINT,
        ),
        ReadTimeoutError(
            endpoint_url=MOCK_ENDPOINT,
        ),
        make_aws_error("ServiceUnavailableException"),
    ],
)
def test_aws_exception_propagation(error):

    client = Mock()

    client.filter_log_events.side_effect = error

    with pytest.raises(type(error)) as captured:

        fetch_cloudwatch_logs(
            client,
            LOG_GROUP,
            now=FIXED_TIME,
        )

    assert captured.value is error

    client.filter_log_events.assert_called_once()


def test_mid_pagination_exception_propagation():

    client = Mock()

    error = make_aws_error("AccessDeniedException")

    client.filter_log_events.side_effect = [
        {
            "events": [EVENT_A],
            "nextToken": "page-2",
        },
        error,
    ]

    with pytest.raises(ClientError) as captured:

        fetch_cloudwatch_logs(
            client,
            LOG_GROUP,
            now=FIXED_TIME,
        )

    assert captured.value is error

    assert client.filter_log_events.call_count == 2


# ==========================================
# ERROR CLASSIFICATION TESTS
# ==========================================


@pytest.mark.parametrize(
    "error,category,retryable",
    [
        (
            NoCredentialsError(),
            "authentication",
            False,
        ),
        (
            make_aws_error("ExpiredToken"),
            "authentication",
            False,
        ),
        (
            make_aws_error("AccessDeniedException"),
            "authorization",
            False,
        ),
        (
            make_aws_error("ResourceNotFoundException"),
            "resource",
            False,
        ),
        (
            make_aws_error("ThrottlingException"),
            "throttling",
            True,
        ),
        (
            EndpointConnectionError(
                endpoint_url=MOCK_ENDPOINT,
            ),
            "network",
            True,
        ),
        (
            make_aws_error("ServiceUnavailableException"),
            "service",
            True,
        ),
        (
            ValueError(SENSITIVE_MARKER),
            "validation",
            False,
        ),
        (
            RuntimeError(SENSITIVE_MARKER),
            "unknown",
            False,
        ),
    ],
)
def test_cloudwatch_error_classification(
    error,
    category,
    retryable,
):

    result = classify_cloudwatch_error(error)

    assert set(result) == {
        "category",
        "code",
        "message",
        "recommendation",
        "retryable",
    }

    assert result["category"] == category
    assert result["retryable"] is retryable
    assert result["message"]
    assert result["recommendation"]
    assert SENSITIVE_MARKER not in str(result)
    assert MOCK_ENDPOINT not in str(result)


# ==========================================
# STRUCTURED RETRIEVAL SUCCESS TESTS
# ==========================================


def test_secure_successful_retrieval():

    client = Mock()

    client.filter_log_events.return_value = {
        "events": [EVENT_A],
    }

    result = retrieve_cloudwatch_logs(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    assert result["success"] is True
    assert result["error"] is None
    assert result["data"]["events"] == [EVENT_A]
    assert result["data"]["event_count"] == 1
    assert result["data"]["complete"] is True

    client.filter_log_events.assert_called_once()


def test_secure_empty_retrieval():

    client = Mock()

    client.filter_log_events.return_value = {
        "events": [],
    }

    result = retrieve_cloudwatch_logs(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    assert result["success"] is True
    assert result["error"] is None
    assert result["data"]["events"] == []
    assert result["data"]["event_count"] == 0
    assert result["data"]["complete"] is True


def test_secure_incomplete_retrieval():

    client = Mock()

    client.filter_log_events.return_value = {
        "events": [EVENT_A],
        "nextToken": "page-2",
    }

    result = retrieve_cloudwatch_logs(
        client,
        LOG_GROUP,
        max_events=1,
        now=FIXED_TIME,
    )

    assert result["success"] is True
    assert result["error"] is None
    assert result["data"]["complete"] is False
    assert result["data"]["stop_reason"] == "event_limit"

    client.filter_log_events.assert_called_once()


# ==========================================
# STRUCTURED RETRIEVAL FAILURE TESTS
# ==========================================


@pytest.mark.parametrize(
    "error,category",
    [
        (
            NoCredentialsError(),
            "authentication",
        ),
        (
            make_aws_error("ExpiredToken"),
            "authentication",
        ),
        (
            make_aws_error("AccessDeniedException"),
            "authorization",
        ),
        (
            make_aws_error("ResourceNotFoundException"),
            "resource",
        ),
        (
            make_aws_error("ThrottlingException"),
            "throttling",
        ),
        (
            EndpointConnectionError(
                endpoint_url=MOCK_ENDPOINT,
            ),
            "network",
        ),
        (
            make_aws_error("ServiceUnavailableException"),
            "service",
        ),
        (
            RuntimeError(SENSITIVE_MARKER),
            "unknown",
        ),
    ],
)
def test_secure_structured_failure(
    error,
    category,
):

    client = Mock()

    client.filter_log_events.side_effect = error

    result = retrieve_cloudwatch_logs(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"]["category"] == category

    assert SENSITIVE_MARKER not in str(result)
    assert MOCK_ENDPOINT not in str(result)

    client.filter_log_events.assert_called_once()


def test_secure_invalid_request():

    client = Mock()

    result = retrieve_cloudwatch_logs(
        client,
        "",
        now=FIXED_TIME,
    )

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"]["category"] == "validation"

    client.filter_log_events.assert_not_called()


def test_secure_mid_pagination_failure():

    client = Mock()

    client.filter_log_events.side_effect = [
        {
            "events": [EVENT_A],
            "nextToken": "page-2",
        },
        make_aws_error("AccessDeniedException"),
    ]

    result = retrieve_cloudwatch_logs(
        client,
        LOG_GROUP,
        now=FIXED_TIME,
    )

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"]["category"] == "authorization"

    assert client.filter_log_events.call_count == 2


def test_unknown_error_code_sanitization():

    result = classify_cloudwatch_error(
        make_aws_error("MOCK-SENSITIVE-ERROR-CODE")
    )

    assert result["category"] == "unknown"
    assert result["code"] == "UnknownCloudWatchError"
    assert result["retryable"] is False
    assert "MOCK-SENSITIVE" not in str(result)


# ==========================================
# TARGETED COVERAGE GAP TESTS
# ==========================================


def test_automatic_utc_timestamp():

    before = int(
        datetime.now(timezone.utc).timestamp() * 1000
    )

    start, end = calculate_time_window(60)

    after = int(
        datetime.now(timezone.utc).timestamp() * 1000
    )

    assert type(start) is int
    assert type(end) is int

    assert before <= end <= after

    assert end - start == 60 * 60 * 1000


@pytest.mark.parametrize(
    "code",
    ["", None, 123],
    ids=[
        "empty-error-code",
        "null-error-code",
        "numeric-error-code",
    ],
)
def test_invalid_aws_error_code(code):

    error = make_aws_error(code)

    result = classify_cloudwatch_error(error)

    assert result["category"] == "unknown"
    assert result["code"] == "UnknownCloudWatchError"
    assert result["retryable"] is False

    assert result["message"]
    assert result["recommendation"]

    assert SENSITIVE_MARKER not in str(result)


def test_missing_aws_error_code():

    error = ClientError(
        {
            "Error": {
                "Message": SENSITIVE_MARKER,
            }
        },
        "FilterLogEvents",
    )

    result = classify_cloudwatch_error(error)

    assert result["category"] == "unknown"
    assert result["code"] == "UnknownCloudWatchError"
    assert result["retryable"] is False

    assert SENSITIVE_MARKER not in str(result)


@pytest.mark.parametrize(
    "code",
    [
        "InvalidParameterException",
        "ValidationException",
    ],
)
def test_aws_validation_error_classification(code):

    error = make_aws_error(code)

    result = classify_cloudwatch_error(error)

    assert result["category"] == "validation"
    assert result["code"] == code
    assert result["retryable"] is False

    assert result["message"] == (
        "CloudWatch rejected the request parameters."
    )

    assert result["recommendation"] == (
        "Review the log retrieval configuration."
    )

    assert SENSITIVE_MARKER not in str(result)
