
from app.models import Incident
from app.incident_manager import process_incident
from app.report_storage import list_ai_reports


# Create three different incidents
incidents = [
    Incident(
        incident_id="INC-501",
        service="payment-service",
        severity="high",
        summary="Payment requests are failing"
    ),
    Incident(
        incident_id="INC-502",
        service="authentication-service",
        severity="critical",
        summary="Users cannot log in"
    ),
    Incident(
        incident_id="INC-503",
        service="inventory-service",
        severity="medium",
        summary="Inventory updates are delayed"
    )
]


print("\n========== MULTIPLE INCIDENT TEST ==========")

# Process each incident
for incident in incidents:

    print("\nProcessing:", incident.incident_id)

    try:
        result = process_incident(incident)

        print("Service:", result["service"])
        print("Evidence:", result["evidence_count"])
        print("Status:", result["status"])
        print("Confidence:", result["confidence"])

        print("Incident processed successfully!")

    except Exception as error:
        print("Incident processing failed:", error)


# Verify saved reports
print("\n========== REPORT VERIFICATION ==========")

all_reports = list_ai_reports()

test_ids = {"INC-501", "INC-502", "INC-503"}

new_reports = [
    report for report in all_reports
    if report["incident_id"] in test_ids
]

print("Reports saved:", len(new_reports))

for report in new_reports:
    print(
        report["incident_id"],
        "|",
        report["status"]
    )

assert len(new_reports) == 3, (
    "Expected 3 reports, but found "
    f"{len(new_reports)}"
)

print("\nALL MULTIPLE INCIDENT TESTS PASSED!")
print("==========================================")
