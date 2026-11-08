import ollama
import pytest
from unittest.mock import patch

from app.ai_investigator import investigate_with_ai


def test_ollama_connection_error():

    # Supply evidence so execution reaches Ollama
    ai_input = {
        "incident_id": "INC-TEST",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    # Simulate Ollama connection failure
    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=ollama.RequestError("Connection refused")
    ):

        # Verify that the application handles the error
        with pytest.raises(
            RuntimeError,
            match="Cannot connect to Ollama"
        ):

            investigate_with_ai(ai_input)


def test_ollama_model_response_error():

    # Step 1: Supply evidence to reach Ollama
    ai_input = {
        "incident_id": "TEST-AI-ERROR-002",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "ERROR payment-service Database connection failed"
        ]
    }

    # Step 2: Simulate an Ollama model error
    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=ollama.ResponseError(
            "Model not found",
            status_code=404
        )
    ):

        # Step 3: Verify error handling
        with pytest.raises(
            RuntimeError,
            match="Ollama model error: Model not found"
        ):
            investigate_with_ai(ai_input)
