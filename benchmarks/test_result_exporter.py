"""Tests for benchmark JSON and CSV exports."""

import csv
import json

from benchmarks.result_exporter import (
    export_results_csv,
    export_results_json,
)


def test_json_export(tmp_path):
    """JSON export should preserve benchmark data."""

    results = [
        {
            "model": "llama3.2:3b",
            "case_id": "BENCH-001",
            "quality_evaluation": {
                "overall_quality_score": 90.0
            },
        }
    ]

    output = tmp_path / "reports" / "results.json"

    saved_path = export_results_json(results, str(output))

    assert saved_path == str(output)
    assert output.exists()

    with output.open(encoding="utf-8") as file:
        loaded = json.load(file)

    assert loaded == results


def test_csv_export(tmp_path):
    """CSV export should flatten benchmark results."""

    results = [
        {
            "model": "llama3.2:3b",
            "case_id": "BENCH-001",
            "quality_status": "evaluated",
            "quality_evaluation": {
                "overall_quality_score": 90.0
            },
            "schema_valid": True,
            "execution_type": "llm",
            "error": None,
        }
    ]

    output = tmp_path / "reports" / "results.csv"

    saved_path = export_results_csv(results, str(output))

    assert saved_path == str(output)
    assert output.exists()

    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["model"] == "llama3.2:3b"
    assert rows[0]["quality_score"] == "90.0"
    assert rows[0]["case_id"] == "BENCH-001"


def test_csv_export_without_quality(tmp_path):
    """Failed investigations should not crash CSV export."""

    results = [
        {
            "model": "qwen3:latest",
            "case_id": "BENCH-002",
            "quality_status": "not_evaluated",
            "quality_evaluation": None,
            "schema_valid": False,
            "execution_type": "llm",
            "error": "Model unavailable",
        }
    ]

    output = tmp_path / "failed.csv"

    export_results_csv(results, str(output))

    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["quality_score"] == ""
    assert rows[0]["error"] == "Model unavailable"


def test_csv_export_enhanced_fields(tmp_path):
    """All enhanced benchmark fields should be exported."""

    results = [{
        "model": "llama3.2:3b",
        "case_id": "BENCH-001",
        "repeat_number": 1,
        "title": "Database connection failure",
        "response_time_seconds": 2.856,
        "schema_valid": True,
        "evidence_grounded": True,
        "unsupported_evidence": [],
        "execution_type": "llm",
        "quality_status": "evaluated",
        "quality_evaluation": {
            "overall_quality_score": 90.0,
            "quality_gate_passed": True,
        },
        "validation_error": None,
        "error": None,
    }]

    output = tmp_path / "enhanced.csv"

    export_results_csv(results, str(output))

    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    row = rows[0]

    assert len(row) == 14
    assert row["repeat_number"] == "1"
    assert row["title"] == "Database connection failure"
    assert row["response_time_seconds"] == "2.856"
    assert row["evidence_grounded"] == "True"
    assert row["unsupported_evidence_count"] == "0"
    assert row["quality_gate_passed"] == "True"
    assert row["validation_error"] == ""


def test_csv_export_repeated_runs(tmp_path):
    """Repeated executions should remain individually identifiable."""

    results = [
        {
            "model": "llama3.2:3b",
            "case_id": "BENCH-001",
            "repeat_number": number,
            "response_time_seconds": duration,
        }
        for number, duration in enumerate(
            [6.228, 3.0, 2.856], start=1
        )
    ]

    output = tmp_path / "repeated.csv"

    export_results_csv(results, str(output))

    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 3

    assert [
        row["repeat_number"] for row in rows
    ] == ["1", "2", "3"]

    assert [
        float(row["response_time_seconds"]) for row in rows
    ] == [6.228, 3.0, 2.856]


def test_csv_export_missing_optional_fields(tmp_path):
    """Missing information should remain blank, not become zero."""

    results = [{
        "model": "test-model",
        "case_id": "BENCH-001",
    }]

    output = tmp_path / "missing.csv"

    export_results_csv(results, str(output))

    with output.open(newline="", encoding="utf-8") as file:
        row = next(csv.DictReader(file))

    optional_fields = [
        "repeat_number",
        "title",
        "response_time_seconds",
        "evidence_grounded",
        "unsupported_evidence_count",
        "quality_gate_passed",
        "validation_error",
    ]

    for field in optional_fields:
        assert row[field] == ""


def test_csv_export_failed_investigation_details(tmp_path):
    """Failure and quality diagnostics should be preserved."""

    results = [
        {
            "model": "test-model",
            "case_id": "BENCH-001",
            "repeat_number": 2,
            "response_time_seconds": 1.5,
            "schema_valid": False,
            "evidence_grounded": False,
            "quality_status": "not_evaluated",
            "quality_evaluation": None,
            "validation_error": "Invalid JSON response",
            "error": None,
        },
        {
            "model": "test-model",
            "case_id": "BENCH-001",
            "repeat_number": 3,
            "schema_valid": True,
            "evidence_grounded": False,
            "unsupported_evidence": [
                "Unsupported log A",
                "Unsupported log B",
            ],
            "quality_status": "evaluated",
            "quality_evaluation": {
                "overall_quality_score": 40.0,
                "quality_gate_passed": False,
            },
        },
    ]

    output = tmp_path / "diagnostics.csv"

    export_results_csv(results, str(output))

    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["schema_valid"] == "False"
    assert rows[0]["evidence_grounded"] == "False"
    assert rows[0]["validation_error"] == "Invalid JSON response"
    assert rows[0]["quality_gate_passed"] == ""
    assert rows[0]["unsupported_evidence_count"] == ""

    assert rows[1]["unsupported_evidence_count"] == "2"
    assert rows[1]["quality_gate_passed"] == "False"
    assert rows[1]["quality_score"] == "40.0"
