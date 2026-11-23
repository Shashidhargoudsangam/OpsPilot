"""Summarize real AI benchmark results by model."""

from collections import defaultdict
from statistics import median, stdev


def summarize_models(results: list[dict]) -> list[dict]:
    """Calculate model-level benchmark statistics."""

    grouped = defaultdict(list)

    for result in results:
        # Exclude deterministic baselines.
        if result.get("execution_type") != "llm":
            continue

        grouped[result["model"]].append(result)

    summaries = []

    for model, model_results in grouped.items():

        successful = [
            result
            for result in model_results
            if (
                result.get("quality_status") == "evaluated"
                and result.get("schema_valid") is True
                and not result.get("error")
                and result.get("quality_evaluation") is not None
            )
        ]

        total_runs = len(model_results)
        successful_runs = len(successful)
        failed_runs = total_runs - successful_runs

        scores = [
            result["quality_evaluation"]["overall_quality_score"]
            for result in successful
        ]

        times = [
            result["response_time_seconds"]
            for result in successful
        ]

        average_quality = (
            round(sum(scores) / len(scores), 2)
            if scores else None
        )

        average_time = (
            round(sum(times) / len(times), 3)
            if times else None
        )

        summaries.append({
            "model": model,
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "failed_runs": failed_runs,
            "average_quality_score": average_quality,
            "average_response_time_seconds": average_time,
            "success_rate_percent": round(
                successful_runs / total_runs * 100, 2
            ),
            "median_quality_score": (
                round(median(scores), 2) if scores else None
            ),
            "minimum_quality_score": (
                round(min(scores), 2) if scores else None
            ),
            "maximum_quality_score": (
                round(max(scores), 2) if scores else None
            ),
            "quality_std_dev": (
                round(stdev(scores), 2) if len(scores) >= 2 else None
            ),
            "median_response_time_seconds": (
                round(median(times), 3) if times else None
            ),
            "minimum_response_time_seconds": (
                round(min(times), 3) if times else None
            ),
            "maximum_response_time_seconds": (
                round(max(times), 3) if times else None
            ),
            "response_time_std_dev_seconds": (
                round(stdev(times), 3) if len(times) >= 2 else None
            ),
        })

    return summaries
