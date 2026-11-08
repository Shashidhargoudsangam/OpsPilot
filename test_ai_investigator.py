
import app.ai_investigator as ai_investigator
import app.report_storage as report_storage

from app.models import Incident, AIInvestigation
from app.investigator import collect_log_evidence
from app.ai_investigator import (
    prepare_ai_input,
    investigate_with_ai
)
from app.report_storage import (
    save_ai_report,
    read_ai_report
)


def test_ai_investigation_without_evidence(
    tmp_path,
    monkeypatch
):
    """Test safe investigation when no evidence exists."""

    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    incident = Incident(
        incident_id="INC-002",
        service="authentication-service",
        severity="high",
        summary="Users are unable to log in"
    )

    evidence_items = collect_log_evidence(
        incident.service
    )

    assert evidence_items == []

    ai_input = prepare_ai_input(
        incident,
        evidence_items
    )

    ai_analysis = investigate_with_ai(ai_input)

    assert ai_analysis.confidence == "low"
    assert ai_analysis.supporting_evidence == []
    assert ai_analysis.root_cause_hypothesis

    saved_path = save_ai_report(
        incident.incident_id,
        ai_analysis
    )

    assert saved_path.exists()
    assert saved_path.parent == tmp_path

    saved_report = read_ai_report(
        incident.incident_id
    )

    assert saved_report["incident_id"] == "INC-002"
    assert saved_report["status"] == "insufficient_evidence"


def test_successful_ai_investigation(monkeypatch):
    """Test a valid AI response using a mocked Ollama call."""

    # Step 1: Prepare supplied evidence
    evidence = [
        "ERROR payment-service Database connection failed"
    ]

    ai_input = {
        "incident_id": "TEST-AI-001",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": evidence
    }

    # Step 2: Prepare a valid AI response
    expected_result = AIInvestigation(
        root_cause_hypothesis=(
            "Database connectivity may be affecting payments."
        ),
        supporting_evidence=evidence,
        recommendations=[
            "Check database connectivity."
        ],
        confidence="high",
        uncertainty="Database health needs further verification."
    )

    # Step 3: Mock Ollama's successful response
    def fake_chat(**kwargs):
        return {
            "message": {
                "content": expected_result.model_dump_json()
            }
        }

    monkeypatch.setattr(
        ai_investigator.ollama,
        "chat",
        fake_chat
    )

    # Step 4: Run AI investigation
    result = investigate_with_ai(ai_input)

    # Step 5: Verify successful investigation
    assert result == expected_result
    assert result.supporting_evidence == evidence
    assert result.confidence == "high"
