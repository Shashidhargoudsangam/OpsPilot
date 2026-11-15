
from benchmarks.benchmark_analysis import (
    calculate_keyword_coverage,
    analyze_model
)

from benchmarks.test_cases import BENCHMARK_CASES


def test_all_keywords_match():

    hypothesis = "Database connection failed due to timeout."
    keywords = ["database", "connection", "timeout"]

    result = calculate_keyword_coverage(hypothesis, keywords)

    assert result == 100.0


def test_half_keywords_match():

    hypothesis = "Database connection failed."
    keywords = ["database", "connection", "timeout", "memory"]

    result = calculate_keyword_coverage(hypothesis, keywords)

    assert result == 50.0


def test_no_keywords_match():

    hypothesis = "Payment service is running normally."
    keywords = ["database", "timeout"]

    result = calculate_keyword_coverage(hypothesis, keywords)

    assert result == 0.0


def test_empty_keyword_list():

    hypothesis = "Database connection failed."
    keywords = []

    result = calculate_keyword_coverage(hypothesis, keywords)

    assert result == 0


def test_case_insensitive_matching():

    hypothesis = "DATABASE CONNECTION FAILED."
    keywords = ["database", "connection"]

    result = calculate_keyword_coverage(hypothesis, keywords)

    assert result == 100.0


def test_analyze_model_metrics():

    results = [
        {
            "model": "qwen3:latest",
            "case_id": "BENCH-001",
            "execution_type": "llm",
            "response_time_seconds": 10.0,
            "schema_valid": True,
            "evidence_grounded": True,
            "investigation": {
                "root_cause_hypothesis": (
                    "Database connection failed."
                )
            }
        }
    ]

    analysis = analyze_model(
        "qwen3:latest",
        results,
        BENCHMARK_CASES
    )

    assert analysis["total_cases"] == 1
    assert analysis["average_response_time"] == 10.0
    assert analysis["schema_validity_percentage"] == 100.0
    assert analysis["evidence_grounding_percentage"] == 100.0
    assert analysis["keyword_coverage_percentage"] == 100.0


def test_analyze_model_without_results():

    analysis = analyze_model(
        "qwen3:latest",
        [],
        BENCHMARK_CASES
    )

    assert analysis is None


def test_analyze_model_with_missing_investigation():

    results = [
        {
            "model": "qwen3:latest",
            "case_id": "BENCH-001",
            "execution_type": "llm",
            "response_time_seconds": 5.0,
            "schema_valid": False,
            "evidence_grounded": False,
            "investigation": None
        }
    ]

    analysis = analyze_model(
        "qwen3:latest",
        results,
        BENCHMARK_CASES
    )

    assert analysis["total_cases"] == 1
    assert analysis["keyword_coverage_percentage"] == 0.0

from benchmarks import benchmark_analysis



def test_main_with_missing_results_file(monkeypatch, tmp_path, capsys):

    missing_file = tmp_path / "missing_results.json"

    monkeypatch.setattr(
        benchmark_analysis,
        "RESULTS_FILE",
        missing_file
    )

    benchmark_analysis.main()

    captured = capsys.readouterr()

    assert "Benchmark results file not found." in captured.out


def test_main_with_empty_results(monkeypatch, tmp_path, capsys):

    results_file = tmp_path / "benchmark_results.json"

    results_file.write_text(
        "[]",
        encoding="utf-8"
    )

    output_directory = tmp_path / "results"
    output_directory.mkdir()

    output_file = output_directory / "benchmark_analysis.json"

    monkeypatch.setattr(
        benchmark_analysis,
        "RESULTS_FILE",
        results_file
    )

    monkeypatch.setattr(
        benchmark_analysis,
        "__file__",
        str(tmp_path / "benchmark_analysis.py")
    )

    benchmark_analysis.main()

    captured = capsys.readouterr()

    assert "Analysis completed successfully." in captured.out

    import json

    saved_results = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_results == []


def test_main_with_successful_analysis(
    monkeypatch, tmp_path, capsys
):
    import json

    results_file = tmp_path / "benchmark_results.json"

    results = [
        {
            "model": "qwen3:latest",
            "case_id": "BENCH-001",
            "execution_type": "llm",
            "response_time_seconds": 10.0,
            "schema_valid": True,
            "evidence_grounded": True,
            "investigation": {
                "root_cause_hypothesis": (
                    "Database connection failed."
                )
            }
        }
    ]

    results_file.write_text(
        json.dumps(results),
        encoding="utf-8"
    )

    output_directory = tmp_path / "results"
    output_directory.mkdir()

    output_file = (
        output_directory / "benchmark_analysis.json"
    )

    monkeypatch.setattr(
        benchmark_analysis,
        "RESULTS_FILE",
        results_file
    )

    monkeypatch.setattr(
        benchmark_analysis,
        "__file__",
        str(tmp_path / "benchmark_analysis.py")
    )

    benchmark_analysis.main()

    captured = capsys.readouterr()

    assert "OPSPILOT - LLM BENCHMARK ANALYSIS" in captured.out
    assert "Model: qwen3:latest" in captured.out
    assert "Average response time:" in captured.out
    assert "Schema validity:" in captured.out
    assert "Evidence grounding:" in captured.out
    assert "Root-cause keyword coverage:" in captured.out
    assert "Analysis completed successfully." in captured.out

    saved_results = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert len(saved_results) == 1
    assert saved_results[0]["model"] == "qwen3:latest"
    assert saved_results[0]["total_cases"] == 1
