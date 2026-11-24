"""Tests for scenario-wise AI model comparison."""

from benchmarks.scenario_comparison import compare_scenarios


def make_result(
    model="model-a",
    case_id="BENCH-001",
    score=90.0,
    duration=3.0,
    failed=False,
    execution_type="llm",
    title=None,
):
    """Create reusable simulated benchmark results."""

    return {
        "model": model,
        "case_id": case_id,
        "title": title,
        "execution_type": execution_type,
        "schema_valid": not failed,
        "quality_status": (
            "not_evaluated" if failed else "evaluated"
        ),
        "quality_evaluation": (
            None if failed else {
                "overall_quality_score": score,
            }
        ),
        "response_time_seconds": duration,
        "error": "Simulated failure" if failed else None,
    }


def test_multiple_models_and_scenarios():
    """Each scenario should contain its own model statistics."""

    results = [
        make_result("model-a", "BENCH-001", 90),
        make_result("model-b", "BENCH-001", 100),
        make_result("model-a", "BENCH-002", 95),
        make_result("model-b", "BENCH-002", 85),
    ]

    comparisons = compare_scenarios(results)

    assert len(comparisons) == 2

    first, second = comparisons

    assert first["case_id"] == "BENCH-001"
    assert second["case_id"] == "BENCH-002"

    assert first["total_runs"] == 2
    assert second["total_runs"] == 2

    assert first["models_compared"] == 2
    assert second["models_compared"] == 2

    first_models = {
        item["model"]: item
        for item in first["model_statistics"]
    }

    second_models = {
        item["model"]: item
        for item in second["model_statistics"]
    }

    assert first_models["model-a"]["average_quality_score"] == 90
    assert first_models["model-b"]["average_quality_score"] == 100

    assert second_models["model-a"]["average_quality_score"] == 95
    assert second_models["model-b"]["average_quality_score"] == 85


def test_repeated_scenario_statistics():
    """Repeated runs should produce correct statistical metrics."""

    results = [
        make_result(score=80, duration=2),
        make_result(score=90, duration=4),
        make_result(score=100, duration=6),
    ]

    comparison = compare_scenarios(results)[0]
    summary = comparison["model_statistics"][0]

    assert comparison["total_runs"] == 3
    assert comparison["models_compared"] == 1

    assert summary["successful_runs"] == 3
    assert summary["average_quality_score"] == 90
    assert summary["median_quality_score"] == 90
    assert summary["minimum_quality_score"] == 80
    assert summary["maximum_quality_score"] == 100
    assert summary["quality_std_dev"] == 10

    assert summary["average_response_time_seconds"] == 4
    assert summary["response_time_std_dev_seconds"] == 2


def test_scenario_with_failed_execution():
    """Failed runs should affect reliability, not quality averages."""

    results = [
        make_result(score=80, duration=2),
        make_result(failed=True, duration=100),
        make_result(score=100, duration=4),
    ]

    comparison = compare_scenarios(results)[0]
    summary = comparison["model_statistics"][0]

    assert comparison["total_runs"] == 3

    assert summary["successful_runs"] == 2
    assert summary["failed_runs"] == 1
    assert summary["success_rate_percent"] == 66.67
    assert summary["average_quality_score"] == 90
    assert summary["average_response_time_seconds"] == 3


def test_deterministic_baseline_excluded():
    """Deterministic results must not affect LLM comparisons."""

    results = [
        make_result(case_id="BENCH-001"),
        make_result(
            case_id="BENCH-005",
            execution_type="deterministic_no_evidence",
        ),
        make_result(
            case_id="BENCH-001",
            execution_type="deterministic_no_evidence",
        ),
    ]

    comparisons = compare_scenarios(results)

    assert len(comparisons) == 1
    assert comparisons[0]["case_id"] == "BENCH-001"
    assert comparisons[0]["total_runs"] == 1

    assert compare_scenarios(results[1:]) == []


def test_empty_scenario_comparison():
    """Empty input should return an empty comparison."""

    assert compare_scenarios([]) == []


def test_all_scenario_runs_failed():
    """Failed models should remain visible in comparisons."""

    results = [
        make_result(model="model-a", failed=True),
        make_result(model="model-b", failed=True),
    ]

    comparison = compare_scenarios(results)[0]

    assert comparison["total_runs"] == 2
    assert comparison["models_compared"] == 2

    for summary in comparison["model_statistics"]:

        assert summary["successful_runs"] == 0
        assert summary["failed_runs"] == 1
        assert summary["success_rate_percent"] == 0
        assert summary["average_quality_score"] is None
        assert summary["average_response_time_seconds"] is None


def test_scenario_order_and_title():
    """Scenarios should be sorted and retain available titles."""

    results = [
        make_result(case_id="BENCH-003"),
        make_result(case_id="BENCH-001"),
        make_result(
            case_id="BENCH-001",
            title="Database connection failure",
        ),
        make_result(
            case_id="BENCH-002",
            title="HTTP 500 error",
        ),
    ]

    comparisons = compare_scenarios(results)

    assert [
        item["case_id"] for item in comparisons
    ] == [
        "BENCH-001",
        "BENCH-002",
        "BENCH-003",
    ]

    assert comparisons[0]["title"] == "Database connection failure"
    assert comparisons[1]["title"] == "HTTP 500 error"
    assert comparisons[2]["title"] is None
