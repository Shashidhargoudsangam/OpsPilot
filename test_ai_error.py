import ollama
from unittest.mock import patch

from app.ai_investigator import investigate_with_ai


# Simulate Ollama connection failure
with patch(
    "app.ai_investigator.ollama.chat",
    side_effect=ollama.RequestError("Connection refused")
):

    try:
        investigate_with_ai({
            "incident_id": "INC-TEST",
            "service": "payment-service",
            "severity": "high",
            "summary": "Payment requests are failing",
            "evidence": []
        })

    except RuntimeError as error:
        print("\nOPSPILOT ERROR HANDLING TEST")
        print("Expected failure caught successfully!")
        print(error)