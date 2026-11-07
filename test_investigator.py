
import app.investigator as investigator


def test_collect_log_evidence(monkeypatch):

    sample_logs = [
        "ERROR payment-service Database connection failed",
        "ERROR payment-service HTTP 500",
        "ERROR authentication-service Login failed",
        "INFO payment-service Service started"
    ]

    # Mock search_logs with realistic keyword filtering
    def fake_search_logs(keyword):
        return [
            line for line in sample_logs
            if keyword.lower() in line.lower()
        ]

    monkeypatch.setattr(
        investigator,
        "search_logs",
        fake_search_logs
    )

    # Collect payment-service evidence
    evidence_items = investigator.collect_log_evidence(
        "payment-service"
    )

    # Verify evidence
    assert len(evidence_items) == 2

    assert all(
        item.source == "logs"
        for item in evidence_items
    )

    assert all(
        item.relevant is True
        for item in evidence_items
    )

    assert all(
        "payment-service" in item.description
        for item in evidence_items
    )
