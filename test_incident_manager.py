
from app.models import Incident
from app.incident_manager import process_incident


# Step 1: Create an incident
incident = Incident(
    incident_id="INC-401",
    service="payment-service",
    severity="high",
    summary="Payment requests are failing"
)

# Step 2: Process the incident
print("\n========== INCIDENT MANAGER TEST ==========")

try:
    result = process_incident(incident)

    # Step 3: Display processing result
    print("\nIncident ID:", result["incident_id"])
    print("Service:", result["service"])
    print("Severity:", result["severity"])
    print("Evidence Count:", result["evidence_count"])
    print("Status:", result["status"])

    print("\nRoot Cause:")
    print(result["root_cause_hypothesis"])

    print("\nConfidence:", result["confidence"])
    print("Report Path:", result["report_path"])

    print("\nINCIDENT MANAGER TEST PASSED!")

except Exception as error:
    print("\nINCIDENT MANAGER TEST FAILED!")
    print("Error:", error)

print("===========================================")
