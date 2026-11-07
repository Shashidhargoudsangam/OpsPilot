from unittest.mock import patch

import pytest

from app.ai_investigator import investigate_with_ai


def test_invalid_ai_response():

    # Step 1: Supply evidence to reach Ollama
    ai_input = {
        "incident_id": "INC-TEST",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    # Step 2: Create an incomplete AI response
    invalid_response = {
        "message": {
            "content": '{"root_cause_hypothesis": "Test"}'
        }
    }

    # Step 3: Mock Ollama with invalid response
    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=invalid_response
    ):

        # Step 4: Verify validation error handling
        with pytest.raises(
            RuntimeError,
            match="AI returned invalid investigation data"
        ):

            investigate_with_ai(ai_input)