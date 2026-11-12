import pytest

import app.report_storage as report_storage
from pathlib import Path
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


def test_report_storage_write_failure(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create a sample AI investigation
    test_report = AIInvestigation(
        root_cause_hypothesis="Database issue",
        supporting_evidence=[
            "Database connection failed"
        ],
        recommendations=[
            "Check database health"
        ],
        confidence="medium",
        uncertainty="Further investigation required"
    )

    # Step 3: Simulate a JSON writing failure
    def fake_json_dump(*args, **kwargs):
        raise OSError("Simulated disk writing failure")

    monkeypatch.setattr(
        report_storage.json,
        "dump",
        fake_json_dump
    )

    # Step 4: Verify the storage error propagates
    with pytest.raises(
        OSError,
        match="Simulated disk writing failure"
    ):
        report_storage.save_ai_report(
            "INC-501",
            test_report
        )

    # Step 5: Check whether an incomplete file remains
    report_path = tmp_path / "INC-501.json"

    assert not report_path.exists()


def test_cleanup_failure_preserves_original_error(
    tmp_path,
    monkeypatch
):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Create an AI investigation
    test_report = AIInvestigation(
        root_cause_hypothesis="Database issue",
        supporting_evidence=[
            "Database connection failed"
        ],
        recommendations=[
            "Check database health"
        ],
        confidence="medium",
        uncertainty="Further investigation required"
    )

    # Step 3: Simulate writing failure
    def fake_json_dump(*args, **kwargs):
        raise OSError("Original writing failure")

    monkeypatch.setattr(
        report_storage.json,
        "dump",
        fake_json_dump
    )

    # Step 4: Simulate cleanup failure
    def fake_unlink(self, *args, **kwargs):
        raise OSError("Cleanup failure")

    monkeypatch.setattr(
        Path,
        "unlink",
        fake_unlink
    )

    # Step 5: Verify original error is preserved
    with pytest.raises(
        OSError,
        match="Original writing failure"
    ):
        report_storage.save_ai_report(
            "INC-502",
            test_report
        )

    # Step 6: Verify incomplete file remains
    report_path = tmp_path / "INC-502.json"

    assert report_path.exists()
