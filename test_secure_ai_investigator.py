"""Permanent tests for secure AI investigations."""

import json
from unittest.mock import patch

import ollama
import pytest

from app.models import Incident, Evidence
from app.model_selector import FAST_MODEL, DEEP_MODEL
from app.ai_investigator import investigate_with_secure_ai


@pytest.fixture
def incident():
    return Incident(
        incident_id="INC-AI-001",
        service="payment",
        severity="high",
        summary="Payment service failed."
    )


@pytest.fixture
def evidence():
    return Evidence(
        source="logs",
        description="ERROR Database connection failed",
        relevant=True
    )


def make_response(description, **updates):
    result = {
        "root_cause_hypothesis": "Possible database failure.",
        "supporting_evidence": [description],
        "recommendations": ["Check database connectivity."],
        "confidence": "medium",
        "uncertainty": "Further verification is required."
    }

    result.update(updates)

    return {
        "message": {
            "content": json.dumps(result)
        }
    }


def test_successful_investigation(incident, evidence):
    response = make_response(evidence.description)

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=response
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [evidence]
        )

    assert result.root_cause_hypothesis == (
        "Possible database failure."
    )
    assert result.supporting_evidence == [
        evidence.description
    ]
    assert result.confidence == "medium"
    assert result.recommendations == [
        "Check database connectivity."
    ]

    chat.assert_called_once()

    kwargs = chat.call_args.kwargs

    assert kwargs["options"]["temperature"] == 0
    assert isinstance(kwargs["format"], dict)


def test_input_security(incident, evidence):
    incident = incident.model_copy(
        update={
            "summary": "Payment failed token=DemoPrivate123"
        }
    )

    evidence = evidence.model_copy(
        update={
            "description": "ERROR password=DemoPrivate123"
        }
    )

    safe_description = "ERROR password=[REDACTED]"

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=make_response(safe_description)
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [evidence]
        )

    messages = chat.call_args.kwargs["messages"]

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"

    payload = json.loads(messages[1]["content"])

    assert payload["summary"] == (
        "Payment failed token=[REDACTED]"
    )

    assert payload["evidence"] == [
        safe_description
    ]

    assert "DemoPrivate123" not in str(messages)
    assert "DemoPrivate123" not in str(result)
    assert "DemoPrivate123" in incident.summary
    assert "DemoPrivate123" in evidence.description


def test_output_security(incident, evidence):
    response = make_response(
        evidence.description,
        root_cause_hypothesis="token=DemoPrivate123",
        recommendations=["password=DemoPrivate123"],
        uncertainty="Contact admin@example.com"
    )

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=response
    ):

        result = investigate_with_secure_ai(
            incident,
            [evidence]
        )

    assert result.root_cause_hypothesis == (
        "token=[REDACTED]"
    )

    assert result.recommendations == [
        "password=[REDACTED]"
    ]

    assert result.uncertainty == (
        "Contact [REDACTED]"
    )


@pytest.mark.parametrize(
    "mode,expected",
    [
        ("fast", FAST_MODEL),
        ("deep", DEEP_MODEL),
        ("auto", DEEP_MODEL),
        ("legacy", DEEP_MODEL)
    ]
)
def test_model_routing(
    incident, evidence, mode, expected
):
    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=make_response(
            evidence.description
        )
    ) as chat:

        investigate_with_secure_ai(
            incident,
            [evidence],
            routing_mode=mode
        )

    assert chat.call_args.kwargs["model"] == expected


@pytest.mark.parametrize(
    "bad_response",
    [
        {},
        {"message": {}},
        {"message": {"content": None}},
        {"message": {"content": 123}},
        {"message": {"content": "invalid JSON"}},
        {"message": {"content": "{}"}},
        None
    ]
)
def test_invalid_response_fallback(
    incident, evidence, bad_response
):
    good_response = make_response(
        evidence.description
    )

    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=[bad_response, good_response]
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [evidence],
            routing_mode="fast"
        )

    assert chat.call_count == 2

    models = [
        call.kwargs["model"]
        for call in chat.call_args_list
    ]

    assert models == [FAST_MODEL, DEEP_MODEL]
    assert result.supporting_evidence == [
        evidence.description
    ]


@pytest.mark.parametrize(
    "exception",
    [
        ollama.RequestError("DemoPrivate123"),
        ollama.ResponseError("DemoPrivate123"),
        RuntimeError("DemoPrivate123")
    ]
)
def test_model_exception_fallback(
    incident, evidence, exception
):
    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=[
            exception,
            make_response(evidence.description)
        ]
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [evidence]
        )

    assert chat.call_count == 2
    assert result.supporting_evidence == [
        evidence.description
    ]


def test_both_models_fail(incident, evidence, caplog):
    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=RuntimeError("DemoPrivate123")
    ) as chat:

        with pytest.raises(
            RuntimeError,
            match="Secure AI investigation failed"
        ) as error:

            investigate_with_secure_ai(
                incident,
                [evidence]
            )

    assert chat.call_count == 2
    assert "DemoPrivate123" not in str(error.value)
    assert "DemoPrivate123" not in caplog.text


def test_fabricated_evidence_fallback(
    incident, evidence
):
    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=[
            make_response("Fabricated log message"),
            make_response(evidence.description)
        ]
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [evidence]
        )

    assert chat.call_count == 2
    assert result.supporting_evidence == [
        evidence.description
    ]


def test_unsanitized_evidence_rejected(
    incident, evidence
):
    raw = "ERROR password=DemoPrivate123"
    safe = "ERROR password=[REDACTED]"

    item = evidence.model_copy(
        update={"description": raw}
    )

    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=[
            make_response(raw),
            make_response(safe)
        ]
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [item]
        )

    assert chat.call_count == 2
    assert result.supporting_evidence == [safe]
    assert "DemoPrivate123" not in str(result)


@pytest.mark.parametrize(
    "confidence",
    ["low", "medium", "high"]
)
def test_no_supporting_evidence(
    incident, evidence, confidence
):
    response = make_response(
        evidence.description,
        supporting_evidence=[],
        confidence=confidence
    )

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=response
    ):

        result = investigate_with_secure_ai(
            incident,
            [evidence]
        )

    assert result.supporting_evidence == []
    assert result.confidence == "low"


@pytest.mark.parametrize(
    "mode",
    ["fast", "deep", "auto", "legacy"]
)
def test_empty_evidence(incident, mode):
    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        result = investigate_with_secure_ai(
            incident,
            [],
            routing_mode=mode
        )

    chat.assert_not_called()

    assert result.supporting_evidence == []
    assert result.confidence == "low"
    assert result.recommendations
    assert result.uncertainty


@pytest.mark.parametrize(
    "invalid",
    [None, {}, 123, True]
)
def test_invalid_incident(invalid, evidence):
    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        with pytest.raises(ValueError):

            investigate_with_secure_ai(
                invalid,
                [evidence]
            )

    chat.assert_not_called()


@pytest.mark.parametrize(
    "invalid",
    [None, {}, (), [None], "invalid"]
)
def test_invalid_evidence(incident, invalid):
    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        with pytest.raises(ValueError):

            investigate_with_secure_ai(
                incident,
                invalid
            )

    chat.assert_not_called()


def test_oversized_evidence(incident, evidence):
    item = evidence.model_copy(
        update={"description": "A" * 4001}
    )

    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        with pytest.raises(ValueError):

            investigate_with_secure_ai(
                incident,
                [item]
            )

    chat.assert_not_called()


def test_invalid_routing_mode(incident, evidence):
    with patch(
        "app.ai_investigator.ollama.chat"
    ) as chat:

        with pytest.raises(ValueError):

            investigate_with_secure_ai(
                incident,
                [evidence],
                routing_mode="invalid"
            )

    chat.assert_not_called()
