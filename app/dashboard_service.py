"""Dashboard integration with configured incident processing."""

import os
from app.observability import observe_operation

import boto3
from botocore.config import Config

from app.config import load_config
from app.models import Incident
from app.incident_manager import process_routed_incident
from app.report_storage import (
    list_ai_reports,
    read_ai_report,
    validate_report_id
)
from app.evidence_security import redact_sensitive_text
from app.s3_storage import (
    create_s3_client,
    list_reports_safely,
    retrieve_report_safely
)


def sanitize_display(value):
    """Redact recognized sensitive text recursively."""

    if isinstance(value, str):
        return redact_sensitive_text(value)

    if isinstance(value, dict):
        return {
            redact_sensitive_text(str(key)):
                sanitize_display(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            sanitize_display(item)
            for item in value
        ]

    return value


def get_dashboard_config():
    """Load configuration without making cloud requests."""

    return load_config()


def make_dashboard_clients(config, *, cloud_approved=False):
    """Create clients only for explicitly approved cloud actions."""

    if config.mode == "local":
        return None, None

    if config.mode != "hybrid":
        raise ValueError("Unsupported execution mode.")

    if cloud_approved is not True:
        raise ValueError("Cloud operation requires approval.")

    profile = os.getenv("AWS_PROFILE") or None

    session = boto3.Session(
        profile_name=profile
    )

    cloudwatch = session.client(
        "logs",
        region_name=config.aws_region,
        config=Config(
            connect_timeout=5,
            read_timeout=10,
            retries={
                "mode": "standard",
                "total_max_attempts": 3
            }
        )
    )

    s3 = create_s3_client(
        config.aws_region,
        profile_name=profile
    )

    return cloudwatch, s3


@observe_operation("investigation", 4)
def submit_dashboard_incident(
    incident_id,
    service,
    severity,
    summary,
    config,
    *,
    cloud_approved=False
):
    """Validate and investigate an incident."""

    incident = Incident(
        incident_id=incident_id,
        service=service,
        severity=severity,
        summary=summary
    )

    validate_report_id(incident.incident_id)

    if redact_sensitive_text(
        incident.incident_id
    ) != incident.incident_id:
        raise ValueError("Unsafe incident identifier.")

    cloudwatch, s3 = make_dashboard_clients(
        config,
        cloud_approved=cloud_approved
    )

    result = process_routed_incident(
        incident,
        config,
        cloudwatch_client=cloudwatch,
        s3_client=s3
    )

    return sanitize_display(result)


def get_report_client(config, cloud_approved):

    if config.mode != "hybrid":
        raise ValueError("Unsupported cloud report mode.")

    if cloud_approved is not True:
        raise ValueError("Cloud operation requires approval.")

    return create_s3_client(
        config.aws_region,
        profile_name=os.getenv("AWS_PROFILE") or None
    )


@observe_operation("report_listing", 0)
def browse_dashboard_reports(
    config,
    *,
    cloud_approved=False
):
    """Browse reports without automatic cloud requests."""

    if config.mode == "local":

        reports = list_ai_reports()

        return {
            "success": True,
            "status": "completed" if reports else "empty",
            "data": {
                "reports": sanitize_display(reports),
                "report_count": len(reports),
                "complete": True
            },
            "error": None
        }

    client = get_report_client(
        config, cloud_approved
    )

    return sanitize_display(
        list_reports_safely(
            client,
            config.report_bucket,
            max_reports=100,
            max_pages=5
        )
    )


@observe_operation("report_retrieval", 1)
def read_dashboard_report(
    incident_id,
    config,
    *,
    cloud_approved=False
):
    """Retrieve a selected report."""

    validate_report_id(incident_id)

    if redact_sensitive_text(incident_id) != incident_id:
        raise ValueError("Unsafe incident identifier.")

    if config.mode == "local":

        return {
            "success": True,
            "status": "retrieved",
            "data": sanitize_display(
                read_ai_report(incident_id)
            ),
            "error": None
        }

    client = get_report_client(
        config, cloud_approved
    )

    return sanitize_display(
        retrieve_report_safely(
            client,
            config.report_bucket,
            incident_id
        )
    )
