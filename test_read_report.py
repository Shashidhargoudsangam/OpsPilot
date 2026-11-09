
import app.report_storage as report_storage
import json
import pytest

from app.models import AIInvestigation


def test_read_existing_report(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create a sample AI investigation
    investigation = AIInvestigation(
        root_cause_hypothesis="Database connection failure.",
        supporting_evidence=[
            "Database connection failed."
        ],
        recommendations=[
            "Check database connectivity."
        ],
        confidence="medium",
        uncertainty="Further verification is required."
    )

    # Step 3: Save a report
    report_storage.save_ai_report(
        "TEST-201",
        investigation
    )

    # Step 4: Read the saved report
    report = report_storage.read_ai_report("TEST-201")

    # Step 5: Verify report contents
    assert report["incident_id"] == "TEST-201"
    assert report["status"] == "completed"
    assert "created_at" in report

    assert (
        report["ai_investigation"]["root_cause_hypothesis"]
        == "Database connection failure."
    )


def test_read_missing_report(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Try reading a report that does not exist
    with pytest.raises(
        FileNotFoundError,
        match="Report not found"
    ):
        report_storage.read_ai_report("TEST-999")

def test_read_corrupted_report(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create a corrupted JSON report
    corrupted_file = tmp_path / "TEST-301.json"

    corrupted_file.write_text(
        '{"incident_id": "TEST-301", invalid json',
        encoding="utf-8"
    )

    # Step 3: Verify clear error handling
    with pytest.raises(
        ValueError,
        match="Report contains invalid JSON"
    ):
        report_storage.read_ai_report("TEST-301")