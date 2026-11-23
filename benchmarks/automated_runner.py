"""Run multiple AI quality benchmarks automatically."""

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

                result = run_quality_benchmark(model, case)

                # Copy the result so repeated runs remain independent.
                result = dict(result)
                result["repeat_number"] = repeat_number

                results.append(result)

    return results
