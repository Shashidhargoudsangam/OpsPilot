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
