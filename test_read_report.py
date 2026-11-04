
from app.report_storage import read_ai_report


# Test 1: Read an existing report

try:
    report = read_ai_report("INC-201")

    print("\nREPORT RETRIEVAL TEST")
    print("Incident ID:", report["incident_id"])
    print("Created At:", report["created_at"])
    print("Status:", report["status"])

    print("\nRoot Cause:")
    print(
        report["ai_investigation"]["root_cause_hypothesis"]
    )

    print("\nReport retrieved successfully!")

except FileNotFoundError as error:
    print(error)


# Test 2: Read a report that does not exist

try:
    read_ai_report("INC-999")

except FileNotFoundError as error:
    print("\nMISSING REPORT TEST")
    print("Expected error caught successfully!")
    print(error)
