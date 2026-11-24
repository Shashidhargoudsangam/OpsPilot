"""Run multiple AI quality benchmarks automatically."""

from time import perf_counter

from benchmarks.quality_benchmark import run_quality_benchmark


def run_benchmark_suite(
    models: list[str],
    cases: list[dict],
    repeats: int = 1,
) -> list[dict]:
    """Run each model and scenario the requested number of times."""

    if isinstance(repeats, bool) or not isinstance(repeats, int):
        raise ValueError("repeats must be a positive integer")

    if repeats < 1:
        raise ValueError("repeats must be a positive integer")

    results = []

    for model in models:
        for case in cases:
            for repeat_number in range(1, repeats + 1):

                print(
                    f"\nBenchmark {case['case_id']} "
                    f"with {model} "
                    f"(run {repeat_number}/{repeats})"
                )

                start_time = perf_counter()

                try:
                    result = run_quality_benchmark(model, case)

                    # Keep repeated run results independent.
                    result = dict(result)

                except Exception as error:
                    elapsed = perf_counter() - start_time

                    result = {
                        "model": model,
                        "case_id": case["case_id"],
                        "title": case.get("title"),
                        "response_time_seconds": round(elapsed, 3),
                        "schema_valid": False,
                        "evidence_grounded": False,
                        "unsupported_evidence": None,
                        "investigation": None,
                        "validation_error": None,
                        "error": (
                            f"{type(error).__name__}: {error}"
                        ),
                        "execution_type": (
                            "llm" if case.get("evidence")
                            else "deterministic_no_evidence"
                        ),
                        "quality_evaluation": None,
                        "quality_status": "not_evaluated",
                    }

                    print(f"Benchmark failed: {result['error']}")

                result["repeat_number"] = repeat_number

                results.append(result)

    return results
