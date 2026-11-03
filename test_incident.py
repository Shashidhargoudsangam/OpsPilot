from app.models import Incident, Evidence, IncidentReport
from app.models import Incident, Evidence

incident = Incident(
    incident_id="INC-001",
    service="payment-service",
    severity="high",
    summary="Payment requests are failing",
)

evidence = Evidence(
    source="logs",
    description="Payment requests are returning HTTP 500 errors",
    relevant=True,
)

print(incident)
print("\nIncident created successfully!")

print("\nEvidence:")
print(evidence)
print("\nEvidence created successfully!")


report = IncidentReport(
    incident_id="INC-001",
    root_cause_hypothesis="A database connection issue may be causing payment failures",
    evidence=[evidence],
    recommendations=[
        "Check database connectivity",
        "Review recent database errors",
    ],
)

print("\nIncident Report:")
print(report)
print("\nIncident report created successfully!")

try:
    Evidence(
        source="database",
        description="Database connection failed",
        relevant=True,
    )
except Exception as error:
    print("\nInvalid evidence rejected successfully!")
    print(type(error).__name__)