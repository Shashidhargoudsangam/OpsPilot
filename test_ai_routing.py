"""Integration tests for intelligent AI model routing."""

import logging

import pytest

import app.ai_investigator as ai_investigator

from app.models import AIInvestigation
from app.model_selector import FAST_MODEL, DEEP_MODEL


ROUTES = [
    ("legacy", DEEP_MODEL, FAST_MODEL),
    ("auto", FAST_MODEL, DEEP_MODEL),
    ("fast", FAST_MODEL, DEEP_MODEL),
    ("deep", DEEP_MODEL, FAST_MODEL),
]


@pytest.fixture
def ai_input():
    return {
        "incident_id": "INC-ROUTING-030",
        "service": "payment-service",
        "severity": "critical",
        "summary": "Payment requests are failing",
        "evidence": [
            "ERROR payment-service Database connection failed"
        ]
    }


@pytest.fixture
def valid_response(ai_input):
    investigation = AIInvestigation(
        root_cause_hypothesis=(
            "Database connectivity may be affecting payments."
        ),
        supporting_evidence=ai_input["evidence"],
        recommendations=[
            "Check database connectivity."
        ],
        confidence="medium",
        uncertainty="Database health requires verification."
    )

    return {
        "message": {
            "content": investigation.model_dump_json()
        }
    }


@pytest.mark.parametrize(
    "mode, primary, fallback",
    ROUTES
)
def test_primary_model_execution(
    monkeypatch,
    ai_input,
    valid_response,
    mode,
    primary,
    fallback
):
    calls = []

    def fake_chat(**kwargs):
        calls.append(kwargs["model"])
        return valid_response

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    result = ai_investigator.investigate_with_ai(
        ai_input,
        routing_mode=mode
    )

    assert calls == [primary]
    assert result.supporting_evidence == ai_input["evidence"]


@pytest.mark.parametrize(
    "mode, primary, fallback",
    ROUTES
)
def test_fallback_after_primary_failure(
    monkeypatch,
    ai_input,
    valid_response,
    mode,
    primary,
    fallback
):
    calls = []

    def fake_chat(**kwargs):
        model = kwargs["model"]
        calls.append(model)

        if model == primary:
            raise RuntimeError("Primary unavailable")

        return valid_response

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    result = ai_investigator.investigate_with_ai(
        ai_input,
        routing_mode=mode
    )

    assert calls == [primary, fallback]
    assert result.supporting_evidence == ai_input["evidence"]


@pytest.mark.parametrize(
    "mode, primary, fallback",
    ROUTES
)
def test_both_models_fail(
    monkeypatch,
    ai_input,
    mode,
    primary,
    fallback
):
    calls = []

    def fake_chat(**kwargs):
        calls.append(kwargs["model"])

        if kwargs["model"] == primary:
            raise RuntimeError("Primary unavailable")

        raise RuntimeError("Fallback unavailable")

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    with pytest.raises(
        RuntimeError,
        match="AI investigation failed with both models"
    ) as error:

        ai_investigator.investigate_with_ai(
            ai_input,
            routing_mode=mode
        )

    assert calls == [primary, fallback]
    assert "Primary unavailable" in str(error.value)
    assert "Fallback unavailable" in str(error.value)


@pytest.mark.parametrize(
    "mode",
    ["legacy", "auto", "fast", "deep"]
)
def test_no_evidence_avoids_ai_execution(
    monkeypatch,
    ai_input,
    mode
):
    def unexpected_chat(**kwargs):
        pytest.fail(
            "Ollama must not run without evidence"
        )

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        unexpected_chat
    )

    ai_input["evidence"] = []

    result = ai_investigator.investigate_with_ai(
        ai_input,
        routing_mode=mode
    )

    assert result.confidence == "low"
    assert result.supporting_evidence == []
    assert "Insufficient evidence" in result.root_cause_hypothesis


@pytest.mark.parametrize(
    "failure_type",
    ["invalid_json", "unsupported_evidence"]
)
def test_validation_failure_triggers_fallback(
    monkeypatch,
    ai_input,
    valid_response,
    failure_type
):
    calls = []

    if failure_type == "invalid_json":
        invalid_response = {
            "message": {
                "content": "Invalid JSON response"
            }
        }
    else:
        investigation = AIInvestigation.model_validate_json(
            valid_response["message"]["content"]
        )

        investigation = investigation.model_copy(
            update={
                "supporting_evidence": [
                    "Invented server failure"
                ]
            }
        )

        invalid_response = {
            "message": {
                "content": investigation.model_dump_json()
            }
        }

    def fake_chat(**kwargs):
        model = kwargs["model"]
        calls.append(model)

        if model == FAST_MODEL:
            return invalid_response

        return valid_response

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    result = ai_investigator.investigate_with_ai(
        ai_input,
        routing_mode="auto"
    )

    assert calls == [FAST_MODEL, DEEP_MODEL]
    assert result.supporting_evidence == ai_input["evidence"]


def test_routing_decision_logging(
    monkeypatch,
    caplog,
    ai_input,
    valid_response
):
    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        lambda **kwargs: valid_response
    )

    with caplog.at_level(
        logging.INFO,
        logger="app.ai_investigator"
    ):
        ai_investigator.investigate_with_ai(
            ai_input,
            routing_mode="auto"
        )

    assert "Routing decision" in caplog.text
    assert "Mode: auto" in caplog.text
    assert "Evidence count: 1" in caplog.text
    assert "Prioritize rapid critical incident triage" in caplog.text
    assert FAST_MODEL in caplog.text
    assert DEEP_MODEL in caplog.text


def test_invalid_mode_prevents_ai_execution(
    monkeypatch,
    ai_input
):
    def unexpected_chat(**kwargs):
        pytest.fail("Invalid routing mode must not execute AI")

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        unexpected_chat
    )

    with pytest.raises(
        ValueError,
        match="Unsupported routing mode"
    ):
        ai_investigator.investigate_with_ai(
            ai_input,
            routing_mode="invalid"
        )


def test_default_legacy_compatibility(
    monkeypatch,
    ai_input,
    valid_response
):
    calls = []

    def fake_chat(**kwargs):
        calls.append(kwargs["model"])
        return valid_response

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    ai_investigator.investigate_with_ai(ai_input)

    assert calls == [DEEP_MODEL]
