from unittest.mock import patch

from app.ai_investigator import investigate_with_ai


# Fake AI response containing unsupported evidence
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


# Evidence actually supplied to OpsPilot
ai_input = {
    "incident_id": "INC-TEST",
    "service": "payment-service",
    "severity": "high",
    "summary": "Payment requests are failing",
    "evidence": [
        "Database connection failed"
    ]
}


# Simulate the AI response
with patch(
    "app.ai_investigator.ollama.chat",
    return_value=fake_response
):
    try:
        investigate_with_ai(ai_input)

    except RuntimeError as error:
        print("\nUNSUPPORTED EVIDENCE TEST")
        print("Expected rejection caught successfully!")
        print(error)

    else:
        print("TEST FAILED: Unsupported evidence was accepted!")