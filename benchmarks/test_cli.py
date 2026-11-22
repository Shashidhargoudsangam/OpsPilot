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
        }

        main()

    kwargs = mock_report.call_args.kwargs

    assert kwargs["output_dir"] == "custom/reports"
    assert len(kwargs["cases"]) == 1
