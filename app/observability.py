"""Bounded local operational monitoring for OpsPilot."""

import json
import logging
import math
import os
import shutil
import time
import uuid

from collections import Counter
from datetime import datetime, timezone
from functools import wraps
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import RLock
from urllib.request import (
    build_opener,
    ProxyHandler,
    HTTPRedirectHandler
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
EVENT_FILE = PROJECT_ROOT / "logs" / "operations.jsonl"

MAX_LOG_BYTES = 1024 * 1024
BACKUP_COUNT = 3
MAX_RECENT_EVENTS = 1000

OPERATIONS = {
    "investigation",
    "report_listing",
    "report_retrieval"
}

OUTCOMES = {
    "completed",
    "insufficient_evidence",
    "incomplete",
    "failed",
    "rejected",
    "empty",
    "retrieved",
    "not_found",
    "unknown"
}

PERSISTENCE_STATUSES = {
    "saved",
    "duplicate",
    "failed",
    "rejected",
    "outcome_unknown",
    "skipped",
    "not_applicable",
    "unknown"
}

LOCK = RLock()


def allowed_value(value, allowed, default="unknown"):
    """Allow only recognized operational labels."""

    if isinstance(value, str) and value in allowed:
        return value

    return default


from app.runtime_security import (
    secure_directory,
    secure_existing_file,
    secure_runtime_file,
    open_private_file
)


class PrivateRotatingFileHandler(RotatingFileHandler):
    """Use private files for current and rotated logs."""

    def _open(self):
        return open_private_file(
            self.baseFilename,
            "a",
            encoding="utf-8"
        )


def get_event_logger():
    """Configure a dedicated rotating event logger."""

    with LOCK:

        logger = logging.getLogger(
            "opspilot.operations"
        )

        logger.setLevel(logging.INFO)
        logger.propagate = False

        secure_directory(EVENT_FILE.parent)

        for index in range(1, BACKUP_COUNT + 1):
            backup = EVENT_FILE.with_name(
                EVENT_FILE.name + "." + str(index)
            )
            secure_existing_file(backup)

        secure_runtime_file(EVENT_FILE)

        target = str(EVENT_FILE.absolute())

        for handler in list(logger.handlers):

            if getattr(
                handler, "baseFilename", None
            ) == target:

                return logger

            logger.removeHandler(handler)
            handler.close()

        handler = PrivateRotatingFileHandler(
            EVENT_FILE,
            maxBytes=MAX_LOG_BYTES,
            backupCount=BACKUP_COUNT,
            encoding="utf-8"
        )

        handler.setFormatter(
            logging.Formatter("%(message)s")
        )

        logger.addHandler(handler)

        return logger


def record_event(
    operation,
    mode,
    outcome,
    duration_ms,
    *,
    persistence="not_applicable",
    evidence_count=0
):
    """Record metadata without incident text or credentials."""

    if operation not in OPERATIONS:
        raise ValueError("Unsupported operation.")

    if (
        type(duration_ms) not in (int, float)
        or not math.isfinite(duration_ms)
        or duration_ms < 0
    ):
        raise ValueError("Invalid operation duration.")

    if (
        type(evidence_count) is not int
        or not 0 <= evidence_count <= 100
    ):
        evidence_count = 0

    event = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "correlation_id": uuid.uuid4().hex,
        "operation": operation,
        "mode": allowed_value(
            mode, {"local", "hybrid"}
        ),
        "outcome": allowed_value(
            outcome, OUTCOMES
        ),
        "persistence": allowed_value(
            persistence, PERSISTENCE_STATUSES
        ),
        "duration_ms": round(duration_ms, 2),
        "evidence_count": evidence_count
    }

    with LOCK:

        get_event_logger().info(
            json.dumps(
                event,
                allow_nan=False,
                separators=(",", ":")
            )
        )

    return event


def record_safely(*args, **kwargs):
    """Monitoring failures must not break application actions."""

    try:
        return record_event(*args, **kwargs)

    except Exception:
        return None


def observe_operation(operation, config_position):
    """Measure a dashboard service operation."""

    if operation not in OPERATIONS:
        raise ValueError("Unsupported operation.")

    def decorate(function):

        @wraps(function)
        def wrapped(*args, **kwargs):

            config = kwargs.get("config")

            if (
                config is None
                and len(args) > config_position
            ):
                config = args[config_position]

            mode = getattr(
                config, "mode", "unknown"
            )

            started = time.perf_counter()

            outcome = "unknown"
            persistence = "not_applicable"
            evidence_count = 0

            try:

                result = function(*args, **kwargs)

                if isinstance(result, dict):

                    outcome = allowed_value(
                        result.get("status"),
                        OUTCOMES
                    )

                    if operation == "investigation":

                        persistence = allowed_value(
                            result.get(
                                "persistence_status"
                            ),
                            PERSISTENCE_STATUSES
                        )

                        evidence_count = result.get(
                            "evidence_count", 0
                        )

                    elif result.get("success") is False:

                        if outcome not in {
                            "rejected", "not_found"
                        }:
                            outcome = "failed"

                return result

            except ValueError:

                outcome = "rejected"
                raise

            except Exception:

                outcome = "failed"
                raise

            finally:

                record_safely(
                    operation,
                    mode,
                    outcome,
                    (
                        time.perf_counter() - started
                    ) * 1000,
                    persistence=persistence,
                    evidence_count=evidence_count
                )

        return wrapped

    return decorate


def valid_event(event):
    """Validate stored event records before aggregation."""

    if not isinstance(event, dict):
        return False

    fields = {
        "timestamp",
        "correlation_id",
        "operation",
        "mode",
        "outcome",
        "persistence",
        "duration_ms",
        "evidence_count"
    }

    if set(event) != fields:
        return False

    try:

        stamp = datetime.fromisoformat(
            event["timestamp"]
        )

        if stamp.utcoffset() is None:
            return False

        identifier = event["correlation_id"]

        if (
            not isinstance(identifier, str)
            or len(identifier) != 32
            or uuid.UUID(hex=identifier).hex
            != identifier
        ):
            return False

        if event["operation"] not in OPERATIONS:
            return False

        if event["mode"] not in {
            "local", "hybrid", "unknown"
        }:
            return False

        if event["outcome"] not in OUTCOMES:
            return False

        if (
            event["persistence"]
            not in PERSISTENCE_STATUSES
        ):
            return False

        duration = event["duration_ms"]

        if (
            type(duration) not in (int, float)
            or not math.isfinite(duration)
            or duration < 0
        ):
            return False

        count = event["evidence_count"]

        return (
            type(count) is int
            and 0 <= count <= 100
        )

    except (
        ValueError,
        TypeError,
        AttributeError,
        OverflowError
    ):
        return False


def read_recent_events(limit=MAX_RECENT_EVENTS):
    """Read a bounded window of validated operational events."""

    if (
        type(limit) is not int
        or not 1 <= limit <= MAX_RECENT_EVENTS
    ):
        raise ValueError("Invalid monitoring limit.")

    events = []

    with LOCK:

        paths = [EVENT_FILE] + [
            EVENT_FILE.with_name(
                EVENT_FILE.name + "." + str(index)
            )
            for index in range(
                1, BACKUP_COUNT + 1
            )
        ]

        for path in paths:

            if not path.is_file():
                continue

            try:
                with open_private_file(path, "rb") as file:
                    content = file.read(MAX_LOG_BYTES + 1)

            except (OSError, ValueError):
                continue

            if len(content) > MAX_LOG_BYTES:
                continue

            for line in reversed(
                content.splitlines()
            ):

                if len(line) > 4096:
                    continue

                try:
                    event = json.loads(line)

                except (
                    ValueError,
                    UnicodeError,
                    RecursionError
                ):
                    continue

                if valid_event(event):

                    events.append(event)

                    if len(events) >= limit:
                        return list(reversed(events))

    return list(reversed(events))


def summarize_events(events):
    """Calculate metrics for the retained event window."""

    events = [
        event for event in events
        if valid_event(event)
    ]

    investigations = [
        event for event in events
        if event["operation"] == "investigation"
    ]

    durations = sorted(
        event["duration_ms"]
        for event in investigations
    )

    outcomes = Counter(
        event["outcome"]
        for event in investigations
    )

    persistence = Counter(
        event["persistence"]
        for event in investigations
    )

    total = len(investigations)
    completed = outcomes["completed"]

    return {
        "total_operations": len(events),
        "total_investigations": total,
        "completed": completed,
        "failed": outcomes["failed"],
        "rejected": outcomes["rejected"],
        "incomplete": outcomes["incomplete"],
        "insufficient_evidence":
            outcomes["insufficient_evidence"],
        "completion_rate": (
            round(completed / total * 100, 2)
            if total else None
        ),
        "average_duration_ms": (
            round(sum(durations) / total, 2)
            if total else None
        ),
        "p95_duration_ms": (
            durations[
                math.ceil(total * 0.95) - 1
            ]
            if total else None
        ),
        "outcomes": dict(outcomes),
        "persistence": dict(persistence),
        "reports_saved": persistence["saved"],
        "storage_failures": (
            persistence["failed"]
            + persistence["rejected"]
            + persistence["outcome_unknown"]
        )
    }


def monitoring_warnings(metrics):
    """Return advisory warnings for observed conditions."""

    warnings = []

    if metrics["failed"] > 0:
        warnings.append(
            "Failed investigations detected."
        )

    if metrics["rejected"] > 0:
        warnings.append(
            "Rejected investigation requests detected."
        )

    if metrics["storage_failures"] > 0:
        warnings.append(
            "Report persistence problems detected."
        )

    if (
        metrics["total_investigations"] >= 5
        and metrics["completion_rate"] < 80
    ):
        warnings.append(
            "Investigation completion rate is below 80%."
        )

    if (
        metrics["p95_duration_ms"] is not None
        and metrics["p95_duration_ms"] > 60000
    ):
        warnings.append(
            "Investigation p95 latency exceeds 60 seconds."
        )

    return warnings


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(self, *args, **kwargs):
        return None


def check_ollama():
    """Check the default local Ollama endpoint only."""

    try:

        opener = build_opener(
            ProxyHandler({}),
            NoRedirect()
        )

        with opener.open(
            "http://127.0.0.1:11434/api/tags",
            timeout=2
        ) as response:

            return (
                "reachable"
                if response.status == 200
                else "unavailable"
            )

    except Exception:
        return "unavailable"


def get_system_health():
    """Perform local checks without AWS requests."""

    try:

        disk = shutil.disk_usage(PROJECT_ROOT)

        free_gib = round(
            disk.free / (1024 ** 3), 2
        )

        storage = (
            "writable"
            if os.access(
                PROJECT_ROOT, os.W_OK
            )
            else "not_writable"
        )

    except OSError:

        free_gib = None
        storage = "unknown"

    return {
        "application": "running",
        "project_directory": storage,
        "free_disk_gib": free_gib,
        "ollama": check_ollama(),
        "aws": "not_checked"
    }
