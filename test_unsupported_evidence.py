from unittest.mock import patch

import pytest

from app.ai_investigator import investigate_with_ai


def test_unsupported_ai_evidence():

    # Step 1: Evidence actually supplied to OpsPilot
    ai_input = {
        "incident_id": "INC-TEST",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    # Step 2: Create fake AI response with invented evidence
    fake_response = {
        "message": {
            "content": """
            {
                "root_cause_hypothesis": "Database failure",
                "supporting_evidence": [
                    "Database crashed unexpectedly"
                ],
                "recommendations": [
                    "Check database health"
                ],
                "confidence": "medium",
                "uncertainty": "Further investigation required"
            }
            """
        }
    }

    # Step 3: Mock Ollama
    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=fake_response
    ):

        # Step 4: Verify unsupported evidence is rejected
        with pytest.raises(
            RuntimeError,
            match="AI cited evidence that was not supplied"
        ):

            investigate_with_ai(ai_input)