
"""Connect real AI benchmark results to quality evaluation."""

from benchmarks.benchmark_runner import run_benchmark
from benchmarks.quality_evaluator import (
    evaluate_investigation_quality,
)


def run_quality_benchmark(model: str, case: dict) -> dict:
    """Run an incident benchmark and evaluate its quality."""

    benchmark_result = run_benchmark(model, case)

    investigation = benchmark_result.get("investigation")

    # An unsuccessful or invalid AI response cannot be scored.
    if (
        benchmark_result.get("error")
        or not benchmark_result.get("schema_valid")
        or investigation is None
    ):
        return {
            **benchmark_result,
            "quality_evaluation": None,
            "quality_status": "not_evaluated",
        }

    quality = evaluate_investigation_quality(
        investigation=investigation,
        supplied_evidence=case["evidence"],
        expected_keywords=case["expected_cause_keywords"],
    )

    # No-evidence scenarios use a deterministic response,
    # not an actual model-generated investigation.
    if benchmark_result.get("execution_type") != "llm":
        return {
            **benchmark_result,
            "quality_evaluation": quality,
            "quality_status": "deterministic_baseline",
        }

    return {
        **benchmark_result,
        "quality_evaluation": quality,
        "quality_status": "evaluated",
    }
