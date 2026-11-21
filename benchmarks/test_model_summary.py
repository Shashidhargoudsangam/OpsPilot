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
