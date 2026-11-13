
import logging
import ollama

from pydantic import ValidationError
from app.models import Incident, Evidence, AIInvestigation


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


def investigate_with_ai(ai_input: dict) -> AIInvestigation:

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

    # Step 2: Prepare the AI prompt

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

    # Step 3: Ask Qwen3 to investigate

    try:

        response = ollama.chat(
            model="qwen3:latest",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            format=AIInvestigation.model_json_schema(),
            options={"temperature": 0}
        )

        # Step 4: Safely extract the AI response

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

        # Step 5: Validate the AI response

        ai_result = AIInvestigation.model_validate_json(
            response_content
        )

        # Step 6: Verify supplied evidence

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

        logger.info(
            "AI investigation completed | Incident: %s",
            incident_id
        )

        return ai_result

    except ollama.ResponseError as error:

        logger.error(
            "Ollama model error | Incident: %s",
            incident_id
        )

        raise RuntimeError(
            f"Ollama model error: {error}"
        ) from error

    except ValidationError as error:

        logger.error(
            "AI response validation failed | Incident: %s",
            incident_id
        )

        raise RuntimeError(
            f"AI returned invalid investigation data: {error}"
        ) from error

    except ollama.RequestError as error:

        logger.error(
            "Ollama connection failed | Incident: %s",
            incident_id
        )

        raise RuntimeError(
            f"Cannot connect to Ollama: {error}"
        ) from error
