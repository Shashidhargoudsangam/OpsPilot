"""Permanent tests for configured report storage."""

import copy
import json
from unittest.mock import patch

import pytest

from app.report_storage import (
    validate_report_id,
    save_configured_report,
    read_ai_report
)


@pytest.fixture
def report_dir(tmp_path, monkeypatch):
    directory = tmp_path / "reports"

    monkeypatch.setattr(
        "app.report_storage.REPORT_DIR",
        directory
    )

    return directory


@pytest.fixture
def result():
    return {
        "incident_id": "INC-STORAGE-001",
        "service": "payment",
        "severity": "high",
        "mode": "hybrid",
        "source": "cloudwatch",
        "collection_status": "completed",
        "collection_complete": True,
        "evidence_count": 1,
        "status": "completed",
        "ai_investigation": {
            "root_cause_hypothesis": "Possible database failure.",
            "supporting_evidence": [
                "ERROR Database connection failed"
            ],
            "recommendations": [
                "Check database connectivity."
            ],
            "confidence": "medium",
            "uncertainty": "Further verification required."
        },
        "error": None
    }


@pytest.mark.parametrize(
    "identifier",
    [
        "INC-001",
        "incident_001",
        "A",
        "123",
        "A" * 128
    ]
)
def test_valid_report_id(identifier):
    assert validate_report_id(identifier) == identifier


@pytest.mark.parametrize(
    "identifier",
    [
        "",
        "../outside",
        "/tmp/report",
        "folder/report",
        "folder" + chr(92) + "report",
        ".",
        "..",
        "INC 001",
        "A" * 129,
        None,
        123,
        True,
        "INC" + chr(0),
        "INC" + chr(10),
        "_incident",
        "-incident",
        "incident.json"
    ]
)
def test_invalid_report_id(identifier):
    with pytest.raises(ValueError):
        validate_report_id(identifier)


def test_completed_report(result, report_dir):
    original = copy.deepcopy(result)

    path = save_configured_report(result)

    assert path == report_dir / "INC-STORAGE-001.json"
    assert path.is_file()

    stored = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert stored["status"] == "completed"
    assert stored["mode"] == "hybrid"
    assert stored["source"] == "cloudwatch"
    assert stored["collection_complete"] is True
    assert stored["evidence_count"] == 1
    assert stored["created_at"]
    assert stored["ai_investigation"] == (
        result["ai_investigation"]
    )

    assert read_ai_report(
        result["incident_id"]
    ) == stored

    assert result == original


def test_local_report(result, report_dir):
    result["mode"] = "local"
    result["source"] = "local_logs"

    path = save_configured_report(result)

    stored = json.loads(path.read_text())

    assert stored["mode"] == "local"
    assert stored["source"] == "local_logs"


@pytest.mark.parametrize("count", [0, 1])
def test_incomplete_report(result, report_dir, count):
    result["status"] = "incomplete"
    result["collection_status"] = "incomplete"
    result["collection_complete"] = False
    result["evidence_count"] = count

    analysis = result["ai_investigation"]

    analysis["confidence"] = "low"

    analysis["uncertainty"] = (
        "Evidence collection was incomplete. "
        "Further verification required."
    )

    if count == 0:
        analysis["supporting_evidence"] = []

    path = save_configured_report(result)

    stored = json.loads(path.read_text())

    assert stored["status"] == "incomplete"
    assert stored["collection_complete"] is False
    assert stored["evidence_count"] == count
    assert stored["ai_investigation"]["confidence"] == "low"


@pytest.mark.parametrize(
    "collection_status,count",
    [
        ("empty", 0),
        ("completed", 1)
    ]
)
def test_insufficient_evidence(
    result, report_dir, collection_status, count
):
    result["status"] = "insufficient_evidence"
    result["collection_status"] = collection_status
    result["evidence_count"] = count

    analysis = result["ai_investigation"]

    analysis["supporting_evidence"] = []
    analysis["confidence"] = "low"

    path = save_configured_report(result)

    stored = json.loads(path.read_text())

    assert stored["status"] == "insufficient_evidence"
    assert stored["ai_investigation"]["confidence"] == "low"


def test_duplicate_report(result, report_dir):
    path = save_configured_report(result)

    original = path.read_bytes()

    result["service"] = "different-service"

    with pytest.raises(FileExistsError):
        save_configured_report(result)

    assert path.read_bytes() == original
    assert len(list(report_dir.glob("*.json"))) == 1


@pytest.mark.parametrize(
    "value",
    [None, [], "invalid", 123, True]
)
def test_invalid_result_object(value, report_dir):
    with pytest.raises(ValueError):
        save_configured_report(value)

    assert not report_dir.exists()


@pytest.mark.parametrize(
    "field",
    [
        "incident_id",
        "service",
        "severity",
        "mode",
        "source",
        "collection_status",
        "collection_complete",
        "evidence_count",
        "status",
        "ai_investigation",
        "error"
    ]
)
def test_missing_result_field(result, report_dir, field):
    del result[field]

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


def test_extra_result_field(result, report_dir):
    result["unexpected"] = "invalid"

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("incident_id", "../outside"),
        ("service", None),
        ("service", 123),
        ("service", ""),
        ("service", "   "),
        ("service", "A" * 257),
        ("severity", "invalid"),
        ("mode", None),
        ("mode", "unsupported"),
        ("source", "local_logs"),
        ("collection_complete", 1),
        ("collection_complete", "true"),
        ("evidence_count", True),
        ("evidence_count", -1),
        ("evidence_count", 101),
        ("evidence_count", "1"),
        ("error", {"code": "Failure"}),
        ("status", "failed"),
        ("status", "unknown"),
        ("ai_investigation", None),
        ("ai_investigation", []),
        ("ai_investigation", {})
    ]
)
def test_invalid_result_field(
    result, report_dir, field, value
):
    result[field] = value

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


@pytest.mark.parametrize(
    "updates",
    [
        {"collection_complete": False},
        {"collection_status": "empty"},
        {"collection_status": "incomplete"},
        {"evidence_count": 0},
        {"status": "insufficient_evidence"},
        {"status": "incomplete"}
    ]
)
def test_inconsistent_status(
    result, report_dir, updates
):
    result.update(updates)

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


def test_excessive_supporting_evidence(
    result, report_dir
):
    result["ai_investigation"]["supporting_evidence"] = [
        "ERROR Database failed",
        "ERROR Gateway failed"
    ]

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


@pytest.mark.parametrize(
    "confidence",
    ["medium", "high"]
)
def test_unsupported_confidence(
    result, report_dir, confidence
):
    result["status"] = "insufficient_evidence"

    analysis = result["ai_investigation"]

    analysis["supporting_evidence"] = []
    analysis["confidence"] = confidence

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


def test_incomplete_requires_low_confidence(
    result, report_dir
):
    result["status"] = "incomplete"
    result["collection_status"] = "incomplete"
    result["collection_complete"] = False

    result["ai_investigation"]["uncertainty"] = (
        "Evidence collection was incomplete."
    )

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


def test_incomplete_requires_uncertainty(
    result, report_dir
):
    result["status"] = "incomplete"
    result["collection_status"] = "incomplete"
    result["collection_complete"] = False
    result["ai_investigation"]["confidence"] = "low"

    with pytest.raises(ValueError):
        save_configured_report(result)

    assert not report_dir.exists()


def test_report_redaction(result, report_dir):
    result["service"] = "payment token=DemoPrivate123"

    analysis = result["ai_investigation"]

    analysis["root_cause_hypothesis"] = (
        "Possible failure password=DemoPrivate123"
    )

    analysis["supporting_evidence"] = [
        "ERROR api_key=DemoPrivate123"
    ]

    analysis["recommendations"] = [
        "Review token=DemoPrivate123"
    ]

    analysis["uncertainty"] = (
        "Contact admin@example.com"
    )

    original = copy.deepcopy(result)

    path = save_configured_report(result)

    text = path.read_text()

    assert "DemoPrivate123" not in text
    assert "admin@example.com" not in text
    assert "[REDACTED]" in text
    assert result == original


def test_unsafe_read_identifier(report_dir):
    with pytest.raises(ValueError):
        read_ai_report("../outside")

    assert not report_dir.exists()


def test_partial_write_cleanup(result, report_dir):
    def fail_after_write(data, file, **kwargs):
        file.write("partial report")
        raise OSError("Simulated disk failure")

    with patch(
        "app.report_storage.json.dump",
        side_effect=fail_after_write
    ):

        with pytest.raises(OSError):
            save_configured_report(result)

    assert report_dir.is_dir()
    assert list(report_dir.iterdir()) == []


def test_directory_creation_failure(result, report_dir):
    with patch(
        "app.report_storage.Path.mkdir",
        side_effect=PermissionError("Simulated denial")
    ):

        with pytest.raises(PermissionError):
            save_configured_report(result)

    assert not report_dir.exists()


def test_file_open_failure(result, report_dir):
    report_dir.mkdir()

    with patch(
        "app.report_storage.open_private_file",
        side_effect=PermissionError("Simulated denial")
    ):

        with pytest.raises(PermissionError):
            save_configured_report(result)

    assert list(report_dir.iterdir()) == []
