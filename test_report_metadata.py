
import json

from app.models import AIInvestigation
from app.report_storage import save_ai_report


# Test 1: Incident with supporting evidence
report_with_evidence = AIInvestigation(
    root_cause_hypothesis="Database connection failure",
    supporting_evidence=["Database connection failed"],
    recommendations=["Check database health"],
    confidence="medium",
    uncertainty="Further investigation required"
)

saved_path = save_ai_report("INC-201", report_with_evidence)

with saved_path.open("r", encoding="utf-8") as file:
    saved_data = json.load(file)

print("\nTEST 1: REPORT WITH EVIDENCE")
print("Incident ID:", saved_data["incident_id"])
print("Created at:", saved_data["created_at"])
print("Status:", saved_data["status"])


# Test 2: Incident without supporting evidence
report_without_evidence = AIInvestigation(
    root_cause_hypothesis="Insufficient evidence to determine root cause",
    supporting_evidence=[],
    recommendations=["Collect application logs"],
    confidence="low",
    uncertainty="No matching evidence was supplied"
)

saved_path = save_ai_report("INC-202", report_without_evidence)

with saved_path.open("r", encoding="utf-8") as file:
    saved_data = json.load(file)

print("\nTEST 2: REPORT WITHOUT EVIDENCE")
print("Incident ID:", saved_data["incident_id"])
print("Created at:", saved_data["created_at"])
print("Status:", saved_data["status"])


print("\nREPORT METADATA TEST COMPLETED")
