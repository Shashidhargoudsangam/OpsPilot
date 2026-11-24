"""Command-line interface for OpsPilot AI benchmarks."""

import argparse

from benchmarks.report_pipeline import generate_benchmark_report
from benchmarks.test_cases import BENCHMARK_CASES


def main():
    """Parse CLI options and generate benchmark reports."""

    parser = argparse.ArgumentParser(
        description="OpsPilot automated AI benchmark reporting"
    )

    parser.add_argument(
        "--models",
        nargs="+",
        default=["llama3.2:3b"],
        help="AI models to benchmark",
    )

    parser.add_argument(
        "--cases",
        nargs="+",
        default=None,
        help="Benchmark case IDs, such as BENCH-001",
    )

    parser.add_argument(
        "--output-dir",
        default="benchmarks/results",
        help="Directory where reports will be saved",
    )

    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="Number of runs per model and scenario (default: 1)",
    )

    args = parser.parse_args()

    if args.repeat < 1:
        parser.error("--repeat must be a positive integer")

    if args.cases is None:
        selected_cases = BENCHMARK_CASES
    else:
        available_cases = {
            case["case_id"]: case
            for case in BENCHMARK_CASES
        }

        unknown_cases = [
            case_id
            for case_id in args.cases
            if case_id not in available_cases
        ]

        if unknown_cases:
            parser.error(
                "Unknown benchmark case(s): "
                + ", ".join(unknown_cases)
            )

        selected_cases = [
            available_cases[case_id]
            for case_id in args.cases
        ]

    print("\n===== OPSPILOT AI BENCHMARK =====")
    print("Models:", ", ".join(args.models))
    print("Repeats:", args.repeat)
    print(
        "Cases:",
        ", ".join(case["case_id"] for case in selected_cases),
    )

    report = generate_benchmark_report(
        models=args.models,
        cases=selected_cases,
        output_dir=args.output_dir,
        repeats=args.repeat,
    )

    print("\n===== BENCHMARK COMPLETED =====")
    print("Total results:", report["total_results"])
    print("Models summarized:", report["models_summarized"])
    print("Scenarios compared:", report["scenarios_compared"])
    print("JSON report:", report["results_json"])
    print("CSV report:", report["results_csv"])
    print("Model summary:", report["summary_json"])
    print("Scenario comparison:", report["comparison_json"])


if __name__ == "__main__":
    main()
