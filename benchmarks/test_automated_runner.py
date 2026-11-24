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


def test_suite_continues_after_exception():
    """One unexpected failure must not stop remaining runs."""

    from unittest.mock import patch
    from benchmarks.model_summary import summarize_models

    case = {
        "case_id": "BENCH-001",
        "title": "Database failure",
        "evidence": ["Database connection refused"],
    }

    successful = {
        "model": "test-model",
        "case_id": "BENCH-001",
        "execution_type": "llm",
        "schema_valid": True,
        "error": None,
        "quality_status": "evaluated",
        "quality_evaluation": {
            "overall_quality_score": 90.0,
        },
        "response_time_seconds": 2.0,
    }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=[
            successful,
            RuntimeError("Simulated model failure"),
            successful,
        ],
    ) as mocked:

        results = run_benchmark_suite(
            ["test-model"], [case], repeats=3
        )

    assert mocked.call_count == 3
    assert len(results) == 3

    assert results[0]["error"] is None
    assert results[1]["error"] == (
        "RuntimeError: Simulated model failure"
    )
    assert results[2]["error"] is None

    assert [
        result["repeat_number"] for result in results
    ] == [1, 2, 3]

    summary = summarize_models(results)[0]

    assert summary["total_runs"] == 3
    assert summary["successful_runs"] == 2
    assert summary["failed_runs"] == 1
    assert summary["success_rate_percent"] == 66.67
    assert summary["average_quality_score"] == 90.0


def test_exception_failure_record():
    """Unexpected exceptions should produce diagnostic records."""

    from unittest.mock import patch

    case = {
        "case_id": "BENCH-002",
        "title": "Service failure",
        "evidence": ["HTTP 500"],
    }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=ValueError("Invalid benchmark response"),
    ):
        results = run_benchmark_suite(
            ["test-model"], [case]
        )

    result = results[0]

    assert result["model"] == "test-model"
    assert result["case_id"] == "BENCH-002"
    assert result["title"] == "Service failure"
    assert result["repeat_number"] == 1
    assert result["schema_valid"] is False
    assert result["evidence_grounded"] is False
    assert result["unsupported_evidence"] is None
    assert result["investigation"] is None
    assert result["validation_error"] is None
    assert result["quality_evaluation"] is None
    assert result["quality_status"] == "not_evaluated"
    assert result["execution_type"] == "llm"
    assert result["response_time_seconds"] >= 0
    assert result["error"] == (
        "ValueError: Invalid benchmark response"
    )


def test_suite_handles_all_exceptions():
    """Every scheduled run should produce a result even if all fail."""

    from unittest.mock import patch
    from benchmarks.model_summary import summarize_models

    case = {
        "case_id": "BENCH-001",
        "evidence": ["Connection refused"],
    }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=RuntimeError("Model unavailable"),
    ) as mocked:

        results = run_benchmark_suite(
            ["model-a", "model-b"],
            [case],
            repeats=3,
        )

    assert mocked.call_count == 6
    assert len(results) == 6
    assert all(result["error"] for result in results)

    summaries = summarize_models(results)

    assert len(summaries) == 2

    for summary in summaries:
        assert summary["total_runs"] == 3
        assert summary["successful_runs"] == 0
        assert summary["failed_runs"] == 3
        assert summary["success_rate_percent"] == 0.0
        assert summary["average_quality_score"] is None


def test_deterministic_exception_classification():
    """No-evidence failures must not count as LLM executions."""

    from unittest.mock import patch
    from benchmarks.model_summary import summarize_models

    case = {
        "case_id": "BENCH-005",
        "title": "Insufficient evidence",
        "evidence": [],
    }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=RuntimeError("Baseline failure"),
    ):
        results = run_benchmark_suite(
            ["test-model"], [case]
        )

    assert len(results) == 1
    assert results[0]["execution_type"] == (
        "deterministic_no_evidence"
    )
    assert results[0]["quality_status"] == "not_evaluated"
    assert results[0]["error"] == "RuntimeError: Baseline failure"

    assert summarize_models(results) == []


def test_keyboard_interrupt_is_not_swallowed():
    """Users must still be able to stop execution using Ctrl+C."""

    import pytest
    from unittest.mock import patch

    case = {
        "case_id": "BENCH-001",
        "evidence": ["Connection refused"],
    }

    with patch(
        "benchmarks.automated_runner.run_quality_benchmark",
        side_effect=KeyboardInterrupt,
    ):
        with pytest.raises(KeyboardInterrupt):
            run_benchmark_suite(
                ["test-model"], [case], repeats=3
            )
