"""Run benchmarks and generate structured reports."""

from pathlib import Path

from benchmarks.automated_runner import run_benchmark_suite
from benchmarks.model_summary import summarize_models
from benchmarks.result_exporter import (
    export_results_csv,
    export_results_json,
)


def generate_benchmark_report(
    models: list[str],
    cases: list[dict],
    output_dir: str,
) -> dict:
    """Run benchmarks and save detailed and summary reports."""

    results = run_benchmark_suite(models, cases)

    summary = summarize_models(results)

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    results_json = export_results_json(
        results,
        str(directory / "benchmark_results.json"),
    )

    results_csv = export_results_csv(
        results,
        str(directory / "benchmark_results.csv"),
    )

    summary_json = export_results_json(
        summary,
        str(directory / "model_summary.json"),
    )

    return {
        "total_results": len(results),
        "models_summarized": len(summary),
        "results_json": results_json,
        "results_csv": results_csv,
        "summary_json": summary_json,
    }
