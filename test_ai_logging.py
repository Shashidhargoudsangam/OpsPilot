
import json
import pytest
import ollama

from unittest.mock import patch

from app.ai_investigator import investigate_with_ai


def test_ai_investigation_started_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-001",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    ai_response = {
        "root_cause_hypothesis": "Database connection issue",
        "supporting_evidence": [
            "Database connection failed"
        ],
        "recommendations": [
            "Check database health"
        ],
        "confidence": "medium",
        "uncertainty": "Further investigation required"
    }

    mock_response = {
        "message": {
            "content": json.dumps(ai_response)
        }
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=mock_response
    ):

        with caplog.at_level("INFO"):
            investigate_with_ai(ai_input)

    assert (
        "AI investigation started | Incident: INC-LOG-001"
        in caplog.text
    )


def test_no_evidence_warning_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-002",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": []
    }

    with caplog.at_level("WARNING"):
        result = investigate_with_ai(ai_input)

    assert result.confidence == "low"

    assert (
        "No evidence supplied | Incident: INC-LOG-002"
        in caplog.text
    )


def test_successful_investigation_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-003",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    ai_response = {
        "root_cause_hypothesis": "Database connection issue",
        "supporting_evidence": [
            "Database connection failed"
        ],
        "recommendations": [
            "Check database health"
        ],
        "confidence": "medium",
        "uncertainty": "Further investigation required"
    }

    mock_response = {
        "message": {
            "content": json.dumps(ai_response)
        }
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=mock_response
    ):

        with caplog.at_level("INFO"):
            result = investigate_with_ai(ai_input)

    assert result.confidence == "medium"

    assert (
        "AI investigation completed | Incident: INC-LOG-003"
        in caplog.text
    )


def test_ollama_connection_failure_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-004",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        side_effect=ollama.RequestError("Connection refused")
    ):

        with caplog.at_level("ERROR"):

            with pytest.raises(
                RuntimeError,
                match="Cannot connect to Ollama"
            ):
                investigate_with_ai(ai_input)

    assert (
        "Ollama connection failed | Incident: INC-LOG-004"
        in caplog.text
    )


# TEST 5: Unexpected Ollama response structure

def test_unexpected_response_structure_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-005",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    mock_response = {}

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=mock_response
    ):

        with caplog.at_level("ERROR"):

            with pytest.raises(
                RuntimeError,
                match="unexpected response structure"
            ):
                investigate_with_ai(ai_input)

    assert (
        "Invalid Ollama response structure | Incident: INC-LOG-005"
        in caplog.text
    )


# TEST 6: Non-string Ollama response content

def test_non_string_response_content_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-006",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    mock_response = {
        "message": {
            "content": None
        }
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=mock_response
    ):

        with caplog.at_level("ERROR"):

            with pytest.raises(
                RuntimeError,
                match="unexpected response structure"
            ):
                investigate_with_ai(ai_input)

    assert (
        "Invalid Ollama response structure | Incident: INC-LOG-006"
        in caplog.text
    )


# TEST 7: AI returns unsupported evidence

def test_unsupported_evidence_log(caplog):

    ai_input = {
        "incident_id": "INC-LOG-007",
        "service": "payment-service",
        "severity": "high",
        "summary": "Payment requests are failing",
        "evidence": [
            "Database connection failed"
        ]
    }

    ai_response = {
        "root_cause_hypothesis": "Database failure",
        "supporting_evidence": [
            "Server crashed due to memory failure"
        ],
        "recommendations": [
            "Check server memory"
        ],
        "confidence": "medium",
        "uncertainty": "Further investigation required"
    }

    mock_response = {
        "message": {
            "content": json.dumps(ai_response)
        }
    }

    with patch(
        "app.ai_investigator.ollama.chat",
        return_value=mock_response
    ):

        with caplog.at_level("ERROR"):

            with pytest.raises(
                RuntimeError,
                match="AI cited evidence that was not supplied"
            ):
                investigate_with_ai(ai_input)

    assert (
        "AI returned unsupported evidence | Incident: INC-LOG-007"
        in caplog.text
    )
