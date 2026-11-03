
from app.report_generator import generate_incident_report
from app.models import Incident

incident = Incident(
    incident_id="INC-002",
    service="authentication-service",
    severity="high",
    summary="Users are unable to log in",
)

report = generate_incident_report(incident)

print("=" * 50)
print("       OP PILOT INCIDENT REPORT")
print("=" * 50)

print(f"\nIncident ID: {report.incident_id}")
print(f"\nRoot Cause Hypothesis:\n{report.root_cause_hypothesis}")

print("\nEvidence Found:")
for number, item in enumerate(report.evidence, start=1):
    print(f"{number}. {item.description}")

print("\nRecommendations:")
for number, recommendation in enumerate(
    report.recommendations, start=1
):
    print(f"{number}. {recommendation}")

print("\nTotal evidence items:", len(report.evidence))
print("\nReport generated successfully!")
