
import json

import app.report_storage as report_storage

from app.models import AIInvestigation


def test_report_metadata_with_evidence(tmp_path, monkeypatch):

    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    investigation = AIInvestigation(
        root_cause_hypothesis="Database connection failure",
        supporting_evidence=[
            "Database connection failed"
        ],
        recommendations=["Check database health"],
        confidence="medium",
        uncertainty="Further investigation required"
    )

    saved_path = report_storage.save_ai_report(
        "TEST-201",
        investigation
    )

    with saved_path.open("r", encoding="utf-8") as file:
        saved_data = json.load(file)

    assert saved_data["incident_id"] == "TEST-201"
    assert saved_data["status"] == "completed"
    assert saved_data["created_at"]
    assert saved_data["ai_investigation"]["confidence"] == "medium"


def test_report_metadata_without_evidence(tmp_path, monkeypatch):

    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    investigation = AIInvestigation(
        root_cause_hypothesis=(
            "Insufficient evidence to determine root cause"
        ),
        supporting_evidence=[],
        recommendations=["Collect application logs"],
        confidence="low",
        uncertainty="No matching evidence was supplied"
    )

    saved_path = report_storage.save_ai_report(
        "TEST-202",
        investigation
    )

    with saved_path.open("r", encoding="utf-8") as file:
        saved_data = json.load(file)

    assert saved_data["incident_id"] == "TEST-202"
    assert saved_data["status"] == "insufficient_evidence"
    assert saved_data["created_at"]
    assert saved_data["ai_investigation"]["confidence"] == "low"
