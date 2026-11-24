
import json
import time
import sys

from pathlib import Path

import ollama

from pydantic import ValidationError


# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.models import AIInvestigation
from benchmarks.test_cases import BENCHMARK_CASES


# Models to compare
MODELS = [
    "qwen3:latest",
    "llama3.2:3b"
]

# Benchmark output directory
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def build_prompt(case):
    """Create the same prompt for every model."""

    return f"""
You are OpsPilot, an AI incident investigator.

Analyze this incident:

{case["incident"]}

Supplied evidence:
{case["evidence"]}

Return a JSON investigation with these fields:
1. root_cause_hypothesis
2. supporting_evidence
3. recommendations
4. confidence (low, medium, or high)
5. uncertainty

Rules:
- Use only the supplied evidence.
- Never invent evidence.
- Copy supporting evidence exactly.
- Never claim a hypothesis is confirmed.
- Explain what needs further verification.
- Keep confidence proportional to evidence.
- If no evidence is supplied, return low confidence.
- Return only valid JSON.
"""


def evaluate_response(response_content, supplied_evidence):
    """Validate the AI response and check evidence grounding."""

    result = {
        "schema_valid": False,
        "evidence_grounded": False,
        "unsupported_evidence": [],
        "investigation": None,
        "validation_error": None
    }

    try:
        investigation = AIInvestigation.model_validate_json(
            response_content
        )

        result["schema_valid"] = True
        result["investigation"] = investigation.model_dump()

        unsupported = [
            item
            for item in investigation.supporting_evidence
            if item not in supplied_evidence
        ]

        result["unsupported_evidence"] = unsupported
        result["evidence_grounded"] = len(unsupported) == 0

    except (ValidationError, ValueError) as error:
        result["validation_error"] = str(error)

    return result


def run_benchmark(model, case):
    """Run one incident scenario against one model."""

    supplied_evidence = case["evidence"]

    # Handle insufficient evidence consistently
    if not supplied_evidence:
        return {
            "model": model,
            "case_id": case["case_id"],
            "title": case["title"],
            "response_time_seconds": 0,
            "schema_valid": True,
            "evidence_grounded": True,
            "unsupported_evidence": [],
            "investigation": {
                "root_cause_hypothesis": (
                    "Insufficient evidence to determine "
                    "the root cause."
                ),
                "supporting_evidence": [],
                "recommendations": [
                    "Collect relevant application logs.",
                    "Check service health and metrics."
                ],
                "confidence": "low",
                "uncertainty": (
                    "No evidence was supplied."
                )
            },
            "error": None,
            "execution_type": "deterministic_no_evidence"
        }

    prompt = build_prompt(case)

    start_time = time.perf_counter()

    try:
        response = ollama.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            format=AIInvestigation.model_json_schema(),
            options={"temperature": 0}
        )

        response_time = time.perf_counter() - start_time

        response_content = response["message"]["content"]

        if not isinstance(response_content, str):
            raise ValueError(
                "Model returned non-string response content."
            )

        evaluation = evaluate_response(
            response_content,
            supplied_evidence
        )

        return {
            "model": model,
            "case_id": case["case_id"],
            "title": case["title"],
            "response_time_seconds": round(
                response_time, 3
            ),
            **evaluation,
            "error": None,
            "execution_type": "llm"
        }

    except Exception as error:

        response_time = time.perf_counter() - start_time

        return {
            "model": model,
            "case_id": case["case_id"],
            "title": case["title"],
            "response_time_seconds": round(
                response_time, 3
            ),
            "schema_valid": False,
            "evidence_grounded": False,
            "unsupported_evidence": [],
            "investigation": None,
            "validation_error": None,
            "error": str(error),
            "execution_type": "llm"
        }


def main():

    RESULTS_DIR.mkdir(exist_ok=True)

    all_results = []

    for model in MODELS:

        print("\n" + "=" * 50)
        print(f"BENCHMARKING MODEL: {model}")
        print("=" * 50)

        for case in BENCHMARK_CASES:

            print(
                f"\nRunning {case['case_id']} with {model}..."
            )

            result = run_benchmark(model, case)

            all_results.append(result)

            print(
                f"Case: {result['case_id']} | "
                f"Time: {result['response_time_seconds']}s | "
                f"Valid: {result['schema_valid']} | "
                f"Grounded: {result['evidence_grounded']}"
            )

    output_file = RESULTS_DIR / "benchmark_results.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            all_results,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nBenchmark completed.")
    print(f"Results saved to: {output_file}")
    print(f"Total results: {len(all_results)}")


if __name__ == "__main__":
    main()
