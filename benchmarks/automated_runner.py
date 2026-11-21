
"""Run multiple AI quality benchmarks automatically."""

from benchmarks.quality_benchmark import run_quality_benchmark


def run_benchmark_suite(models: list[str], cases: list[dict]) -> list[dict]:
    """Run each selected model against each selected scenario."""

    results = []

    for model in models:
        for case in cases:
            print(f"\nRunning {case['case_id']} with {model}...")

            result = run_quality_benchmark(model, case)

            results.append(result)

    return results
