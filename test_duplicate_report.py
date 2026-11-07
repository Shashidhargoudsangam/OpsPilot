import pytest

import app.report_storage as report_storage

from app.models import AIInvestigation


def test_duplicate_report_protection(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create an AI investigation
    test_report = AIInvestigation(
        root_cause_hypothesis="Test database issue",
        supporting_evidence=[
            "Database connection failed"
        ],
        recommendations=[
            "Check database health"
        ],
        confidence="medium",
        uncertainty="Further investigation required"
    )

    # Step 3: Save the first report
    first_path = report_storage.save_ai_report(
        "INC-101",
        test_report
    )

    assert first_path.exists()

    # Step 4: Attempt to save the same incident again
    with pytest.raises(
        FileExistsError,
        match="Report already exists"
    ):
        report_storage.save_ai_report(
            "INC-101",
            test_report
        )

    # Step 5: Verify original report still exists
    saved_report = report_storage.read_ai_report(
        "INC-101"
    )

    assert saved_report["incident_id"] == "INC-101"

    assert (
        saved_report["ai_investigation"]["root_cause_hypothesis"]
        == "Test database issue"
    )

    assert len(list(tmp_path.glob("*.json"))) == 1