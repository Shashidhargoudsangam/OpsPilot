"""CloudWatch log validation and evidence collection."""

from datetime import datetime
from app.cloudwatch_tools import retrieve_cloudwatch_logs
from app.models import Evidence


def validate_cloudwatch_event(event: object) -> None:
    """Validate the fields required for cloud evidence."""

    if not isinstance(event, dict):
        raise ValueError(
            "CloudWatch event must be a dictionary."
        )

    event_id = event.get("eventId")

    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError(
            "CloudWatch event ID must be a nonempty string."
        )

    stream = event.get("logStreamName")

    if not isinstance(stream, str) or not stream.strip():
        raise ValueError(
            "CloudWatch log stream must be a nonempty string."
        )

    timestamp = event.get("timestamp")

    if type(timestamp) is not int or timestamp < 0:
        raise ValueError(
            "CloudWatch timestamp must be a nonnegative integer."
        )

    message = event.get("message")

    if not isinstance(message, str) or not message.strip():
        raise ValueError(
            "CloudWatch message must be a nonempty string."
        )


def cloudwatch_event_to_evidence(event: dict) -> Evidence:
    """Convert a validated CloudWatch event into OpsPilot evidence."""

    validate_cloudwatch_event(event)

    message = event["message"].strip()

    return Evidence(
        source="logs",
        description=message,
        relevant=True,
    )


def normalize_service_name(service: str) -> str:
    """Validate and normalize a requested service name."""

    if not isinstance(service, str) or not service.strip():
        raise ValueError(
            "Service name must be a nonempty string."
        )

    return service.strip().casefold()


def cloudwatch_event_matches_service(
    event: dict,
    service: str,
) -> bool:
    """Check whether a cloud event matches a requested service."""

    normalized_service = normalize_service_name(service)

    validate_cloudwatch_event(event)

    message = event["message"].casefold()

    stream = event["logStreamName"].casefold()

    return (
        normalized_service in message
        or normalized_service in stream
    )


def deduplicate_cloudwatch_events(
    events: list[dict],
) -> list[dict]:
    """Remove duplicate events while preserving their order."""

    if not isinstance(events, list):
        raise ValueError(
            "CloudWatch events must be a list."
        )

    seen_event_ids = set()

    unique_events = []

    for event in events:

        validate_cloudwatch_event(event)

        event_id = event["eventId"]

        if event_id in seen_event_ids:
            continue

        seen_event_ids.add(event_id)

        unique_events.append(event)

    return unique_events


def process_cloudwatch_events(
    events: list[dict],
    service: str,
) -> dict:
    """Process cloud events into service-specific evidence."""

    normalized_service = normalize_service_name(service)

    if not isinstance(events, list):
        raise ValueError(
            "CloudWatch events must be a list."
        )

    valid_events = []
    invalid_count = 0

    for event in events:

        try:
            validate_cloudwatch_event(event)

        except ValueError:
            invalid_count += 1
            continue

        valid_events.append(event)

    unique_events = deduplicate_cloudwatch_events(
        valid_events
    )

    matched_events = [
        event
        for event in unique_events
        if cloudwatch_event_matches_service(
            event,
            normalized_service,
        )
    ]

    evidence_items = [
        cloudwatch_event_to_evidence(event)
        for event in matched_events
    ]

    evidence_metadata = [
        {
            "event_id": event["eventId"],
            "log_stream": event["logStreamName"],
            "timestamp": event["timestamp"],
        }
        for event in matched_events
    ]

    return {
        "service": normalized_service,
        "evidence": evidence_items,
        "evidence_metadata": evidence_metadata,
        "received_count": len(events),
        "valid_count": len(valid_events),
        "invalid_count": invalid_count,
        "unique_count": len(unique_events),
        "duplicate_count": (
            len(valid_events) - len(unique_events)
        ),
        "matched_count": len(matched_events),
        "unmatched_count": (
            len(unique_events) - len(matched_events)
        ),
        "evidence_count": len(evidence_items),
        "processing_complete": invalid_count == 0,
    }


def build_collection_error(
    code: str,
    message: str,
    recommendation: str,
) -> dict:
    """Build safe collection validation error information."""

    return {
        "category": "validation",
        "code": code,
        "message": message,
        "recommendation": recommendation,
        "retryable": False,
    }


def build_collection_failure(
    service: str | None,
    error: dict,
) -> dict:
    """Return a consistent failed collection result."""

    return {
        "success": False,
        "status": "failed",
        "service": service,
        "evidence": [],
        "evidence_metadata": [],
        "evidence_count": 0,
        "complete": False,
        "retrieval": None,
        "processing": None,
        "error": error,
    }


def validate_retrieval_response(
    response: dict,
) -> None:
    """Validate the structured CloudWatch retrieval contract."""

    if not isinstance(response, dict):
        raise ValueError(
            "Retrieval response must be a dictionary."
        )

    required_fields = {
        "success",
        "data",
        "error",
    }

    if not required_fields.issubset(response):
        raise ValueError(
            "Retrieval response fields are missing."
        )

    if type(response["success"]) is not bool:
        raise ValueError(
            "Retrieval success must be a boolean."
        )

    if not response["success"]:

        if response["data"] is not None:
            raise ValueError(
                "Failed retrieval must not contain data."
            )

        error = response["error"]

        if not isinstance(error, dict):
            raise ValueError(
                "Retrieval error must be a dictionary."
            )

        for field in (
            "category",
            "code",
            "message",
            "recommendation",
        ):

            value = error.get(field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "Invalid retrieval error information."
                )

        if type(error.get("retryable")) is not bool:
            raise ValueError(
                "Error retryable must be a boolean."
            )

        return

    if response["error"] is not None:
        raise ValueError(
            "Successful retrieval must not contain an error."
        )

    data = response["data"]

    if not isinstance(data, dict):
        raise ValueError(
            "Retrieval data must be a dictionary."
        )

    required_data_fields = {
        "events",
        "event_count",
        "pages_fetched",
        "complete",
        "stop_reason",
        "start_time",
        "end_time",
    }

    if not required_data_fields.issubset(data):
        raise ValueError(
            "Retrieval data fields are missing."
        )

    if not isinstance(data["events"], list):
        raise ValueError(
            "Retrieved events must be a list."
        )

    for field in (
        "event_count",
        "pages_fetched",
        "start_time",
        "end_time",
    ):

        value = data[field]

        if type(value) is not int or value < 0:
            raise ValueError(
                "Invalid numeric retrieval metadata."
            )

    if data["event_count"] != len(data["events"]):
        raise ValueError(
            "Retrieval event count does not match events."
        )

    if not 1 <= data["pages_fetched"] <= 100:
        raise ValueError(
            "Invalid number of retrieved pages."
        )

    if data["event_count"] > 1000:
        raise ValueError(
            "Retrieved event count exceeds the limit."
        )

    if data["start_time"] >= data["end_time"]:
        raise ValueError(
            "Invalid retrieval time window."
        )

    if type(data["complete"]) is not bool:
        raise ValueError(
            "Retrieval completeness must be a boolean."
        )

    valid_stop_reasons = (
        "exhausted",
        "event_limit",
        "page_limit",
        "repeated_token",
    )

    if data["stop_reason"] not in valid_stop_reasons:
        raise ValueError(
            "Invalid retrieval stop reason."
        )

    if data["complete"] != (
        data["stop_reason"] == "exhausted"
    ):
        raise ValueError(
            "Inconsistent retrieval completeness."
        )


def collect_cloudwatch_evidence(
    client,
    log_group: str,
    service: str,
    lookback_minutes: int = 60,
    max_events: int = 100,
    filter_pattern: str = "ERROR",
    *,
    max_pages: int = 10,
    now: datetime | None = None,
) -> dict:
    """Retrieve cloud logs and collect structured evidence."""

    try:
        normalized_service = normalize_service_name(service)

    except ValueError:
        return build_collection_failure(
            service=None,
            error=build_collection_error(
                code="InvalidServiceName",
                message="Service name is invalid.",
                recommendation=(
                    "Provide a nonempty service name."
                ),
            ),
        )

    retrieval = retrieve_cloudwatch_logs(
        client=client,
        log_group=log_group,
        lookback_minutes=lookback_minutes,
        max_events=max_events,
        filter_pattern=filter_pattern,
        max_pages=max_pages,
        now=now,
    )

    try:
        validate_retrieval_response(retrieval)

    except ValueError:
        return build_collection_failure(
            service=normalized_service,
            error=build_collection_error(
                code="InvalidRetrievalResponse",
                message=(
                    "CloudWatch retrieval returned "
                    "an invalid response."
                ),
                recommendation=(
                    "Review the retrieval response contract."
                ),
            ),
        )

    if not retrieval["success"]:
        return build_collection_failure(
            service=normalized_service,
            error=retrieval["error"],
        )

    data = retrieval["data"]

    processed = process_cloudwatch_events(
        data["events"],
        normalized_service,
    )

    complete = (
        data["complete"]
        and processed["processing_complete"]
    )

    if not complete:
        status = "incomplete"

    elif processed["evidence_count"] == 0:
        status = "empty"

    else:
        status = "completed"

    return {
        "success": True,
        "status": status,
        "service": normalized_service,
        "evidence": processed["evidence"],
        "evidence_metadata": processed["evidence_metadata"],
        "evidence_count": processed["evidence_count"],
        "complete": complete,
        "retrieval": {
            "log_group": log_group.strip(),
            "event_count": data["event_count"],
            "pages_fetched": data["pages_fetched"],
            "complete": data["complete"],
            "stop_reason": data["stop_reason"],
            "start_time": data["start_time"],
            "end_time": data["end_time"],
        },
        "processing": {
            key: value
            for key, value in processed.items()
            if key not in (
                "service",
                "evidence",
                "evidence_metadata",
            )
        },
        "error": None,
    }
