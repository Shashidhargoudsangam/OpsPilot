"""Tests for model-level benchmark summaries."""

from benchmarks.model_summary import summarize_models


def make_result(
    model,
    score,
    response_time,
    status="evaluated",
    execution_type="llm",
):
    """Create a sample benchmark result."""

    success = status == "evaluated"

    return {
        "model": model,
        "execution_type": execution_type,
        "quality_status": status,
        "schema_valid": success,
        "error": None if success else "Model unavailable",
        "response_time_seconds": response_time,
        "quality_evaluation": (
            {"overall_quality_score": score}
            if success else None
        ),
    }


def test_model_averages():
    """Calculate averages for successful investigations."""

    results = [
        make_result("llama", 80, 6),
        make_result("llama", 100, 8),
    ]

    summary = summarize_models(results)

    assert len(summary) == 1
    assert summary[0]["total_runs"] == 2
    assert summary[0]["successful_runs"] == 2
    assert summary[0]["average_quality_score"] == 90.0
    assert summary[0]["average_response_time_seconds"] == 7.0


def test_failed_investigation():
    """Failures count but do not affect successful-run averages."""

    results = [
        make_result("qwen", 95, 40),
        make_result("qwen", None, 2, status="not_evaluated"),
    ]

    summary = summarize_models(results)[0]

    assert summary["total_runs"] == 2
    assert summary["successful_runs"] == 1
    assert summary["failed_runs"] == 1
    assert summary["average_quality_score"] == 95.0
    assert summary["average_response_time_seconds"] == 40.0


def test_deterministic_baseline_excluded():
    """Deterministic results must not affect real AI statistics."""

    results = [
        make_result("llama", 90, 6),
        make_result(
            "llama",
            30,
            0,
            status="deterministic_baseline",
            execution_type="deterministic_no_evidence",
        ),
    ]

    summary = summarize_models(results)[0]

    assert summary["total_runs"] == 1
    assert summary["average_quality_score"] == 90.0


def test_all_failed():
    """A model with no successful runs has no averages."""

    results = [
        make_result("qwen", None, 2, status="not_evaluated"),
    ]

    summary = summarize_models(results)[0]

    assert summary["failed_runs"] == 1
    assert summary["average_quality_score"] is None
    assert summary["average_response_time_seconds"] is None


def test_empty_results():
    """An empty result list should produce an empty summary."""

    assert summarize_models([]) == []


def _statistical_result(score, seconds, success=True):
    """Create a controlled benchmark result for statistical tests."""
    return {
        "model": "test-model",
        "execution_type": "llm",
        "quality_status": "evaluated" if success else "not_evaluated",
        "schema_valid": success,
        "error": None if success else "Benchmark failed",
        "quality_evaluation": (
            {"overall_quality_score": score}
            if success else None
        ),
        "response_time_seconds": seconds,
    }


def test_statistical_metrics():
    """Verify mean, median, range, SD and success rate."""
    from benchmarks.model_summary import summarize_models

    results = [
        _statistical_result(80, 2),
        _statistical_result(90, 4),
        _statistical_result(100, 6),
    ]

    summary = summarize_models(results)[0]

    assert summary["average_quality_score"] == 90
    assert summary["median_quality_score"] == 90
    assert summary["minimum_quality_score"] == 80
    assert summary["maximum_quality_score"] == 100
    assert summary["quality_std_dev"] == 10

    assert summary["average_response_time_seconds"] == 4
    assert summary["median_response_time_seconds"] == 4
    assert summary["minimum_response_time_seconds"] == 2
    assert summary["maximum_response_time_seconds"] == 6
    assert summary["response_time_std_dev_seconds"] == 2

    assert summary["success_rate_percent"] == 100


def test_statistics_with_failed_run():
    """Failed runs affect success rate but not quality averages."""
    from benchmarks.model_summary import summarize_models

    results = [
        _statistical_result(80, 2),
        _statistical_result(100, 4),
        _statistical_result(None, 0, success=False),
    ]

    summary = summarize_models(results)[0]

    assert summary["total_runs"] == 3
    assert summary["successful_runs"] == 2
    assert summary["failed_runs"] == 1
    assert summary["success_rate_percent"] == 66.67
    assert summary["average_quality_score"] == 90
    assert summary["quality_std_dev"] == 14.14


def test_single_run_statistics():
    """A single run has no meaningful sample standard deviation."""
    from benchmarks.model_summary import summarize_models

    summary = summarize_models([
        _statistical_result(95, 3.5)
    ])[0]

    assert summary["median_quality_score"] == 95
    assert summary["minimum_quality_score"] == 95
    assert summary["maximum_quality_score"] == 95
    assert summary["quality_std_dev"] is None
    assert summary["response_time_std_dev_seconds"] is None
    assert summary["success_rate_percent"] == 100


def test_all_failed_statistics():
    """All-failed results should not produce invented statistics."""
    from benchmarks.model_summary import summarize_models

    summary = summarize_models([
        _statistical_result(None, 0, success=False)
    ])[0]

    assert summary["success_rate_percent"] == 0
    assert summary["average_quality_score"] is None
    assert summary["median_quality_score"] is None
    assert summary["quality_std_dev"] is None
    assert summary["median_response_time_seconds"] is None
