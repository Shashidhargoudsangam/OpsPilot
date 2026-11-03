from app.models import Incident
from app.investigator import collect_log_evidence
from app.report_storage import save_ai_report

from app.ai_investigator import (
    prepare_ai_input,
    investigate_with_ai
)

# Step 1: Create incident
incident = Incident(
    incident_id="INC-002",
service="authentication-service",
severity="high",
summary="Users are unable to log in"
)

# Step 2: Collect evidence
evidence_items = collect_log_evidence(incident.service)

# Step 3: Prepare AI input
ai_input = prepare_ai_input(incident, evidence_items)

# Step 4: Send information to Qwen3
print("\nSending incident to OpsPilot AI...")

ai_analysis = investigate_with_ai(ai_input)

# Step 5: Display AI analysis
print("\n========== STRUCTURED AI REPORT ==========")

print("Root Cause:")
print(ai_analysis.root_cause_hypothesis)

print("\nSupporting Evidence:")
for item in ai_analysis.supporting_evidence:
    print("-", item)

print("\nRecommendations:")
for item in ai_analysis.recommendations:
    print("-", item)

print("\nConfidence:")
print(ai_analysis.confidence)

print("\nUncertainty:")
print(ai_analysis.uncertainty)

print("==========================================")

# Step 6: Save AI report
saved_path = save_ai_report(
    incident.incident_id,
    ai_analysis
)

print("\nReport saved successfully!")
print("File location:", saved_path)