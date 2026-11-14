
import json
import sys

from pathlib import Path


# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks.test_cases import BENCHMARK_CASES


# File locations
RESULTS_FILE = (
    Path(__file__).resolve().parent
    / "results"
    / "benchmark_results.json"
)


def calculate_keyword_coverage(hypothesis, expected_keywords):
    """Calculate how many expected keywords appear in the hypothesis."""

    if not expected_keywords:
        return 0

    hypothesis = hypothesis.lower()

    matched_keywords = [
        keyword
        for keyword in expected_keywords
        if keyword.lower() in hypothesis
    ]

    return round(
        len(matched_keywords) / len(expected_keywords) * 100,
        2
    )


def analyze_model(model_name, results, cases):
    """Calculate performance metrics for one model."""

    model_results = [
        result
        for result in results
        if result["model"] == model_name
        and result["execution_type"] == "llm"
    ]

    total_cases = len(model_results)

    if total_cases == 0:
        return None

    # Response time
    average_time = sum(
        result["response_time_seconds"]
        for result in model_results
    ) / total_cases

    # Schema validity
    valid_count = sum(
        result["schema_valid"]
        for result in model_results
    )

    schema_percentage = (
        valid_count / total_cases
    ) * 100

    # Evidence grounding
    grounded_count = sum(
        result["evidence_grounded"]
        for result in model_results
    )

    grounding_percentage = (
        grounded_count / total_cases
    ) * 100

    # Root-cause keyword coverage
    case_lookup = {
        case["case_id"]: case
        for case in cases
    }

    keyword_scores = []

    for result in model_results:

        case = case_lookup[result["case_id"]]

        expected_keywords = case["expected_cause_keywords"]

        investigation = result["investigation"]

        if investigation is None:
            keyword_scores.append(0)
            continue

        hypothesis = investigation["root_cause_hypothesis"]

        score = calculate_keyword_coverage(
            hypothesis,
            expected_keywords
        )

        keyword_scores.append(score)

    keyword_coverage = sum(keyword_scores) / len(keyword_scores)

    return {
        "model": model_name,
        "total_cases": total_cases,
        "average_response_time": round(average_time, 3),
        "schema_validity_percentage": round(schema_percentage, 2),
        "evidence_grounding_percentage": round(grounding_percentage, 2),
        "keyword_coverage_percentage": round(keyword_coverage, 2)
    }


def main():

    # Read benchmark results
    if not RESULTS_FILE.exists():
        print("Benchmark results file not found.")
        return

    with open(RESULTS_FILE, "r", encoding="utf-8") as file:
        results = json.load(file)

    # Get unique model names
    models = sorted({
        result["model"]
        for result in results
        if result["execution_type"] == "llm"
    })

    # Analyze each model
    analysis_results = []

    for model in models:

        analysis = analyze_model(
            model,
            results,
            BENCHMARK_CASES
        )

        if analysis:
            analysis_results.append(analysis)

    # Display comparison
    print("\n" + "=" * 75)
    print("OPSPILOT - LLM BENCHMARK ANALYSIS")
    print("=" * 75)

    for result in analysis_results:

        print(f"\nModel: {result['model']}")
        print("-" * 50)

        print(
            f"Total scenarios: "
            f"{result['total_cases']}"
        )

        print(
            f"Average response time: "
            f"{result['average_response_time']} seconds"
        )

        print(
            f"Schema validity: "
            f"{result['schema_validity_percentage']}%"
        )

        print(
            f"Evidence grounding: "
            f"{result['evidence_grounding_percentage']}%"
        )

        print(
            f"Root-cause keyword coverage: "
            f"{result['keyword_coverage_percentage']}%"
        )

    # Save analysis results
    output_file = (
        Path(__file__).resolve().parent
        / "results"
        / "benchmark_analysis.json"
    )

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            analysis_results,
            file,
            indent=4
        )

    print("\n" + "=" * 75)
    print("Analysis completed successfully.")
    print(f"Results saved to: {output_file}")
    print("=" * 75)


if __name__ == "__main__":
    main()
