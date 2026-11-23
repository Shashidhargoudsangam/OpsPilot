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


def test_reports_do_not_overwrite_previous_runs(tmp_path):
    """Two benchmark executions must preserve separate reports."""
    import json
    from pathlib import Path
    from unittest.mock import patch

    from benchmarks.report_pipeline import generate_benchmark_report

    fake_results = [{
        "model": "test-model",
        "case_id": "BENCH-001",
        "execution_type": "llm",
        "quality_status": "evaluated",
        "schema_valid": True,
        "error": None,
        "response_time_seconds": 2.5,
        "quality_evaluation": {
            "overall_quality_score": 90
        },
    }]

    with patch(
        "benchmarks.report_pipeline.run_benchmark_suite",
        return_value=fake_results,
    ):
        first = generate_benchmark_report(
            models=["test-model"],
            cases=[{"case_id": "BENCH-001"}],
            output_dir=str(tmp_path),
        )

        second = generate_benchmark_report(
            models=["test-model"],
            cases=[{"case_id": "BENCH-001"}],
            output_dir=str(tmp_path),
        )

    first_json = Path(first["results_json"])
    second_json = Path(second["results_json"])

    # Both reports must have different paths.
    assert first_json != second_json

    # Both reports must still exist.
    assert first_json.exists()
    assert second_json.exists()

    # All three output files must exist for both runs.
    for report in [first, second]:
        assert Path(report["results_json"]).exists()
        assert Path(report["results_csv"]).exists()
        assert Path(report["summary_json"]).exists()

    # Verify the saved benchmark data.
    first_data = json.loads(first_json.read_text())
    second_data = json.loads(second_json.read_text())

    assert len(first_data) == 1
    assert len(second_data) == 1

    assert first_data[0]["case_id"] == "BENCH-001"
    assert second_data[0]["case_id"] == "BENCH-001"

    # Two unique run directories must exist.
    run_directories = [
        path
        for path in tmp_path.iterdir()
        if path.is_dir()
    ]

    assert len(run_directories) == 2
    assert all(
        directory.name.startswith("run_")
        for directory in run_directories
    )
