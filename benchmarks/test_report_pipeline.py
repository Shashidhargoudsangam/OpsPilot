"""Integration tests for the benchmark reporting pipeline."""

import csv
import json
from unittest.mock import patch

from benchmarks.report_pipeline import generate_benchmark_report
from benchmarks.test_cases import BENCHMARK_CASES


def test_complete_reporting_pipeline(tmp_path):
    """Verify benchmark execution, summary and all exports."""

    models = ["llama3.2:3b", "qwen3:latest"]
    cases = BENCHMARK_CASES[:2]

    def fake_benchmark(model, case):
        score = 90.0 if model == "llama3.2:3b" else 95.0

        return {
            "model": model,
            "case_id": case["case_id"],
            "title": case["title"],
            "response_time_seconds": 6.0,
            "schema_valid": True,
            "evidence_grounded": True,
            "execution_type": "llm",
            "error": None,
            "quality_status": "evaluated",
            "quality_evaluation": {
                "overall_quality_score": score,
                "quality_gate_passed": True,
            },
        }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=fake_benchmark,
    ) as mock_runner:
        report = generate_benchmark_report(
            models=models,
            cases=cases,
            output_dir=str(tmp_path / "reports"),
        )

    assert mock_runner.call_count == 4
    assert report["total_results"] == 4
    assert report["models_summarized"] == 2

    with open(report["results_json"], encoding="utf-8") as file:
        results = json.load(file)

    with open(report["results_csv"], newline="", encoding="utf-8") as file:
        csv_rows = list(csv.DictReader(file))

    with open(report["summary_json"], encoding="utf-8") as file:
        summary = json.load(file)

    assert len(results) == 4
    assert len(csv_rows) == 4
    assert len(summary) == 2

    scores = {
        item["model"]: item["average_quality_score"]
        for item in summary
    }

    assert scores["llama3.2:3b"] == 90.0
    assert scores["qwen3:latest"] == 95.0


def test_empty_pipeline(tmp_path):
    """An empty model list should produce valid empty reports."""

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark"
    ) as mock_runner:
        report = generate_benchmark_report(
            models=[],
            cases=BENCHMARK_CASES[:2],
            output_dir=str(tmp_path / "empty"),
        )

    mock_runner.assert_not_called()

    assert report["total_results"] == 0
    assert report["models_summarized"] == 0

    with open(report["results_json"], encoding="utf-8") as file:
        assert json.load(file) == []

    with open(report["results_csv"], newline="", encoding="utf-8") as file:
        assert list(csv.DictReader(file)) == []

    with open(report["summary_json"], encoding="utf-8") as file:
        assert json.load(file) == []
