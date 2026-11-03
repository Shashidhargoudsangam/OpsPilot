from unittest.mock import patch

from app.ai_investigator import investigate_with_ai


invalid_response = {
    "message": {
        "content": '{"root_cause_hypothesis": "Test"}'
    }
}

with patch(
    "app.ai_investigator.ollama.chat",
    return_value=invalid_response
):

    try:
        investigate_with_ai({"incident_id": "INC-TEST"})

    except RuntimeError as error:
        print("\nOPSPILOT VALIDATION TEST")
        print("Invalid AI response caught successfully!")
        print(error)