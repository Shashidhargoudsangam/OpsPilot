"""Permanent tests for CloudWatch evidence collection."""

from copy import deepcopy
from datetime import datetime, timezone
from unittest.mock import Mock, call, patch

import pytest

from botocore.exceptions import ClientError

from app.models import Evidence

from app.cloud_evidence import (
    validate_cloudwatch_event,
    cloudwatch_event_to_evidence,
    normalize_service_name,
    cloudwatch_event_matches_service,
    deduplicate_cloudwatch_events,
    process_cloudwatch_events,
    build_collection_error,
    build_collection_failure,
    validate_retrieval_response,
    collect_cloudwatch_evidence,
)


FIXED_NOW = datetime(
    2026, 11, 29, 12, 0,
    tzinfo=timezone.utc,
)

LOG_GROUP = "/opspilot/payment-service"

END_TIME = int(FIXED_NOW.timestamp() * 1000)

START_TIME = END_TIME - 3600000


def make_event(
    event_id="E001",
    stream="payment-server-01",
    message="ERROR Database failed",
    timestamp=END_TIME - 1000,
):
    """Create a synthetic CloudWatch event."""

    return {
        "eventId": event_id,
        "logStreamName": stream,
        "timestamp": timestamp,
        "message": message,
    }


# ==========================================
# GROUP 1A: EVENT VALIDATION
# ==========================================


@pytest.mark.parametrize(
    "event",
    [
        make_event(),
        make_event(timestamp=0),
        make_event(message="ERROR Telugu: నమస్తే"),
        make_event(
            event_id=" E001 ",
            stream=" payment-server ",
            message=" ERROR Database failed ",
        ),
    ],
)
def test_validate_valid_event(event):
    original = deepcopy(event)

    assert validate_cloudwatch_event(event) is None

    assert event == original


@pytest.mark.parametrize(
    "event",
    [None, [], "invalid", 123],
)
def test_validate_invalid_event_structure(event):
    with pytest.raises(ValueError):
        validate_cloudwatch_event(event)


@pytest.mark.parametrize(
    "field,value",
    [
        ("eventId", ""),
        ("eventId", "   "),
        ("eventId", None),
        ("eventId", 123),
        ("logStreamName", ""),
        ("logStreamName", "   "),
        ("logStreamName", None),
        ("logStreamName", 123),
        ("timestamp", -1),
        ("timestamp", "123"),
        ("timestamp", 1.5),
        ("timestamp", True),
        ("timestamp", None),
        ("message", ""),
        ("message", "   "),
        ("message", None),
        ("message", 123),
    ],
)
def test_validate_invalid_event_field(field, value):
    event = make_event()

    event[field] = value

    with pytest.raises(ValueError):
        validate_cloudwatch_event(event)


@pytest.mark.parametrize(
    "field",
    [
        "eventId",
        "logStreamName",
        "timestamp",
        "message",
    ],
)
def test_validate_missing_event_field(field):
    event = make_event()

    del event[field]

    with pytest.raises(ValueError):
        validate_cloudwatch_event(event)


# ==========================================
# GROUP 1B: EVIDENCE CONVERSION
# ==========================================


def test_conversion_returns_evidence():
    result = cloudwatch_event_to_evidence(
        make_event()
    )

    assert isinstance(result, Evidence)


def test_conversion_source():
    result = cloudwatch_event_to_evidence(
        make_event()
    )

    assert result.source == "logs"


def test_conversion_description():
    result = cloudwatch_event_to_evidence(
        make_event()
    )

    assert result.description == (
        "ERROR Database failed"
    )


def test_conversion_relevance():
    result = cloudwatch_event_to_evidence(
        make_event()
    )

    assert result.relevant is True


@pytest.mark.parametrize(
    "message,expected",
    [
        (
            "  ERROR Database failed  ",
            "ERROR Database failed",
        ),
        (
            "\tERROR Gateway timeout\t",
            "ERROR Gateway timeout",
        ),
        (
            "\nERROR Connection failed\n",
            "ERROR Connection failed",
        ),
        (
            " ERROR  Database\tfailed ",
            "ERROR  Database\tfailed",
        ),
        (
            " ERROR నమస్తే\nPayment failed ",
            "ERROR నమస్తే\nPayment failed",
        ),
    ],
)
def test_conversion_message_whitespace(
    message,
    expected,
):
    event = make_event(message=message)

    result = cloudwatch_event_to_evidence(event)

    assert result.description == expected


def test_conversion_preserves_original_event():
    event = make_event(
        message="  ERROR Database failed  "
    )

    original = deepcopy(event)

    cloudwatch_event_to_evidence(event)

    assert event == original


def test_conversion_local_evidence_compatibility():
    cloud_evidence = cloudwatch_event_to_evidence(
        make_event()
    )

    local_evidence = Evidence(
        source="logs",
        description="ERROR Database failed",
        relevant=True,
    )

    assert cloud_evidence.model_dump() == (
        local_evidence.model_dump()
    )


@pytest.mark.parametrize(
    "event",
    [
        None,
        {},
        make_event(message=""),
        make_event(timestamp=-1),
    ],
)
def test_conversion_rejects_invalid_event(event):
    with pytest.raises(ValueError):
        cloudwatch_event_to_evidence(event)

# ==========================================
# GROUP 2: SERVICE FILTERING AND DEDUPLICATION
# ==========================================


@pytest.mark.parametrize(
    "service,expected",
    [
        ("payment", "payment"),
        ("PAYMENT", "payment"),
        ("  Payment  ", "payment"),
        ("Straße", "strasse"),
    ],
)
def test_normalize_valid_service(service, expected):
    assert normalize_service_name(service) == expected


@pytest.mark.parametrize(
    "service",
    ["", "   ", None, 123, True],
)
def test_normalize_invalid_service(service):
    with pytest.raises(ValueError):
        normalize_service_name(service)


@pytest.mark.parametrize(
    "stream,message,service,expected",
    [
        (
            "payment-server",
            "ERROR Database failed",
            "payment",
            True,
        ),
        (
            "server-01",
            "ERROR Payment failed",
            "payment",
            True,
        ),
        (
            "payment-server",
            "ERROR Payment failed",
            "payment",
            True,
        ),
        (
            "PAYMENT-SERVER",
            "ERROR Database failed",
            "payment",
            True,
        ),
        (
            "server-01",
            "ERROR PAYMENT failed",
            "payment",
            True,
        ),
        (
            "payment-server",
            "ERROR Database failed",
            "  Payment  ",
            True,
        ),
        (
            "auth-server",
            "ERROR Login failed",
            "payment",
            False,
        ),
        (
            "inventory-server",
            "ERROR Stock unavailable",
            "payment",
            False,
        ),
        (
            "Straße-server",
            "ERROR Connection failed",
            "STRASSE",
            True,
        ),
        (
            "server-01",
            "ERROR Unknown failure",
            "payment",
            False,
        ),
    ],
)
def test_service_matching(
    stream,
    message,
    service,
    expected,
):
    event = make_event(
        stream=stream,
        message=message,
    )

    assert cloudwatch_event_matches_service(
        event,
        service,
    ) is expected


def test_service_matching_invalid_event():
    with pytest.raises(ValueError):
        cloudwatch_event_matches_service(
            {},
            "payment",
        )


def test_service_matching_invalid_service():
    with pytest.raises(ValueError):
        cloudwatch_event_matches_service(
            make_event(),
            "",
        )


def test_service_matching_preserves_input():
    event = make_event()
    original = deepcopy(event)

    cloudwatch_event_matches_service(
        event,
        "payment",
    )

    assert event == original


@pytest.mark.parametrize(
    "ids,expected_ids",
    [
        ([], []),
        (["A"], ["A"]),
        (["A", "B"], ["A", "B"]),
        (["A", "A"], ["A"]),
        (["A", "A", "A"], ["A"]),
        (["A", "B", "A"], ["A", "B"]),
        (["B", "A", "B"], ["B", "A"]),
        (["A", "B", "C", "A"], ["A", "B", "C"]),
        (["A", "a"], ["A", "a"]),
    ],
)
def test_deduplication_event_ids(
    ids,
    expected_ids,
):
    events = [
        make_event(event_id=value)
        for value in ids
    ]

    result = deduplicate_cloudwatch_events(events)

    assert [
        event["eventId"]
        for event in result
    ] == expected_ids


def test_deduplication_first_event_wins():
    first = make_event(
        event_id="A",
        message="ERROR First failure",
    )

    second = make_event(
        event_id="A",
        message="ERROR Different failure",
    )

    result = deduplicate_cloudwatch_events(
        [first, second]
    )

    assert result == [first]


def test_deduplication_distinct_ids_same_message():
    first = make_event(event_id="A")
    second = make_event(event_id="B")

    result = deduplicate_cloudwatch_events(
        [first, second]
    )

    assert result == [first, second]


def test_deduplication_returns_new_list():
    events = [make_event()]

    result = deduplicate_cloudwatch_events(events)

    assert result == events
    assert result is not events


@pytest.mark.parametrize(
    "events",
    [None, {}, "invalid", (make_event(),)],
)
def test_deduplication_invalid_collection(events):
    with pytest.raises(ValueError):
        deduplicate_cloudwatch_events(events)


@pytest.mark.parametrize(
    "events",
    [
        [None],
        [{}],
        [
            make_event(event_id="A"),
            make_event(event_id="A", message=""),
        ],
    ],
)
def test_deduplication_invalid_event(events):
    with pytest.raises(ValueError):
        deduplicate_cloudwatch_events(events)


def test_deduplication_preserves_original_input():
    events = [
        make_event(event_id="A"),
        make_event(event_id="B"),
        make_event(event_id="A"),
    ]

    original = deepcopy(events)

    deduplicate_cloudwatch_events(events)

    assert events == original

# ==========================================
# GROUP 3: BATCH PROCESSING
# ==========================================


def make_mixed_batch():
    first = make_event(
        event_id="A",
        message="ERROR Database failed",
    )

    second = make_event(
        event_id="B",
        message="ERROR Gateway timeout",
    )

    unrelated = make_event(
        event_id="C",
        stream="auth-server",
        message="ERROR Login failed",
    )

    invalid = make_event(
        event_id="D",
        message="",
    )

    return [
        first,
        second,
        first.copy(),
        unrelated,
        invalid,
    ]


@pytest.mark.parametrize(
    "field,expected",
    [
        ("service", "payment"),
        ("received_count", 5),
        ("valid_count", 4),
        ("invalid_count", 1),
        ("unique_count", 3),
        ("duplicate_count", 1),
        ("matched_count", 2),
        ("unmatched_count", 1),
        ("evidence_count", 2),
        ("processing_complete", False),
    ],
)
def test_batch_processing_counts(field, expected):
    result = process_cloudwatch_events(
        make_mixed_batch(),
        "  PAYMENT  ",
    )

    assert result[field] == expected


def test_batch_processing_evidence_types():
    result = process_cloudwatch_events(
        make_mixed_batch(),
        "payment",
    )

    assert len(result["evidence"]) == 2

    assert all(
        isinstance(item, Evidence)
        for item in result["evidence"]
    )


def test_batch_processing_evidence_content():
    result = process_cloudwatch_events(
        make_mixed_batch(),
        "payment",
    )

    assert [
        item.description
        for item in result["evidence"]
    ] == [
        "ERROR Database failed",
        "ERROR Gateway timeout",
    ]


def test_batch_processing_metadata_ids():
    result = process_cloudwatch_events(
        make_mixed_batch(),
        "payment",
    )

    assert [
        item["event_id"]
        for item in result["evidence_metadata"]
    ] == ["A", "B"]


def test_batch_processing_metadata_integrity():
    events = make_mixed_batch()

    result = process_cloudwatch_events(
        events,
        "payment",
    )

    expected = [
        {
            "event_id": event["eventId"],
            "log_stream": event["logStreamName"],
            "timestamp": event["timestamp"],
        }
        for event in events[:2]
    ]

    assert result["evidence_metadata"] == expected


def test_batch_processing_preserves_input():
    events = make_mixed_batch()

    original = deepcopy(events)

    process_cloudwatch_events(
        events,
        "payment",
    )

    assert events == original


def test_batch_processing_empty_collection():
    result = process_cloudwatch_events(
        [],
        "payment",
    )

    assert result["received_count"] == 0
    assert result["evidence_count"] == 0
    assert result["evidence"] == []
    assert result["evidence_metadata"] == []
    assert result["processing_complete"] is True


def test_batch_processing_all_invalid():
    result = process_cloudwatch_events(
        [None, {}, make_event(message="")],
        "payment",
    )

    assert result["received_count"] == 3
    assert result["invalid_count"] == 3
    assert result["valid_count"] == 0
    assert result["evidence_count"] == 0
    assert result["evidence"] == []
    assert result["processing_complete"] is False


def test_batch_processing_no_service_match():
    events = [
        make_event(
            stream="auth-server",
            message="ERROR Login failed",
        )
    ]

    result = process_cloudwatch_events(
        events,
        "payment",
    )

    assert result["valid_count"] == 1
    assert result["matched_count"] == 0
    assert result["unmatched_count"] == 1
    assert result["evidence_count"] == 0
    assert result["processing_complete"] is True


def test_batch_processing_invalid_collection():
    with pytest.raises(ValueError):
        process_cloudwatch_events(
            None,
            "payment",
        )


def test_batch_processing_invalid_service():
    with pytest.raises(ValueError):
        process_cloudwatch_events(
            [make_event()],
            "",
        )

# ==========================================
# GROUP 4: DEFENSIVE RESPONSE VALIDATION
# ==========================================


def make_success_response():
    return {
        "success": True,
        "data": {
            "events": [make_event()],
            "event_count": 1,
            "pages_fetched": 1,
            "complete": True,
            "stop_reason": "exhausted",
            "start_time": START_TIME,
            "end_time": END_TIME,
        },
        "error": None,
    }


def make_failure_response():
    return {
        "success": False,
        "data": None,
        "error": {
            "category": "authorization",
            "code": "AccessDeniedException",
            "message": "AWS denied access.",
            "recommendation": "Review IAM permissions.",
            "retryable": False,
        },
    }


# ------------------------------------------
# VALID RESPONSES: 6 CASES
# ------------------------------------------


def test_response_validation_valid_success():
    response = make_success_response()

    original = deepcopy(response)

    validate_retrieval_response(response)

    assert response == original


def test_response_validation_valid_failure():
    response = make_failure_response()

    original = deepcopy(response)

    validate_retrieval_response(response)

    assert response == original


def test_response_validation_valid_empty():
    response = make_success_response()

    response["data"]["events"] = []
    response["data"]["event_count"] = 0

    original = deepcopy(response)

    validate_retrieval_response(response)

    assert response == original


@pytest.mark.parametrize(
    "reason",
    [
        "event_limit",
        "page_limit",
        "repeated_token",
    ],
)
def test_response_validation_valid_incomplete(reason):
    response = make_success_response()

    response["data"]["complete"] = False
    response["data"]["stop_reason"] = reason

    original = deepcopy(response)

    validate_retrieval_response(response)

    assert response == original


# ------------------------------------------
# ENVELOPE VALIDATION: 11 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "response",
    [None, [], "invalid", 123],
)
def test_response_validation_invalid_envelope(response):
    with pytest.raises(ValueError):
        validate_retrieval_response(response)


@pytest.mark.parametrize(
    "field",
    ["success", "data", "error"],
)
def test_response_validation_missing_envelope_field(field):
    response = make_success_response()

    del response[field]

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


@pytest.mark.parametrize(
    "value",
    [1, 0, "True", None],
)
def test_response_validation_invalid_success_type(value):
    response = make_success_response()

    response["success"] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


# ------------------------------------------
# FAILURE RESPONSES: 19 CASES
# ------------------------------------------


def test_response_validation_failure_with_data():
    response = make_failure_response()

    response["data"] = {}

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


@pytest.mark.parametrize(
    "value",
    [None, [], "error"],
)
def test_response_validation_invalid_error_object(value):
    response = make_failure_response()

    response["error"] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


@pytest.mark.parametrize(
    "field",
    [
        "category",
        "code",
        "message",
        "recommendation",
    ],
)
@pytest.mark.parametrize(
    "value",
    ["", None, 123],
)
def test_response_validation_invalid_error_field(
    field,
    value,
):
    response = make_failure_response()

    response["error"][field] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


@pytest.mark.parametrize(
    "value",
    [1, "False", None],
)
def test_response_validation_invalid_retryable(value):
    response = make_failure_response()

    response["error"]["retryable"] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


# ------------------------------------------
# SUCCESS RESPONSES: 4 CASES
# ------------------------------------------


def test_response_validation_success_with_error():
    response = make_success_response()

    response["error"] = (
        make_failure_response()["error"]
    )

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


@pytest.mark.parametrize(
    "value",
    [None, [], "invalid"],
)
def test_response_validation_invalid_data(value):
    response = make_success_response()

    response["data"] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


# ------------------------------------------
# MISSING DATA FIELDS: 7 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "field",
    [
        "events",
        "event_count",
        "pages_fetched",
        "complete",
        "stop_reason",
        "start_time",
        "end_time",
    ],
)
def test_response_validation_missing_data_field(field):
    response = make_success_response()

    del response["data"][field]

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


# ------------------------------------------
# INVALID EVENT COLLECTIONS: 4 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "value",
    [None, {}, "invalid", (make_event(),)],
)
def test_response_validation_invalid_events(value):
    response = make_success_response()

    response["data"]["events"] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


# ------------------------------------------
# INVALID NUMERIC METADATA: 16 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "field",
    [
        "event_count",
        "pages_fetched",
        "start_time",
        "end_time",
    ],
)
@pytest.mark.parametrize(
    "value",
    [-1, True, 1.5, "123"],
)
def test_response_validation_invalid_numeric_metadata(
    field,
    value,
):
    response = make_success_response()

    response["data"][field] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


# ------------------------------------------
# METADATA CONSISTENCY: 12 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "field,value",
    [
        ("event_count", 2),
        ("pages_fetched", 0),
        ("pages_fetched", 101),
        ("start_time", END_TIME),
        ("start_time", END_TIME + 1),
        ("complete", "True"),
        ("complete", 1),
        ("stop_reason", "unknown"),
        ("stop_reason", None),
        ("complete", False),
        ("stop_reason", "page_limit"),
    ],
)
def test_response_validation_inconsistent_metadata(
    field,
    value,
):
    response = make_success_response()

    response["data"][field] = value

    with pytest.raises(ValueError):
        validate_retrieval_response(response)


def test_response_validation_excessive_event_count():
    response = make_success_response()

    response["data"]["events"] = [
        make_event()
    ] * 1001

    response["data"]["event_count"] = 1001

    with pytest.raises(ValueError):
        validate_retrieval_response(response)

# ==========================================
# GROUP 5: COLLECTOR INTEGRATION
# ==========================================


def run_collector(client, service="payment", **kwargs):
    return collect_cloudwatch_evidence(
        client=client,
        log_group=LOG_GROUP,
        service=service,
        now=FIXED_NOW,
        **kwargs,
    )


def assert_collection_failure(
    result,
    code,
    category,
    service,
):
    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["complete"] is False
    assert result["service"] == service
    assert result["evidence"] == []
    assert result["evidence_metadata"] == []
    assert result["evidence_count"] == 0
    assert result["retrieval"] is None
    assert result["processing"] is None
    assert result["error"]["code"] == code
    assert result["error"]["category"] == category
    assert result["error"]["retryable"] is False


def assert_collection_success(
    result,
    status,
    count,
    retrieval_complete,
    processing_complete,
    stop_reason,
):
    assert result["success"] is True
    assert result["status"] == status
    assert result["service"] == "payment"
    assert result["evidence_count"] == count
    assert len(result["evidence"]) == count
    assert len(result["evidence_metadata"]) == count

    assert result["retrieval"]["complete"] is (
        retrieval_complete
    )

    assert result["processing"][
        "processing_complete"
    ] is processing_complete

    assert result["retrieval"][
        "stop_reason"
    ] == stop_reason

    assert result["complete"] is (
        retrieval_complete
        and processing_complete
    )

    assert result["error"] is None


# ------------------------------------------
# SUCCESSFUL COLLECTION: 2 CASES
# ------------------------------------------


def test_collector_successful_collection():
    client = Mock()

    event = make_event()

    client.filter_log_events.return_value = {
        "events": [event],
    }

    result = run_collector(
        client,
        service="  PAYMENT  ",
    )

    assert_collection_success(
        result,
        "completed",
        1,
        True,
        True,
        "exhausted",
    )

    assert result["evidence"][0].model_dump() == {
        "source": "logs",
        "description": event["message"],
        "relevant": True,
    }

    assert result["evidence_metadata"] == [
        {
            "event_id": event["eventId"],
            "log_stream": event["logStreamName"],
            "timestamp": event["timestamp"],
        }
    ]

    assert result["retrieval"]["event_count"] == 1
    assert result["retrieval"]["pages_fetched"] == 1
    assert result["retrieval"]["log_group"] == LOG_GROUP


def test_collector_exact_request():
    client = Mock()

    client.filter_log_events.return_value = {
        "events": [make_event()],
    }

    result = run_collector(
        client,
        lookback_minutes=60,
        max_events=100,
        filter_pattern="ERROR",
        max_pages=10,
    )

    assert result["status"] == "completed"

    client.filter_log_events.assert_called_once_with(
        logGroupName=LOG_GROUP,
        startTime=START_TIME,
        endTime=END_TIME,
        filterPattern="ERROR",
        limit=100,
    )

    assert result["retrieval"]["start_time"] == START_TIME
    assert result["retrieval"]["end_time"] == END_TIME


# ------------------------------------------
# INCOMPLETE RETRIEVAL: 4 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "options,reason",
    [
        ({"max_events": 1}, "event_limit"),
        ({"max_pages": 1}, "page_limit"),
    ],
)
def test_collector_retrieval_limit(options, reason):
    client = Mock()

    client.filter_log_events.return_value = {
        "events": [make_event()],
        "nextToken": "page-2",
    }

    result = run_collector(client, **options)

    assert_collection_success(
        result,
        "incomplete",
        1,
        False,
        True,
        reason,
    )

    assert client.filter_log_events.call_count == 1


def test_collector_repeated_token():
    client = Mock()

    client.filter_log_events.side_effect = [
        {
            "events": [make_event(event_id="A")],
            "nextToken": "repeated-token",
        },
        {
            "events": [make_event(event_id="B")],
            "nextToken": "repeated-token",
        },
    ]

    result = run_collector(client)

    assert_collection_success(
        result,
        "incomplete",
        2,
        False,
        True,
        "repeated_token",
    )

    assert client.filter_log_events.call_count == 2


def test_collector_incomplete_without_evidence():
    client = Mock()

    client.filter_log_events.return_value = {
        "events": [],
        "nextToken": "page-2",
    }

    result = run_collector(
        client,
        max_pages=1,
    )

    assert_collection_success(
        result,
        "incomplete",
        0,
        False,
        True,
        "page_limit",
    )

    assert client.filter_log_events.call_count == 1


# ------------------------------------------
# INCOMPLETE PROCESSING: 2 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "include_valid,expected_count",
    [
        (True, 1),
        (False, 0),
    ],
)
def test_collector_malformed_events(
    include_valid,
    expected_count,
):
    client = Mock()

    events = [
        make_event(
            event_id="invalid",
            message="",
        )
    ]

    if include_valid:
        events.insert(0, make_event())

    client.filter_log_events.return_value = {
        "events": events,
    }

    result = run_collector(client)

    assert_collection_success(
        result,
        "incomplete",
        expected_count,
        True,
        False,
        "exhausted",
    )

    assert result["processing"]["invalid_count"] == 1


# ------------------------------------------
# COMPLETE EMPTY COLLECTIONS: 2 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "events",
    [
        [],
        [
            make_event(
                stream="auth-server",
                message="ERROR Login failed",
            )
        ],
    ],
)
def test_collector_complete_empty(events):
    client = Mock()

    client.filter_log_events.return_value = {
        "events": deepcopy(events),
    }

    result = run_collector(client)

    assert_collection_success(
        result,
        "empty",
        0,
        True,
        True,
        "exhausted",
    )


# ------------------------------------------
# AWS FAILURE PROTECTION: 2 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "during_pagination",
    [False, True],
)
def test_collector_aws_permission_failure(
    during_pagination,
):
    client = Mock()

    error = ClientError(
        {
            "Error": {
                "Code": "AccessDeniedException",
                "Message": "Simulated access denied",
            }
        },
        "FilterLogEvents",
    )

    if during_pagination:
        client.filter_log_events.side_effect = [
            {
                "events": [make_event()],
                "nextToken": "page-2",
            },
            error,
        ]
    else:
        client.filter_log_events.side_effect = error

    result = run_collector(client)

    assert_collection_failure(
        result,
        "AccessDeniedException",
        "authorization",
        "payment",
    )

    assert client.filter_log_events.call_count == (
        2 if during_pagination else 1
    )


# ------------------------------------------
# INVALID SERVICE REQUESTS: 5 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "service",
    ["", "   ", None, 123, True],
)
def test_collector_invalid_service(service):
    client = Mock()

    with patch(
        "app.cloud_evidence.retrieve_cloudwatch_logs"
    ) as retrieval:

        result = run_collector(
            client,
            service=service,
        )

        retrieval.assert_not_called()

    assert_collection_failure(
        result,
        "InvalidServiceName",
        "validation",
        None,
    )

    client.filter_log_events.assert_not_called()


# ------------------------------------------
# MALFORMED RETRIEVAL RESPONSES: 6 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        {},
        {
            "success": True,
            "data": None,
            "error": None,
        },
        {
            "success": False,
            "data": None,
            "error": None,
        },
        {
            "success": True,
            "data": {},
            "error": None,
        },
    ],
)
def test_collector_malformed_response(response):
    client = Mock()

    with patch(
        "app.cloud_evidence.retrieve_cloudwatch_logs",
        return_value=deepcopy(response),
    ):
        result = run_collector(client)

    assert_collection_failure(
        result,
        "InvalidRetrievalResponse",
        "validation",
        "payment",
    )

    client.filter_log_events.assert_not_called()

# ==========================================
# GROUP 6: COMPLETE MULTI-PAGE PIPELINE
# ==========================================


@pytest.fixture
def pipeline_scenario():
    first = make_event(
        event_id="A",
        message="ERROR Database connection failed",
    )

    second = make_event(
        event_id="B",
        message="ERROR Gateway timeout",
    )

    third = make_event(
        event_id="C",
        message="ERROR Transaction processing failed",
    )

    unrelated_one = make_event(
        event_id="D",
        stream="auth-server",
        message="ERROR Login failed",
    )

    unrelated_two = make_event(
        event_id="E",
        stream="inventory-server",
        message="ERROR Stock unavailable",
    )

    malformed = make_event(
        event_id="F",
        message="",
    )

    pages = [
        {
            "events": [
                first,
                unrelated_one,
                first.copy(),
            ],
            "nextToken": "page-2",
        },
        {
            "events": [
                second,
                malformed,
                unrelated_two,
            ],
            "nextToken": "page-3",
        },
        {
            "events": [
                second.copy(),
                third,
            ],
        },
    ]

    original = deepcopy(pages)

    client = Mock()

    client.filter_log_events.side_effect = pages

    result = run_collector(
        client,
        service="  PAYMENT  ",
        max_events=100,
        max_pages=10,
    )

    return {
        "result": result,
        "client": client,
        "pages": pages,
        "original": original,
        "matched_events": [
            first,
            second,
            third,
        ],
    }


# ------------------------------------------
# COLLECTION STATUS: 6 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "field,expected",
    [
        ("success", True),
        ("status", "incomplete"),
        ("service", "payment"),
        ("complete", False),
        ("evidence_count", 3),
        ("error", None),
    ],
)
def test_pipeline_collection_status(
    pipeline_scenario,
    field,
    expected,
):
    result = pipeline_scenario["result"]

    assert result[field] == expected


# ------------------------------------------
# RETRIEVAL METADATA: 7 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "field,expected",
    [
        ("log_group", LOG_GROUP),
        ("event_count", 8),
        ("pages_fetched", 3),
        ("complete", True),
        ("stop_reason", "exhausted"),
        ("start_time", START_TIME),
        ("end_time", END_TIME),
    ],
)
def test_pipeline_retrieval_metadata(
    pipeline_scenario,
    field,
    expected,
):
    result = pipeline_scenario["result"]

    assert result["retrieval"][field] == expected


# ------------------------------------------
# PROCESSING METADATA: 9 CASES
# ------------------------------------------


@pytest.mark.parametrize(
    "field,expected",
    [
        ("received_count", 8),
        ("valid_count", 7),
        ("invalid_count", 1),
        ("unique_count", 5),
        ("duplicate_count", 2),
        ("matched_count", 3),
        ("unmatched_count", 2),
        ("evidence_count", 3),
        ("processing_complete", False),
    ],
)
def test_pipeline_processing_metadata(
    pipeline_scenario,
    field,
    expected,
):
    result = pipeline_scenario["result"]

    assert result["processing"][field] == expected


# ------------------------------------------
# EVIDENCE INTEGRITY: 6 CASES
# ------------------------------------------


def test_pipeline_evidence_types(pipeline_scenario):
    evidence = pipeline_scenario["result"]["evidence"]

    assert len(evidence) == 3

    assert all(
        isinstance(item, Evidence)
        for item in evidence
    )


def test_pipeline_evidence_content(pipeline_scenario):
    evidence = pipeline_scenario["result"]["evidence"]

    assert [
        item.description
        for item in evidence
    ] == [
        "ERROR Database connection failed",
        "ERROR Gateway timeout",
        "ERROR Transaction processing failed",
    ]


def test_pipeline_metadata_alignment(pipeline_scenario):
    result = pipeline_scenario["result"]

    assert len(result["evidence"]) == len(
        result["evidence_metadata"]
    ) == 3

    assert [
        item["event_id"]
        for item in result["evidence_metadata"]
    ] == ["A", "B", "C"]


def test_pipeline_metadata_preservation(pipeline_scenario):
    result = pipeline_scenario["result"]

    expected = [
        {
            "event_id": event["eventId"],
            "log_stream": event["logStreamName"],
            "timestamp": event["timestamp"],
        }
        for event in pipeline_scenario["matched_events"]
    ]

    assert result["evidence_metadata"] == expected


def test_pipeline_evidence_source(pipeline_scenario):
    evidence = pipeline_scenario["result"]["evidence"]

    assert all(
        item.source == "logs"
        and item.relevant is True
        for item in evidence
    )


def test_pipeline_preserves_input(pipeline_scenario):
    assert pipeline_scenario["pages"] == (
        pipeline_scenario["original"]
    )


# ------------------------------------------
# PAGINATION REQUESTS: 2 CASES
# ------------------------------------------


def test_pipeline_exact_pagination_requests(
    pipeline_scenario,
):
    client = pipeline_scenario["client"]

    expected = [
        call(
            logGroupName=LOG_GROUP,
            startTime=START_TIME,
            endTime=END_TIME,
            filterPattern="ERROR",
            limit=100,
        ),
        call(
            logGroupName=LOG_GROUP,
            startTime=START_TIME,
            endTime=END_TIME,
            filterPattern="ERROR",
            limit=97,
            nextToken="page-2",
        ),
        call(
            logGroupName=LOG_GROUP,
            startTime=START_TIME,
            endTime=END_TIME,
            filterPattern="ERROR",
            limit=94,
            nextToken="page-3",
        ),
    ]

    assert client.filter_log_events.call_args_list == (
        expected
    )


def test_pipeline_request_count(pipeline_scenario):
    client = pipeline_scenario["client"]

    assert client.filter_log_events.call_count == 3
