
import pytest

from benchmarks.benchmark_runner import evaluate_response


def test_valid_ai_response():

    response = """
    {
        "root_cause_hypothesis": "Database connection failed.",
        "supporting_evidence": [
            "Database connection failed"
        ],
        "recommendations": [
            "Check database connectivity."
        ],
        "confidence": "medium",
        "uncertainty": "Further investigation is required."
    }
    """

    supplied_evidence = [
        "Database connection failed"
    ]

    result = evaluate_response(
        response,
        supplied_evidence
    )

    assert result["schema_valid"] is True
    assert result["evidence_grounded"] is True
    assert result["unsupported_evidence"] == []


def test_unsupported_ai_evidence():

    response = """
    {
        "root_cause_hypothesis": "Database connection failed.",
        "supporting_evidence": [
            "Database connection failed",
            "Server CPU usage reached 100 percent"
        ],
        "recommendations": [
            "Check database connectivity."
        ],
        "confidence": "medium",
        "uncertainty": "Further investigation is required."
    }
    """

    supplied_evidence = [
        "Database connection failed"
    ]

    result = evaluate_response(
        response,
        supplied_evidence
    )

    assert result["schema_valid"] is True
    assert result["evidence_grounded"] is False
    assert "Server CPU usage reached 100 percent" in result["unsupported_evidence"]


def test_invalid_json_response():

    response = "This is not valid JSON"

    supplied_evidence = [
        "Database connection failed"
    ]

    result = evaluate_response(
        response,
        supplied_evidence
    )

    assert result["schema_valid"] is False
    assert result["investigation"] is None
    assert result["validation_error"] is not None


def test_missing_required_field():

    response = """
    {
        "root_cause_hypothesis": "Database connection failed.",
        "supporting_evidence": [],
        "recommendations": [],
        "confidence": "medium"
    }
    """

    supplied_evidence = []

    result = evaluate_response(
        response,
        supplied_evidence
    )

    assert result["schema_valid"] is False
    assert result["investigation"] is None
    assert result["validation_error"] is not None

def test_non_string_ai_response():

    response = None

    supplied_evidence = [
        "Database connection failed"
    ]

    result = evaluate_response(
        response,
        supplied_evidence
    )

    assert result["schema_valid"] is False
    assert result["investigation"] is None
    assert result["validation_error"] is not None


from benchmarks import benchmark_runner


def test_no_evidence_benchmark():

    case = {
        "case_id": "BENCH-TEST-001",
        "title": "No Evidence Test",
        "incident": {},
        "evidence": []
    }

    result = benchmark_runner.run_benchmark(
        "qwen3:latest",
        case
    )

    assert result["schema_valid"] is True
    assert result["evidence_grounded"] is True
    assert result["execution_type"] == "deterministic_no_evidence"
    assert result["investigation"]["confidence"] == "low"


def test_successful_benchmark_with_mock(monkeypatch):

    case = {
        "case_id": "BENCH-TEST-002",
        "title": "Database Test",
        "incident": {
            "service": "payment-service"
        },
        "evidence": [
            "Database connection failed"
        ]
    }

    def fake_chat(**kwargs):

        return {
            "message": {
                "content": """
                {
                    "root_cause_hypothesis": "Database connection failed.",
                    "supporting_evidence": [
                        "Database connection failed"
                    ],
                    "recommendations": [
                        "Check database connectivity."
                    ],
                    "confidence": "medium",
                    "uncertainty": "Further investigation required."
                }
                """
            }
        }

    monkeypatch.setattr(
        benchmark_runner.ollama,
        "chat",
        fake_chat
    )

    result = benchmark_runner.run_benchmark(
        "qwen3:latest",
        case
    )

    assert result["schema_valid"] is True
    assert result["evidence_grounded"] is True
    assert result["execution_type"] == "llm"
    assert result["error"] is None


def test_benchmark_handles_ollama_failure(monkeypatch):

    case = {
        "case_id": "BENCH-TEST-003",
        "title": "Connection Failure Test",
        "incident": {
            "service": "payment-service"
        },
        "evidence": [
            "Database connection failed"
        ]
    }

    def fake_chat(**kwargs):
        raise RuntimeError("Simulated Ollama failure")

    monkeypatch.setattr(
        benchmark_runner.ollama,
        "chat",
        fake_chat
    )

    result = benchmark_runner.run_benchmark(
        "qwen3:latest",
        case
    )

    assert result["schema_valid"] is False
    assert result["error"] == "Simulated Ollama failure"
    assert result["investigation"] is None


def test_main_runs_benchmarks_and_saves_results(
    monkeypatch, tmp_path, capsys
):
    import json

    output_directory = tmp_path / "results"

    monkeypatch.setattr(
        benchmark_runner, "RESULTS_DIR", output_directory
    )
    monkeypatch.setattr(
        benchmark_runner, "MODELS", ["qwen3:latest"]
    )
    monkeypatch.setattr(
        benchmark_runner,
        "BENCHMARK_CASES",
        [{
            "case_id": "TEST-001",
            "title": "Database Test",
            "evidence": ["Database connection failed"]
        }]
    )

    def fake_run_benchmark(model, case):
        return {
            "model": model,
            "case_id": case["case_id"],
            "response_time_seconds": 2.5,
            "schema_valid": True,
            "evidence_grounded": True
        }

    monkeypatch.setattr(
        benchmark_runner, "run_benchmark", fake_run_benchmark
    )

    benchmark_runner.main()

    output_file = output_directory / "benchmark_results.json"
    saved_results = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert len(saved_results) == 1
    assert saved_results[0]["model"] == "qwen3:latest"
    assert saved_results[0]["case_id"] == "TEST-001"

    captured = capsys.readouterr()
    assert "Benchmark completed." in captured.out
    assert "Total results: 1" in captured.out


def test_main_with_multiple_models_and_cases(
    monkeypatch, tmp_path
):
    import json

    output_directory = tmp_path / "results"

    monkeypatch.setattr(
        benchmark_runner, "RESULTS_DIR", output_directory
    )
    monkeypatch.setattr(
        benchmark_runner,
        "MODELS",
        ["qwen3:latest", "llama3.2:3b"]
    )
    monkeypatch.setattr(
        benchmark_runner,
        "BENCHMARK_CASES",
        [
            {"case_id": "TEST-001"},
            {"case_id": "TEST-002"}
        ]
    )

    calls = []

    def fake_run_benchmark(model, case):
        calls.append((model, case["case_id"]))

        return {
            "model": model,
            "case_id": case["case_id"],
            "response_time_seconds": 1.0,
            "schema_valid": True,
            "evidence_grounded": True
        }

    monkeypatch.setattr(
        benchmark_runner, "run_benchmark", fake_run_benchmark
    )

    benchmark_runner.main()

    output_file = output_directory / "benchmark_results.json"
    saved_results = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert len(calls) == 4
    assert len(saved_results) == 4
    assert saved_results[0]["model"] == "qwen3:latest"
    assert saved_results[2]["model"] == "llama3.2:3b"


def test_benchmark_handles_non_string_response_content(
    monkeypatch
):
    case = {
        "case_id": "BENCH-TEST-004",
        "title": "Non-string Response Test",
        "incident": {
            "service": "payment-service"
        },
        "evidence": [
            "Database connection failed"
        ]
    }

    def fake_chat(**kwargs):
        return {
            "message": {
                "content": {
                    "unexpected": "dictionary instead of string"
                }
            }
        }

    monkeypatch.setattr(
        benchmark_runner.ollama,
        "chat",
        fake_chat
    )

    result = benchmark_runner.run_benchmark(
        "qwen3:latest",
        case
    )

    assert result["schema_valid"] is False
    assert result["evidence_grounded"] is False
    assert result["investigation"] is None
    assert result["error"] == (
        "Model returned non-string response content."
    )
