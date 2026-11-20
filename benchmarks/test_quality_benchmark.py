
from benchmarks.quality_benchmark import run_quality_benchmark
from benchmarks.test_cases import BENCHMARK_CASES


def test_no_evidence_baseline():
    """No-evidence cases must not be counted as LLM results."""

    case = BENCHMARK_CASES[4]

    result = run_quality_benchmark(
        "llama3.2:3b",
        case
    )

    assert result["case_id"] == "BENCH-005"

    assert result["execution_type"] == (
        "deterministic_no_evidence"
    )

    assert result["quality_status"] == (
        "deterministic_baseline"
    )

    assert result["quality_evaluation"][
        "overall_quality_score"
    ] == 30.0

    assert result["quality_evaluation"][
        "quality_gate_passed"
    ] is True

    assert result["response_time_seconds"] == 0


from unittest.mock import patch


def test_successful_ai_quality_benchmark():
    """A valid AI investigation receives quality evaluation."""

    case = BENCHMARK_CASES[0]

    mock_result = {
        "model": "llama3.2:3b",
        "case_id": "BENCH-001",
        "title": "Database Connection Failure",
        "response_time_seconds": 5.0,
        "schema_valid": True,
        "evidence_grounded": True,
        "unsupported_evidence": [],
        "investigation": {
            "root_cause_hypothesis": (
                "Database connection failure caused "
                "payment requests to fail."
            ),
            "supporting_evidence": [
                "Database connection failed",
                "Connection timeout after 30 seconds"
            ],
            "recommendations": [
                "Check database connectivity.",
                "Review application logs."
            ],
            "confidence": "medium",
            "uncertainty": (
                "The database connection failure may "
                "require further verification to "
                "confirm the exact cause."
            )
        },
        "error": None,
        "execution_type": "llm"
    }

    with patch(
        "benchmarks.quality_benchmark.run_benchmark",
        return_value=mock_result
    ) as mocked_runner:

        result = run_quality_benchmark(
            "llama3.2:3b",
            case
        )

    mocked_runner.assert_called_once_with(
        "llama3.2:3b",
        case
    )

    assert result["quality_status"] == "evaluated"

    assert result["quality_evaluation"] is not None

    assert result["quality_evaluation"][
        "evidence_utilization"
    ] == 66.67

    assert result["quality_evaluation"][
        "hypothesis_relevance"
    ] == 100.0

    assert result["quality_evaluation"][
        "quality_gate_passed"
    ] is True

    assert result["quality_evaluation"][
        "overall_quality_score"
    ] == 90.0

    assert result["response_time_seconds"] == 5.0


def test_ollama_failure_not_evaluated():
    """Failed Ollama execution must not receive a quality score."""

    case = BENCHMARK_CASES[0]

    failed_result = {
        "model": "llama3.2:3b",
        "case_id": "BENCH-001",
        "title": "Database Connection Failure",
        "response_time_seconds": 2.5,
        "schema_valid": False,
        "evidence_grounded": False,
        "unsupported_evidence": [],
        "investigation": None,
        "error": "Ollama connection failed",
        "execution_type": "llm"
    }

    with patch(
        "benchmarks.quality_benchmark.run_benchmark",
        return_value=failed_result
    ):
        result = run_quality_benchmark(
            "llama3.2:3b",
            case
        )

    assert result["quality_status"] == "not_evaluated"
    assert result["quality_evaluation"] is None
    assert result["error"] == "Ollama connection failed"
    assert result["response_time_seconds"] == 2.5


def test_invalid_ai_schema_not_evaluated():
    """Invalid AI responses must not receive quality scores."""

    case = BENCHMARK_CASES[0]

    invalid_result = {
        "model": "qwen3:latest",
        "case_id": "BENCH-001",
        "title": "Database Connection Failure",
        "response_time_seconds": 4.0,
        "schema_valid": False,
        "evidence_grounded": False,
        "unsupported_evidence": [],
        "investigation": None,
        "validation_error": "Missing required field",
        "error": None,
        "execution_type": "llm"
    }

    with patch(
        "benchmarks.quality_benchmark.run_benchmark",
        return_value=invalid_result
    ):
        result = run_quality_benchmark(
            "qwen3:latest",
            case
        )

    assert result["quality_status"] == "not_evaluated"
    assert result["quality_evaluation"] is None
    assert result["validation_error"] == "Missing required field"
    assert result["schema_valid"] is False
