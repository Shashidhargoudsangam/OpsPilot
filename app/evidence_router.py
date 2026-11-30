"""Unified evidence routing for OpsPilot."""

from app.investigator import collect_log_evidence
from app.cloud_evidence import collect_cloudwatch_evidence
from app.config import AppConfig
from app.models import Incident


def build_routing_failure(
    mode: str,
    source: str,
    code: str,
    message: str,
    recommendation: str,
    *,
    retryable: bool = False
) -> dict:
    """Build a structured evidence collection failure."""

    return {
        "success": False,
        "mode": mode,
        "source": source,
        "status": "failed",
        "evidence": [],
        "evidence_metadata": [],
        "evidence_count": 0,
        "complete": False,
        "retrieval": None,
        "processing": None,
        "error": {
            "category": "collection",
            "code": code,
            "message": message,
            "recommendation": recommendation,
            "retryable": retryable
        }
    }


def collect_local_evidence(service: str) -> dict:
    """Collect local logs using the unified result format."""

    if not isinstance(service, str) or not service.strip():
        return build_routing_failure(
            mode="local",
            source="local_logs",
            code="InvalidServiceName",
            message="Service name is invalid.",
            recommendation="Provide a nonempty service name."
        )

    try:
        evidence_items = collect_log_evidence(
            service.strip()
        )

    except FileNotFoundError:
        return build_routing_failure(
            mode="local",
            source="local_logs",
            code="LocalLogFileNotFound",
            message="The local log file was not found.",
            recommendation="Verify the local log file exists."
        )

    except OSError:
        return build_routing_failure(
            mode="local",
            source="local_logs",
            code="LocalLogReadError",
            message="The local log file could not be read.",
            recommendation="Check local log file permissions."
        )

    return {
        "success": True,
        "mode": "local",
        "source": "local_logs",
        "status": (
            "completed" if evidence_items else "empty"
        ),
        "evidence": evidence_items,
        "evidence_metadata": [],
        "evidence_count": len(evidence_items),
        "complete": True,
        "retrieval": None,
        "processing": None,
        "error": None
    }


def collect_hybrid_evidence(
    incident: Incident,
    config: AppConfig,
    *,
    cloudwatch_client=None
) -> dict:
    """Collect CloudWatch evidence using an injected client."""

    if cloudwatch_client is None:
        return build_routing_failure(
            mode="hybrid",
            source="cloudwatch",
            code="CloudWatchClientRequired",
            message="A CloudWatch client is required.",
            recommendation=(
                "Provide a configured CloudWatch client."
            )
        )

    result = collect_cloudwatch_evidence(
        client=cloudwatch_client,
        log_group=config.log_group,
        service=incident.service,
        lookback_minutes=config.log_lookback_minutes,
        max_events=config.max_log_events
    )

    return {
        **result,
        "mode": "hybrid",
        "source": "cloudwatch"
    }


def collect_incident_evidence(
    incident: Incident,
    config: AppConfig,
    *,
    cloudwatch_client=None
) -> dict:
    """Route evidence collection using application mode."""

    if config.mode == "local":
        return collect_local_evidence(
            incident.service
        )

    if config.mode == "hybrid":
        return collect_hybrid_evidence(
            incident,
            config,
            cloudwatch_client=cloudwatch_client
        )

    return build_routing_failure(
        mode="unknown",
        source="unknown",
        code="UnsupportedExecutionMode",
        message="The execution mode is unsupported.",
        recommendation="Use local or hybrid mode."
    )
