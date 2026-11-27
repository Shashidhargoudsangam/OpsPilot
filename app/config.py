"""Environment-based configuration for OpsPilot."""

import os
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration."""

    mode: Literal["local", "hybrid"]
    aws_region: str
    log_group: str
    report_bucket: str
    routing_mode: Literal["legacy", "auto", "fast", "deep"]
    log_lookback_minutes: int
    max_log_events: int


def load_config() -> AppConfig:
    """Read and validate application environment variables."""

    mode = os.getenv(
        "OPSPILOT_MODE", "local"
    ).strip().lower()

    aws_region = os.getenv(
        "AWS_REGION", "ap-southeast-2"
    ).strip()

    log_group = os.getenv(
        "OPSPILOT_LOG_GROUP", ""
    ).strip()

    report_bucket = os.getenv(
        "OPSPILOT_REPORT_BUCKET", ""
    ).strip()

    routing_mode = os.getenv(
        "OPSPILOT_ROUTING_MODE", "legacy"
    ).strip().lower()

    if mode not in ("local", "hybrid"):
        raise ValueError(
            "Unsupported OpsPilot execution mode."
        )

    if routing_mode not in (
        "legacy", "auto", "fast", "deep"
    ):
        raise ValueError(
            "Unsupported AI routing mode."
        )

    try:
        lookback = int(os.getenv(
            "OPSPILOT_LOG_LOOKBACK_MINUTES", "60"
        ))

        max_events = int(os.getenv(
            "OPSPILOT_MAX_LOG_EVENTS", "100"
        ))

    except ValueError as error:
        raise ValueError(
            "Log limits must be valid integers."
        ) from error

    if not 1 <= lookback <= 1440:
        raise ValueError(
            "Log lookback must be between 1 and 1440 minutes."
        )

    if not 1 <= max_events <= 1000:
        raise ValueError(
            "Maximum log events must be between 1 and 1000."
        )

    if mode == "hybrid":

        if not aws_region:
            raise ValueError(
                "AWS region is required in hybrid mode."
            )

        if not log_group:
            raise ValueError(
                "CloudWatch log group is required in hybrid mode."
            )

        if not report_bucket:
            raise ValueError(
                "S3 report bucket is required in hybrid mode."
            )

    return AppConfig(
        mode=mode,
        aws_region=aws_region,
        log_group=log_group,
        report_bucket=report_bucket,
        routing_mode=routing_mode,
        log_lookback_minutes=lookback,
        max_log_events=max_events,
    )
