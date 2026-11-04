
from app.models import Incident
from app.investigator import collect_log_evidence
from app.ai_investigator import (
    prepare_ai_input,
    investigate_with_ai
)
from app.report_storage import (
    save_ai_report,
    read_ai_report
)


# Step 1: Create a new incident
incident = Incident(
    incident_id="INC-301",
    service="payment-service",
    severity="high",
    summary="Payment requests are failing"
)

print("\n========== OPSPILOT WORKFLOW ==========")

print("\nStep 1: Incident received")
print("Incident ID:", incident.incident_id)


# Step 2: Collect evidence
evidence_items = collect_log_evidence(incident.service)

print("\nStep 2: Evidence collected")
print("Evidence count:", len(evidence_items))


# Step 3: Prepare AI input
ai_input = prepare_ai_input(incident, evidence_items)


# Step 4: Investigate with AI
print("\nStep 3: AI investigation started")

ai_analysis = investigate_with_ai(ai_input)

print("Root cause:", ai_analysis.root_cause_hypothesis)
print("Confidence:", ai_analysis.confidence)


# Step 5: Save report
print("\nStep 4: Saving report")

saved_path = save_ai_report(
    incident.incident_id,
    ai_analysis
)

print("Report saved:", saved_path)


# Step 6: Read saved report
print("\nStep 5: Reading saved report")

saved_report = read_ai_report(incident.incident_id)

print("Retrieved Incident ID:", saved_report["incident_id"])
print("Report Status:", saved_report["status"])
print("Created At:", saved_report["created_at"])


# Step 7: Verify report
assert saved_report["incident_id"] == incident.incident_id
assert saved_report["ai_investigation"]["root_cause_hypothesis"] == (
    ai_analysis.root_cause_hypothesis
)
assert saved_report["status"] == (
    "completed"
    if ai_analysis.supporting_evidence
    else "insufficient_evidence"
)

print("\nALL WORKFLOW CHECKS PASSED!")
print("======================================")
