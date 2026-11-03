
from app.investigator import collect_log_evidence
from app.models import Incident, IncidentReport


def generate_incident_report(incident: Incident) -> IncidentReport:
    evidence_items = collect_log_evidence(incident.service)

    if evidence_items:
        hypothesis = (
            f"The {incident.service} may have an issue "
            f"related to: {incident.summary}"
        )
    else:
        hypothesis = (
            f"No matching error logs were found for "
            f"{incident.service}. Further investigation is required."
        )

    report = IncidentReport(
        incident_id=incident.incident_id,
        root_cause_hypothesis=hypothesis,
        evidence=evidence_items,
        recommendations=[
            f"Investigate the {incident.service}.",
            "Review the available application logs.",
            "Check related infrastructure and dependencies.",
        ],
    )

    return report
