
import pytest

import app.ai_investigator as ai_investigator

from app.models import AIInvestigation


def create_valid_response(evidence):
    """Create a valid AI investigation response."""

    result = AIInvestigation(
        root_cause_hypothesis=(
            "Database connectivity may be affecting payments."
        ),
        supporting_evidence=evidence,
        recommendations=[
            "Check database connectivity."
        ],
        confidence="high",
        uncertainty=(
            "Database health needs further verification."
        )
    )

    return {
        "message": {
            "content": result.model_dump_json()
        }
    }


def create_ai_input(severity="high"):
    return {
        "incident_id": "INC-HYBRID-001",
        "service": "payment-service",
        "severity": severity,
        "summary": "Payment requests are failing",
        "evidence": [
            "ERROR payment-service Database connection failed"
        ]
    }


@pytest.mark.parametrize(
    "severity, expected_model",
    [
        ("critical", "qwen3:latest"),
        ("high", "qwen3:latest"),
        ("medium", "llama3.2:3b"),
        ("low", "llama3.2:3b"),
    ]
)
def test_primary_model_selected_by_severity(
    monkeypatch,
    severity,
    expected_model
):
    """Verify the correct primary model is selected."""

    calls = []

    def fake_chat(**kwargs):
        calls.append(kwargs["model"])

        return create_valid_response(
            create_ai_input(severity)["evidence"]
        )

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    result = ai_investigator.investigate_with_ai(
        create_ai_input(severity)
    )

    assert result.supporting_evidence == (
        create_ai_input(severity)["evidence"]
    )

    assert calls == [expected_model]


def test_fallback_model_used_when_primary_fails(monkeypatch):
    """Verify fallback model runs when primary model fails."""

    calls = []

    evidence = create_ai_input()["evidence"]

    def fake_chat(**kwargs):
        model = kwargs["model"]
        calls.append(model)

        if model == "qwen3:latest":
            raise RuntimeError("Primary model failed")

        return create_valid_response(evidence)

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    result = ai_investigator.investigate_with_ai(
        create_ai_input("high")
    )

    assert calls == [
        "qwen3:latest",
        "llama3.2:3b"
    ]

    assert result.supporting_evidence == evidence


def test_both_models_failing_raises_error(monkeypatch):
    """Verify an error is raised when both models fail."""

    calls = []

    def fake_chat(**kwargs):
        calls.append(kwargs["model"])

        raise RuntimeError("Model unavailable")

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    with pytest.raises(
        RuntimeError,
        match="AI investigation failed with both models"
    ):
        ai_investigator.investigate_with_ai(
            create_ai_input("high")
        )

    assert calls == [
        "qwen3:latest",
        "llama3.2:3b"
    ]
