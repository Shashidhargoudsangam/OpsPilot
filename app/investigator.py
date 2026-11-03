
from app.log_tools import search_logs
from app.models import Evidence


def collect_log_evidence(service: str) -> list[Evidence]:
    errors = search_logs("ERROR")

    # Keep only errors belonging to the requested service
    service_errors = [
        error
        for error in errors
        if service.lower() in error.lower()
    ]

    evidence_items = []

    for error in service_errors:
        evidence = Evidence(
            source="logs",
            description=error,
            relevant=True,
        )
        evidence_items.append(evidence)

    return evidence_items
