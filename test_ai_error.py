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