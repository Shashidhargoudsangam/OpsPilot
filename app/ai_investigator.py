
import logging
import ollama

from pydantic import ValidationError

from app.models import Incident, Evidence, AIInvestigation
from app.model_selector import route_model, RoutingMode


logger = logging.getLogger(__name__)


def prepare_ai_input(
    incident: Incident,
    evidence_items: list[Evidence]
) -> dict:

    ai_input = {
        "incident_id": incident.incident_id,
        "service": incident.service,
        "severity": incident.severity,
        "summary": incident.summary,
        "evidence": [
            evidence.description
            for evidence in evidence_items
        ]
    }

    return ai_input


def _investigate_with_model(
    model: str,
    prompt: str,
    supplied_evidence: list[str],
    incident_id: str
) -> AIInvestigation:

    # Step 1: Call Ollama

    try:

        response = ollama.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            format=AIInvestigation.model_json_schema(),
            options={"temperature": 0}
        )

    except ollama.RequestError:

        logger.error(
            "Ollama connection failed | Incident: %s",
            incident_id
        )

        raise

    except ollama.ResponseError:

        logger.error(
            "Ollama model error | Incident: %s",
            incident_id
        )

        raise

    # Step 2: Extract AI response safely

    try:

        response_content = response["message"]["content"]

    except (KeyError, TypeError) as error:

        logger.error(
            "Invalid Ollama response structure | Incident: %s",
            incident_id
        )

        raise RuntimeError(
            "Ollama returned an unexpected response structure."
        ) from error

    if not isinstance(response_content, str):

        logger.error(
            "Invalid Ollama response structure | Incident: %s",
            incident_id
        )

        raise RuntimeError(
            "Ollama returned an unexpected response structure."
        )

    # Step 3: Validate AI response using Pydantic

    try:

        ai_result = AIInvestigation.model_validate_json(
            response_content
        )

    except ValidationError:

        logger.error(
            "AI response validation failed | Incident: %s",
            incident_id
        )

        raise

    # Step 4: Verify evidence grounding

    unsupported_evidence = [
        item
        for item in ai_result.supporting_evidence
        if item not in supplied_evidence
    ]

    if unsupported_evidence:

        logger.error(
            "AI returned unsupported evidence | Incident: %s",
            incident_id
        )

        raise RuntimeError(
            "AI cited evidence that was not supplied: "
            f"{unsupported_evidence}"
        )

    return ai_result


def investigate_with_ai(
    ai_input: dict,
    *,
    routing_mode: RoutingMode = "legacy"
) -> AIInvestigation:

    incident_id = ai_input.get("incident_id", "UNKNOWN")

    logger.info(
        "AI investigation started | Incident: %s",
        incident_id
    )

    # Step 1: Check whether evidence is available

    supplied_evidence = ai_input.get("evidence", [])

    if not supplied_evidence:

        logger.warning(
            "No evidence supplied | Incident: %s",
            incident_id
        )

        return AIInvestigation(
            root_cause_hypothesis=(
                "Insufficient evidence to determine "
                "the root cause of this incident."
            ),
            supporting_evidence=[],
            recommendations=[
                "Collect application logs for the affected service.",
                "Check service health and relevant metrics.",
                "Review available runbooks and recent deployment "
                "or configuration changes."
            ],
            confidence="low",
            uncertainty=(
                "No matching evidence was supplied. "
                "The root cause cannot be assessed until "
                "relevant logs, metrics, or runbook information "
                "are collected."
            )
        )

    # Step 2: Select models using intelligent routing

    severity = ai_input.get("severity", "medium")

    decision = route_model(
        severity=severity,
        evidence_count=len(supplied_evidence),
        mode=routing_mode
    )

    primary_model = decision.primary_model
    fallback_model = decision.fallback_model

    logger.info(
        "Routing decision | Incident: %s | Mode: %s | "
        "Evidence count: %s | Reason: %s",
        incident_id,
        decision.mode,
        decision.evidence_count,
        decision.reason
    )

    logger.info(
        "Model routing selected | Incident: %s | "
        "Primary: %s | Fallback: %s",
        incident_id,
        primary_model,
        fallback_model
    )

    # Step 3: Prepare AI investigation prompt

    prompt = f"""
    You are OpsPilot, an AI incident investigator.

    Analyze this incident:

    {ai_input}

    Return an investigation containing:
    1. root_cause_hypothesis
    2. supporting_evidence
    3. recommendations
    4. confidence (low, medium, or high)
    5. uncertainty

    Important rules:
    - Use only the supplied evidence.
    - Do not invent evidence.
    - Copy supporting evidence descriptions exactly
      as they appear in the supplied evidence.
    - Do not paraphrase or create new evidence.
    - Do not claim a hypothesis is confirmed.
    - Explain what still needs verification.
    - Keep confidence proportional to the evidence.
    """

    # Step 4: Try primary model and fallback model

    models_to_try = [
        primary_model,
        fallback_model
    ]

    errors = []

    for attempt, model in enumerate(models_to_try):

        try:

            logger.info(
                "AI model attempt %s | Incident: %s | Model: %s",
                attempt + 1,
                incident_id,
                model
            )

            ai_result = _investigate_with_model(
                model=model,
                prompt=prompt,
                supplied_evidence=supplied_evidence,
                incident_id=incident_id
            )

            logger.info(
                "AI investigation completed | Incident: %s | Model: %s",
                incident_id,
                model
            )

            return ai_result

        except (
            ollama.ResponseError,
            ollama.RequestError,
            ValidationError,
            RuntimeError
        ) as error:

            errors.append(error)

            if attempt == 0:

                logger.warning(
                    "Primary model failed | Incident: %s | "
                    "Model: %s | Trying fallback: %s | Error: %s",
                    incident_id,
                    model,
                    fallback_model,
                    error
                )

            else:

                logger.error(
                    "Fallback model failed | Incident: %s | "
                    "Model: %s | Error: %s",
                    incident_id,
                    model,
                    error
                )

    # Step 5: Both models failed

    logger.error(
        "All AI models failed | Incident: %s",
        incident_id
    )

    primary_error = errors[0]
    fallback_error = errors[1]

    # Preserve specific error messages

    if isinstance(fallback_error, ollama.RequestError):

        message = (
            f"Cannot connect to Ollama: {fallback_error}"
        )

    elif isinstance(fallback_error, ollama.ResponseError):

        message = (
            f"Ollama model error: {fallback_error}"
        )

    elif isinstance(fallback_error, ValidationError):

        message = (
            "AI returned invalid investigation data: "
            f"{fallback_error}"
        )

    else:

        message = (
            "AI investigation failed with both models. "
            f"Primary error: {primary_error}. "
            f"Fallback error: {fallback_error}."
        )

    raise RuntimeError(message) from fallback_error


from app.evidence_security import (
    sanitize_incident,
    sanitize_evidence_batch,
    build_secure_investigation_prompt,
    INVESTIGATION_SECURITY_RULES,
    redact_sensitive_text
)


def investigate_with_secure_ai(
    incident: Incident,
    evidence_items: list[Evidence],
    *,
    routing_mode: RoutingMode = "legacy"
) -> AIInvestigation:
    """Investigate sanitized incident data using local models."""

    safe_incident = sanitize_incident(incident)
    safe_evidence = sanitize_evidence_batch(evidence_items)

    ai_input = prepare_ai_input(
        safe_incident,
        safe_evidence
    )

    prompt = build_secure_investigation_prompt(ai_input)

    prefix = INVESTIGATION_SECURITY_RULES + chr(10) * 2

    payload = prompt[len(prefix):]

    supplied_evidence = ai_input["evidence"]

    decision = route_model(
        severity=safe_incident.severity,
        evidence_count=len(supplied_evidence),
        mode=routing_mode
    )

    if not supplied_evidence:
        return AIInvestigation(
            root_cause_hypothesis=(
                "Insufficient evidence to determine "
                "the root cause of this incident."
            ),
            supporting_evidence=[],
            recommendations=[
                "Collect relevant application logs.",
                "Check service health and metrics."
            ],
            confidence="low",
            uncertainty=(
                "No matching evidence was supplied."
            )
        )

    messages = [
        {
            "role": "system",
            "content": INVESTIGATION_SECURITY_RULES
        },
        {
            "role": "user",
            "content": payload
        }
    ]

    for model in (
        decision.primary_model,
        decision.fallback_model
    ):

        try:
            response = ollama.chat(
                model=model,
                messages=messages,
                format=AIInvestigation.model_json_schema(),
                options={"temperature": 0}
            )

            content = response["message"]["content"]

            if not isinstance(content, str):
                raise RuntimeError("Invalid model response.")

            result = AIInvestigation.model_validate_json(
                content
            )

            if any(
                item not in supplied_evidence
                for item in result.supporting_evidence
            ):
                raise RuntimeError("Unsupported evidence.")

            safe_result = AIInvestigation(
                root_cause_hypothesis=redact_sensitive_text(
                    result.root_cause_hypothesis
                ),
                supporting_evidence=list(
                    result.supporting_evidence
                ),
                recommendations=[
                    redact_sensitive_text(item)
                    for item in result.recommendations
                ],
                confidence=(
                    result.confidence
                    if result.supporting_evidence
                    else "low"
                ),
                uncertainty=redact_sensitive_text(
                    result.uncertainty
                )
            )

            logger.info(
                "Secure AI investigation completed | Model: %s",
                model
            )

            return safe_result

        except (
            ollama.RequestError,
            ollama.ResponseError,
            ValidationError,
            RuntimeError,
            KeyError,
            TypeError
        ):

            logger.warning(
                "Secure AI model attempt failed | Model: %s",
                model
            )

    raise RuntimeError(
        "Secure AI investigation failed with both models."
    ) from None
