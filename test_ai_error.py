
import ollama
import pytest

from unittest.mock import patch

from app.ai_investigator import investigate_with_ai


def test_ollama_connection_error():

    ai_input = {
        "incident_id": "INC-TEST",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=ollama.RequestError("Connection refused")
    ):

        with pytest.raises(
            RuntimeError,
            match="Cannot connect to Ollama"
        ):
            investigate_with_ai(ai_input)


def test_ollama_model_response_error():

    ai_input = {
        "incident_id": "TEST-AI-ERROR-002",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "ERROR payment-service Database connection failed"
        ]
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=ollama.ResponseError(
            "Model not found",
            status_code=404
        )
    ):

        with pytest.raises(
            RuntimeError,
            match="Ollama model error: Model not found"
        ):
            investigate_with_ai(ai_input)


def test_unexpected_ollama_response_structure():

    ai_input = {
        "incident_id": "INC-TEST-003",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    unexpected_response = {
        "unexpected": "response"
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=unexpected_response
    ):

        with pytest.raises(
            RuntimeError,
            match="Ollama returned an unexpected response structure"
        ):
            investigate_with_ai(ai_input)


def test_non_string_ollama_response_content():

    ai_input = {
        "incident_id": "INC-TEST-004",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    unexpected_response = {
        "message": {
            "content": 12345
        }
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=unexpected_response
    ):

        with pytest.raises(
            RuntimeError,
            match="Ollama returned an unexpected response structure"
        ):
            investigate_with_ai(ai_input)
