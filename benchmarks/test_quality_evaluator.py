
from benchmarks.quality_evaluator import (
    calculate_evidence_utilization,
    find_unsupported_evidence
)


def test_full_evidence_utilization():
    supplied = ["Error A", "Error B"]
    supported = ["Error A", "Error B"]

    assert calculate_evidence_utilization(
        supplied, supported
    ) == 100.0


def test_partial_evidence_utilization():
    supplied = ["Error A", "Error B", "Error C"]
    supported = ["Error A", "Error B"]

    assert calculate_evidence_utilization(
        supplied, supported
    ) == 66.67


def test_zero_evidence_utilization():
    supplied = ["Error A", "Error B"]
    supported = []

    assert calculate_evidence_utilization(
        supplied, supported
    ) == 0.0


def test_empty_supplied_evidence():
    assert calculate_evidence_utilization(
        [], []
    ) == 0.0


def test_duplicate_evidence():
    supplied = ["Error A", "Error A", "Error B"]
    supported = ["Error A"]

    assert calculate_evidence_utilization(
        supplied, supported
    ) == 50.0


def test_unsupported_evidence_detected():
    supplied = ["Error A"]
    supported = ["Error A", "Fake Error"]

    assert find_unsupported_evidence(
        supplied, supported
    ) == ["Fake Error"]


def test_no_unsupported_evidence():
    supplied = ["Error A", "Error B"]
    supported = ["Error A"]

    assert find_unsupported_evidence(
        supplied, supported
    ) == []


def test_unsupported_evidence_with_empty_input():
    assert find_unsupported_evidence(
        [], ["Fake Error"]
    ) == ["Fake Error"]


from benchmarks.quality_evaluator import (
    calculate_recommendation_actionability
)


def test_all_recommendations_actionable():
    recommendations = [
        "Check database connectivity.",
        "Review application logs.",
        "Verify server availability."
    ]

    assert calculate_recommendation_actionability(
        recommendations
    ) == 100.0


def test_partial_recommendation_actionability():
    recommendations = [
        "Check database connectivity.",
        "The system has a problem.",
        "Review application logs."
    ]

    assert calculate_recommendation_actionability(
        recommendations
    ) == 66.67


def test_no_actionable_recommendations():
    recommendations = [
        "The system is broken.",
        "Something went wrong."
    ]

    assert calculate_recommendation_actionability(
        recommendations
    ) == 0.0


def test_empty_recommendations():
    assert calculate_recommendation_actionability(
        []
    ) == 0.0


def test_case_insensitive_action_verbs():
    recommendations = [
        "CHECK database connectivity.",
        "VERIFY server health."
    ]

    assert calculate_recommendation_actionability(
        recommendations
    ) == 100.0


def test_action_verb_with_punctuation():
    recommendations = [
        "Check: database connectivity.",
        "Review, application logs."
    ]

    assert calculate_recommendation_actionability(
        recommendations
    ) == 100.0


from benchmarks.quality_evaluator import (
    calculate_uncertainty_completeness
)


def test_detailed_uncertainty():
    text = (
        "The database timeout may be caused by network "
        "issues and requires further verification."
    )

    assert calculate_uncertainty_completeness(text) == 100.0


def test_short_uncertainty():
    assert calculate_uncertainty_completeness(
        "Unknown."
    ) == 50.0


def test_uncertainty_without_keywords():
    text = (
        "The database server experienced several "
        "connection problems during payment processing."
    )

    assert calculate_uncertainty_completeness(text) == 50.0


def test_no_uncertainty_information():
    assert calculate_uncertainty_completeness(
        "Database failed."
    ) == 0.0


def test_empty_uncertainty():
    assert calculate_uncertainty_completeness(
        ""
    ) == 0.0


def test_whitespace_uncertainty():
    assert calculate_uncertainty_completeness(
        "   "
    ) == 0.0


def test_case_insensitive_uncertainty():
    text = (
        "FURTHER VERIFICATION IS REQUIRED TO "
        "CONFIRM THE DATABASE CONNECTION FAILURE."
    )

    assert calculate_uncertainty_completeness(text) == 100.0


from benchmarks.quality_evaluator import (
    calculate_hypothesis_relevance
)


def test_full_hypothesis_relevance():
    hypothesis = "Database connection failed due to timeout."
    keywords = ["database", "connection", "timeout"]

    assert calculate_hypothesis_relevance(
        hypothesis, keywords
    ) == 100.0


def test_partial_hypothesis_relevance():
    hypothesis = "Database connection failed."
    keywords = ["database", "connection", "timeout"]

    assert calculate_hypothesis_relevance(
        hypothesis, keywords
    ) == 66.67


def test_zero_hypothesis_relevance():
    hypothesis = "The server is running normally."
    keywords = ["database", "connection"]

    assert calculate_hypothesis_relevance(
        hypothesis, keywords
    ) == 0.0


def test_empty_hypothesis_keywords():
    hypothesis = "Database connection failed."

    assert calculate_hypothesis_relevance(
        hypothesis, []
    ) == 0.0


def test_case_insensitive_hypothesis():
    hypothesis = "DATABASE CONNECTION FAILED."
    keywords = ["database", "connection"]

    assert calculate_hypothesis_relevance(
        hypothesis, keywords
    ) == 100.0


from benchmarks.quality_evaluator import (
    evaluate_investigation_quality
)


def create_sample_investigation():
    return {
        "root_cause_hypothesis": (
            "Database connection failed due to timeout."
        ),
        "supporting_evidence": [
            "Database connection failed",
            "Connection timeout after 30 seconds"
        ],
        "recommendations": [
            "Check database connectivity.",
            "Review application logs."
        ],
        "confidence": "medium",
        "uncertainty": (
            "The exact database failure cause remains "
            "unclear and requires further verification."
        )
    }


def test_overall_quality_score():
    investigation = create_sample_investigation()

    supplied = [
        "Database connection failed",
        "Connection timeout after 30 seconds",
        "Payment API returned HTTP 500"
    ]

    result = evaluate_investigation_quality(
        investigation,
        supplied,
        ["database", "connection", "timeout"]
    )

    assert result["overall_quality_score"] == 90.0
    assert result["quality_gate_passed"] is True
    assert result["unsupported_evidence"] == []


def test_fabricated_evidence_fails_quality_gate():
    investigation = create_sample_investigation()

    investigation["supporting_evidence"].append(
        "Database server was hacked"
    )

    supplied = [
        "Database connection failed",
        "Connection timeout after 30 seconds"
    ]

    result = evaluate_investigation_quality(
        investigation,
        supplied,
        ["database", "connection", "timeout"]
    )

    assert result["quality_gate_passed"] is False
    assert result["overall_quality_score"] == 0.0
    assert result["unsupported_evidence"] == [
        "Database server was hacked"
    ]


def test_weak_investigation_quality():
    investigation = {
        "root_cause_hypothesis": "Something happened.",
        "supporting_evidence": [],
        "recommendations": ["There is a problem."],
        "confidence": "low",
        "uncertainty": "Unknown."
    }

    result = evaluate_investigation_quality(
        investigation,
        ["Database connection failed"],
        ["database", "connection"]
    )

    assert result["evidence_utilization"] == 0.0
    assert result["recommendation_actionability"] == 0.0
    assert result["uncertainty_completeness"] == 50.0
    assert result["hypothesis_relevance"] == 0.0
    assert result["overall_quality_score"] == 10.0
    assert result["quality_gate_passed"] is True


def test_perfect_heuristic_quality_score():
    investigation = create_sample_investigation()

    supplied = [
        "Database connection failed",
        "Connection timeout after 30 seconds"
    ]

    result = evaluate_investigation_quality(
        investigation,
        supplied,
        ["database", "connection", "timeout"]
    )

    assert result["overall_quality_score"] == 100.0
    assert result["quality_gate_passed"] is True


def test_empty_investigation_quality():
    investigation = {
        "root_cause_hypothesis": "",
        "supporting_evidence": [],
        "recommendations": [],
        "confidence": "low",
        "uncertainty": ""
    }

    result = evaluate_investigation_quality(
        investigation,
        [],
        []
    )

    assert result["overall_quality_score"] == 0.0
    assert result["quality_gate_passed"] is True
