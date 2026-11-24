"""Run benchmarks and generate structured reports."""

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from benchmarks.automated_runner import run_benchmark_suite
from benchmarks.model_summary import summarize_models
from benchmarks.scenario_comparison import compare_scenarios
from benchmarks.result_exporter import (
    export_results_csv,
    export_results_json,
)


def generate_benchmark_report(
    models: list[str],
    cases: list[dict],
    output_dir: str,
    repeats: int = 1,
) -> dict:
    """Run benchmarks and save detailed and summary reports."""

    results = run_benchmark_suite(models, cases, repeats=repeats)

    summary = summarize_models(results)
    comparisons = compare_scenarios(results)

    base_directory = Path(output_dir)

    # Preserve previous benchmark reports.
    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )
    run_id = f"run_{timestamp}_{uuid4().hex[:8]}"

    directory = base_directory / run_id
    directory.mkdir(parents=True, exist_ok=False)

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

    comparison_json = export_results_json(
        comparisons,
        str(directory / "scenario_comparison.json"),
    )

    return {
        "total_results": len(results),
        "models_summarized": len(summary),
        "results_json": results_json,
        "results_csv": results_csv,
        "summary_json": summary_json,
        "scenarios_compared": len(comparisons),
        "comparison_json": comparison_json,
    }
