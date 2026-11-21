"""Tests for the automated benchmark runner."""

from unittest.mock import patch

from benchmarks.automated_runner import run_benchmark_suite
from benchmarks.test_cases import BENCHMARK_CASES


def test_multiple_models_and_cases():
    """Every model should run against every selected case."""

    models = ["llama3.2:3b", "qwen3:latest"]
    cases = BENCHMARK_CASES[:2]

    def fake_benchmark(model, case):
        return {
            "model": model,
            "case_id": case["case_id"],
            "quality_status": "evaluated",
            "quality_evaluation": {
                "overall_quality_score": 90.0
            },
        }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=fake_benchmark,
    ) as mock_runner:
        results = run_benchmark_suite(models, cases)

    assert len(results) == 4
    assert mock_runner.call_count == 4

    actual_pairs = {
        (result["model"], result["case_id"])
        for result in results
    }

    expected_pairs = {
        (model, case["case_id"])
        for model in models
        for case in cases
    }

    assert actual_pairs == expected_pairs


def test_empty_model_list():
    """No models should produce no benchmark results."""

    results = run_benchmark_suite(
        models=[],
        cases=BENCHMARK_CASES[:2],
    )

    assert results == []


def test_empty_case_list():
    """No scenarios should produce no benchmark results."""

    results = run_benchmark_suite(
        models=["llama3.2:3b"],
        cases=[],
    )

    assert results == []
