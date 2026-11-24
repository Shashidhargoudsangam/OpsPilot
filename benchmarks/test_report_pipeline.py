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


def test_scenario_comparison_report(tmp_path):
    """The pipeline should export scenario-level model statistics."""

    import json
    from pathlib import Path
    from unittest.mock import patch

    results = []

    samples = [
        ("model-a", "BENCH-001", 90, 3.0),
        ("model-b", "BENCH-001", 100, 40.0),
        ("model-a", "BENCH-002", 95, 4.0),
        ("model-b", "BENCH-002", 85, 35.0),
    ]

    for model, case_id, score, duration in samples:

        results.append({
            "model": model,
            "case_id": case_id,
            "execution_type": "llm",
            "schema_valid": True,
            "quality_status": "evaluated",
            "quality_evaluation": {
                "overall_quality_score": score,
            },
            "response_time_seconds": duration,
            "error": None,
        })

    with patch(
        "benchmarks.report_pipeline.run_benchmark_suite",
        return_value=results,
    ):
        report = generate_benchmark_report(
            models=["model-a", "model-b"],
            cases=[
                {"case_id": "BENCH-001"},
                {"case_id": "BENCH-002"},
            ],
            output_dir=str(tmp_path),
        )

    assert report["total_results"] == 4
    assert report["models_summarized"] == 2
    assert report["scenarios_compared"] == 2

    comparison_path = Path(report["comparison_json"])

    assert comparison_path.exists()
    assert comparison_path.name == "scenario_comparison.json"

    comparisons = json.loads(
        comparison_path.read_text(encoding="utf-8")
    )

    assert len(comparisons) == 2

    first = comparisons[0]

    assert first["case_id"] == "BENCH-001"
    assert first["models_compared"] == 2
    assert first["total_runs"] == 2

    models = {
        item["model"]: item
        for item in first["model_statistics"]
    }

    assert models["model-a"]["average_quality_score"] == 90
    assert models["model-b"]["average_quality_score"] == 100

    assert models["model-a"][
        "average_response_time_seconds"
    ] == 3.0

    assert models["model-b"][
        "average_response_time_seconds"
    ] == 40.0

    report_files = {
        path.name
        for path in comparison_path.parent.iterdir()
    }

    assert report_files == {
        "benchmark_results.json",
        "benchmark_results.csv",
        "model_summary.json",
        "scenario_comparison.json",
    }


def test_empty_scenario_comparison_report(tmp_path):
    """Empty benchmark sessions should export an empty comparison."""

    import json
    from pathlib import Path
    from unittest.mock import patch

    with patch(
        "benchmarks.report_pipeline.run_benchmark_suite",
        return_value=[],
    ):
        report = generate_benchmark_report(
            models=[],
            cases=[],
            output_dir=str(tmp_path),
        )

    assert report["scenarios_compared"] == 0

    comparison_path = Path(report["comparison_json"])

    assert comparison_path.exists()

    assert json.loads(
        comparison_path.read_text(encoding="utf-8")
    ) == []


def test_comparison_reports_are_preserved(tmp_path):
    """New benchmark sessions must preserve previous comparisons."""

    import json
    from pathlib import Path
    from unittest.mock import patch

    def make_result(score):
        return {
            "model": "test-model",
            "case_id": "BENCH-001",
            "execution_type": "llm",
            "schema_valid": True,
            "quality_status": "evaluated",
            "quality_evaluation": {
                "overall_quality_score": score,
            },
            "response_time_seconds": 3.0,
            "error": None,
        }

    with patch(
        "benchmarks.report_pipeline.run_benchmark_suite",
        side_effect=[
            [make_result(90)],
            [make_result(100)],
        ],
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

    first_path = Path(first["comparison_json"])
    second_path = Path(second["comparison_json"])

    assert first_path != second_path
    assert first_path.exists()
    assert second_path.exists()

    first_data = json.loads(
        first_path.read_text(encoding="utf-8")
    )

    second_data = json.loads(
        second_path.read_text(encoding="utf-8")
    )

    assert first_data[0]["model_statistics"][0][
        "average_quality_score"
    ] == 90

    assert second_data[0]["model_statistics"][0][
        "average_quality_score"
    ] == 100

    assert len(list(tmp_path.iterdir())) == 2
