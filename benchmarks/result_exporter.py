"""Export benchmark results to files."""

import json
from pathlib import Path


def export_results_json(results: list[dict], output_path: str) -> str:
    """Save benchmark results as a formatted JSON file."""

    path = Path(output_path)

    # Create the destination directory if necessary.
    path.parent.mkdir(parents=True, exist_ok=True)

    # Write results to the JSON file.
    with path.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)

    return str(path)

def export_results_csv(results: list[dict], output_path: str) -> str:
    """Export benchmark results into a flat CSV file."""

    import csv

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    columns = [
        "model",
        "case_id",
        "quality_status",
        "quality_score",
        "schema_valid",
        "execution_type",
        "error",
        "repeat_number",
        "title",
        "response_time_seconds",
        "evidence_grounded",
        "unsupported_evidence_count",
        "quality_gate_passed",
        "validation_error",
    ]

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for result in results:
            quality = result.get("quality_evaluation") or {}
            unsupported = result.get("unsupported_evidence")

            row = {
                "model": result.get("model"),
                "case_id": result.get("case_id"),
                "quality_status": result.get("quality_status"),
                "quality_score": quality.get("overall_quality_score"),
                "schema_valid": result.get("schema_valid"),
                "execution_type": result.get("execution_type"),
                "error": result.get("error"),
                "repeat_number": result.get("repeat_number"),
                "title": result.get("title"),
                "response_time_seconds": result.get(
                    "response_time_seconds"
                ),
                "evidence_grounded": result.get(
                    "evidence_grounded"
                ),
                "unsupported_evidence_count": (
                    len(unsupported)
                    if unsupported is not None else None
                ),
                "quality_gate_passed": quality.get(
                    "quality_gate_passed"
                ),
                "validation_error": result.get(
                    "validation_error"
                ),
            }

            writer.writerow(row)

    return str(path)
