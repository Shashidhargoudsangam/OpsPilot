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


def test_repeated_benchmark_runs():
    """Two models, two scenarios, three repeats produce 12 results."""
    from unittest.mock import patch
    from benchmarks.automated_runner import run_benchmark_suite

    models = ["llama3.2:3b", "qwen3:latest"]
    cases = [
        {"case_id": "BENCH-001"},
        {"case_id": "BENCH-002"},
    ]

    def fake_benchmark(model, case):
        return {
            "model": model,
            "case_id": case["case_id"],
            "quality_status": "evaluated",
        }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=fake_benchmark,
    ) as mock_runner:
        results = run_benchmark_suite(models, cases, repeats=3)

    assert len(results) == 12
    assert mock_runner.call_count == 12
    assert set(result["repeat_number"] for result in results) == {1, 2, 3}


def test_repeat_number_sequence():
    """Repeat numbers should start at one for every scenario."""
    from unittest.mock import patch
    from benchmarks.automated_runner import run_benchmark_suite

    cases = [{"case_id": "BENCH-001"}]

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        return_value={"model": "llama3.2:3b"},
    ):
        results = run_benchmark_suite(
            ["llama3.2:3b"],
            cases,
            repeats=4,
        )

    assert [result["repeat_number"] for result in results] == [
        1, 2, 3, 4
    ]


def test_invalid_repeat_counts():
    """Zero, negative and non-integer repeat counts are rejected."""
    import pytest
    from benchmarks.automated_runner import run_benchmark_suite

    for invalid in [0, -1, 1.5, "3", True]:
        with pytest.raises(ValueError, match="positive integer"):
            run_benchmark_suite(
                ["llama3.2:3b"],
                [{"case_id": "BENCH-001"}],
                repeats=invalid,
            )


def test_repeated_results_are_independent():
    """Each repeat must have its own result dictionary."""
    from unittest.mock import patch
    from benchmarks.automated_runner import run_benchmark_suite

    shared_result = {"model": "llama3.2:3b"}

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        return_value=shared_result,
    ):
        results = run_benchmark_suite(
            ["llama3.2:3b"],
            [{"case_id": "BENCH-001"}],
            repeats=2,
        )

    assert results[0] is not results[1]
    assert results[0]["repeat_number"] == 1
    assert results[1]["repeat_number"] == 2
    assert "repeat_number" not in shared_result
