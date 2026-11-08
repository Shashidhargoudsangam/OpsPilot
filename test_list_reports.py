import app.report_storage as report_storage

from app.models import AIInvestigation


def test_list_ai_reports(tmp_path, monkeypatch):

    # Step 1: Use temporary report storage
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        tmp_path
    )

    # Step 2: Check empty report directory
    reports = report_storage.list_ai_reports()

    assert reports == []

    # Step 3: Create a completed investigation
    completed_report = AIInvestigation(
        root_cause_hypothesis="Database connection failure.",
        supporting_evidence=[
            "Database connection failed"
        ],
        recommendations=[
            "Check database connectivity."
        ],
        confidence="medium",
        uncertainty="Further verification is required."
    )

    # Step 4: Create an insufficient-evidence investigation
    insufficient_report = AIInvestigation(
        root_cause_hypothesis=(
            "Insufficient evidence to determine the root cause."
        ),
        supporting_evidence=[],
        recommendations=[
            "Collect more application logs."
        ],
        confidence="low",
        uncertainty="No matching evidence was supplied."
    )

    # Step 5: Save both reports
    report_storage.save_ai_report(
        "INC-701",
        completed_report
    )

    report_storage.save_ai_report(
        "INC-702",
        insufficient_report
    )

    # Step 6: List reports
    reports = report_storage.list_ai_reports()

    # Step 7: Verify report count
    assert len(reports) == 2

    # Step 8: Verify incident IDs
    incident_ids = {
        report["incident_id"]
        for report in reports
    }

    assert incident_ids == {"INC-701", "INC-702"}

    # Step 9: Verify report statuses
    statuses = {
        report["incident_id"]: report["status"]
        for report in reports
    }

    assert statuses["INC-701"] == "completed"
    assert statuses["INC-702"] == "insufficient_evidence"

    # Step 10: Verify filenames
    filenames = {
        report["filename"]
        for report in reports
    }

    assert filenames == {
        "INC-701.json",
        "INC-702.json"
    }


def test_list_ai_reports_when_directory_missing(
    tmp_path,
    monkeypatch
):
    # Step 1: Create a path that does not exist
    missing_directory = tmp_path / "missing_reports"

    # Step 2: Point report storage to that path
    monkeypatch.setattr(
        report_storage,
        "REPORT_DIR",
        missing_directory
    )

    # Step 3: Verify safe handling
    reports = report_storage.list_ai_reports()

    assert reports == []
    assert not missing_directory.exists()
