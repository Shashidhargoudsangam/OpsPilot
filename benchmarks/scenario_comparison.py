"""Compare AI benchmark performance across incident scenarios."""

from collections import defaultdict

from benchmarks.model_summary import summarize_models


def compare_scenarios(results: list[dict]) -> list[dict]:
    """Calculate model statistics for each incident scenario."""

    grouped = defaultdict(list)

    for result in results:

        # Deterministic baselines are not real LLM executions.
        if result.get("execution_type") != "llm":
            continue

        case_id = result["case_id"]

        grouped[case_id].append(result)

    comparisons = []

    for case_id, case_results in sorted(grouped.items()):

        model_statistics = summarize_models(case_results)

        title = next(
            (
                result["title"]
                for result in case_results
                if result.get("title")
            ),
            None,
        )

        comparisons.append({
            "case_id": case_id,
            "title": title,
            "total_runs": len(case_results),
            "models_compared": len(model_statistics),
            "model_statistics": model_statistics,
        })

    return comparisons
