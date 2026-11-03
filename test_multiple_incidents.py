from app.models import Incident
from app.investigator import collect_log_evidence
from app.ai_investigator import (
    prepare_ai_input,
    investigate_with_ai
)
from app.report_storage import save_ai_report


# Test incidents
incidents = [
    Incident(
        incident_id="INC-101",
        service="payment-service",
        severity="high",
        summary="Payment requests are failing"
    ),
    Incident(
        incident_id="INC-102",
        service="authentication-service",
        severity="critical",
        summary="Users cannot log in"
    ),
    Incident(
        incident_id="INC-103",
        service="inventory-service",
        severity="medium",
        summary="Inventory updates are delayed"
    )
]


for incident in incidents:

    print("\n" + "=" * 50)
    print("Investigating:", incident.incident_id)
    print("Service:", incident.service)
    print("Severity:", incident.severity)

    # Collect evidence
    evidence_items = collect_log_evidence(incident.service)

    print("Evidence collected:", len(evidence_items))

    # Prepare AI input
    ai_input = prepare_ai_input(
        incident,
        evidence_items
    )

    # AI investigation
    try:
        ai_analysis = investigate_with_ai(ai_input)

        # Save report
        saved_path = save_ai_report(
            incident.incident_id,
            ai_analysis
        )

        print("Root cause:", ai_analysis.root_cause_hypothesis)
        print("Confidence:", ai_analysis.confidence)
        print("Report saved:", saved_path)

    except RuntimeError as error:
        print("Investigation failed:", error)

print("\nALL INCIDENT TESTS COMPLETED")