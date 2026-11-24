"""Tests for the OpsPilot benchmark CLI."""

import sys
from unittest.mock import patch

import pytest

from benchmarks.cli import main


def test_default_arguments():
    """Default settings select one model and all scenarios."""
    with (
        patch.object(sys, "argv", ["opspilot"]),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 5,
            "models_summarized": 1,
            "results_json": "results.json",
            "results_csv": "results.csv",
            "summary_json": "summary.json",
            "scenarios_compared": 4,
            "comparison_json": "scenario_comparison.json",
        }

        main()

    kwargs = mock_report.call_args.kwargs

    assert kwargs["models"] == ["llama3.2:3b"]
    assert len(kwargs["cases"]) == 5
    assert kwargs["output_dir"] == "benchmarks/results"


def test_custom_models_and_cases():
    """CLI forwards selected models and cases."""
    arguments = [
        "opspilot",
        "--models",
        "llama3.2:3b",
        "qwen3:latest",
        "--cases",
        "BENCH-001",
        "BENCH-003",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 4,
            "models_summarized": 2,
            "results_json": "results.json",
            "results_csv": "results.csv",
            "summary_json": "summary.json",
            "scenarios_compared": 2,
            "comparison_json": "scenario_comparison.json",
        }

        main()

    kwargs = mock_report.call_args.kwargs

    assert kwargs["models"] == [
        "llama3.2:3b",
        "qwen3:latest",
    ]
    assert [
        case["case_id"] for case in kwargs["cases"]
    ] == ["BENCH-001", "BENCH-003"]


def test_invalid_case():
    """Unknown scenarios must be rejected."""
    arguments = [
        "opspilot",
        "--cases",
        "BENCH-999",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        with pytest.raises(SystemExit) as error:
            main()

    assert error.value.code == 2
    mock_report.assert_not_called()


def test_custom_output_directory():
    """CLI forwards the requested output directory."""
    arguments = [
        "opspilot",
        "--cases",
        "BENCH-001",
        "--output-dir",
        "custom/reports",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 1,
            "models_summarized": 1,
            "results_json": "custom/reports/benchmark_results.json",
            "results_csv": "custom/reports/benchmark_results.csv",
            "summary_json": "custom/reports/model_summary.json",
            "scenarios_compared": 1,
            "comparison_json": "custom/reports/scenario_comparison.json",
        }

        main()

    kwargs = mock_report.call_args.kwargs

    assert kwargs["output_dir"] == "custom/reports"
    assert len(kwargs["cases"]) == 1


def test_custom_repeat_count():
    """CLI forwards the requested repeat count."""
    arguments = [
        "opspilot",
        "--models",
        "llama3.2:3b",
        "--cases",
        "BENCH-001",
        "--repeat",
        "3",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 3,
            "models_summarized": 1,
            "results_json": "results.json",
            "results_csv": "results.csv",
            "summary_json": "summary.json",
            "scenarios_compared": 1,
            "comparison_json": "scenario_comparison.json",
        }

        main()

    kwargs = mock_report.call_args.kwargs

    assert kwargs["repeats"] == 3
    assert kwargs["models"] == ["llama3.2:3b"]
    assert len(kwargs["cases"]) == 1


def test_invalid_repeat_count():
    """Zero and negative repeat counts must be rejected."""
    for invalid in ["0", "-2"]:
        arguments = [
            "opspilot",
            "--repeat",
            invalid,
        ]

        with (
            patch.object(sys, "argv", arguments),
            patch(
                "benchmarks.cli.generate_benchmark_report"
            ) as mock_report,
        ):
            with pytest.raises(SystemExit) as error:
                main()

        assert error.value.code == 2
        mock_report.assert_not_called()


def test_default_repeat_count():
    """CLI uses one repeat when no repeat count is supplied."""
    arguments = [
        "opspilot",
        "--cases",
        "BENCH-001",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 1,
            "models_summarized": 1,
            "results_json": "results.json",
            "results_csv": "results.csv",
            "summary_json": "summary.json",
            "scenarios_compared": 1,
            "comparison_json": "scenario_comparison.json",
        }

        main()

    assert mock_report.call_args.kwargs["repeats"] == 1


def test_scenario_comparison_output(capsys):
    """CLI should display scenario counts and all report paths."""

    arguments = [
        "opspilot",
        "--models",
        "llama3.2:3b",
        "qwen3:latest",
        "--cases",
        "BENCH-001",
        "BENCH-002",
        "--repeat",
        "3",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 12,
            "models_summarized": 2,
            "scenarios_compared": 2,
            "results_json": "reports/benchmark_results.json",
            "results_csv": "reports/benchmark_results.csv",
            "summary_json": "reports/model_summary.json",
            "comparison_json": "reports/scenario_comparison.json",
        }

        main()

    output = capsys.readouterr().out

    assert "BENCHMARK COMPLETED" in output
    assert "Total results: 12" in output
    assert "Models summarized: 2" in output
    assert "Scenarios compared: 2" in output

    assert "JSON report: reports/benchmark_results.json" in output
    assert "CSV report: reports/benchmark_results.csv" in output
    assert "Model summary: reports/model_summary.json" in output

    assert (
        "Scenario comparison: reports/scenario_comparison.json"
        in output
    )

    assert mock_report.call_args.kwargs["repeats"] == 3


def test_zero_scenario_comparison_output(capsys):
    """Deterministic-only runs should display zero LLM scenarios."""

    arguments = [
        "opspilot",
        "--cases",
        "BENCH-005",
    ]

    with (
        patch.object(sys, "argv", arguments),
        patch(
            "benchmarks.cli.generate_benchmark_report"
        ) as mock_report,
    ):
        mock_report.return_value = {
            "total_results": 1,
            "models_summarized": 0,
            "scenarios_compared": 0,
            "results_json": "results.json",
            "results_csv": "results.csv",
            "summary_json": "summary.json",
            "comparison_json": "scenario_comparison.json",
        }

        main()

    output = capsys.readouterr().out

    assert "Total results: 1" in output
    assert "Models summarized: 0" in output
    assert "Scenarios compared: 0" in output
    assert "Scenario comparison: scenario_comparison.json" in output
