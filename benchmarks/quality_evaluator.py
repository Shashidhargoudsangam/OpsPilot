from benchmarks.benchmark_analysis import calculate_keyword_coverage

def calculate_evidence_utilization(
    supplied_evidence: list[str],
    supporting_evidence: list[str]
) -> float:
    """Calculate the percentage of supplied evidence cited."""

    if not supplied_evidence:
        return 0.0

    unique_supplied = set(supplied_evidence)
    unique_supported = set(supporting_evidence)

    valid_evidence = unique_supplied.intersection(
        unique_supported
    )

    return round(
        len(valid_evidence) / len(unique_supplied) * 100,
        2
    )


def find_unsupported_evidence(
    supplied_evidence: list[str],
    supporting_evidence: list[str]
) -> list[str]:
    """Find AI evidence that was not supplied."""

    supplied = set(supplied_evidence)

    return [
        item
        for item in supporting_evidence
        if item not in supplied
    ]


def calculate_recommendation_actionability(
    recommendations: list[str]
) -> float:
    """Estimate actionability using diagnostic action verbs."""

    if not recommendations:
        return 0.0

    action_verbs = {
        "check",
        "verify",
        "inspect",
        "review",
        "monitor",
        "investigate",
        "validate",
        "test",
        "restart",
        "collect",
        "compare",
        "measure"
    }

    actionable_count = 0

    for recommendation in recommendations:
        words = {
            word.strip(".,:;!?()").lower()
            for word in recommendation.split()
        }

        if words.intersection(action_verbs):
            actionable_count += 1

    return round(
        actionable_count / len(recommendations) * 100,
        2
    )


def calculate_uncertainty_completeness(
    uncertainty: str
) -> float:
    """Estimate how clearly uncertainty is acknowledged."""

    if not uncertainty or not uncertainty.strip():
        return 0.0

    uncertainty = uncertainty.lower().strip()

    uncertainty_terms = {
        "may",
        "might",
        "possible",
        "unclear",
        "unknown",
        "uncertain",
        "requires",
        "verify",
        "verification",
        "further",
        "cannot",
        "not confirmed"
    }

    has_uncertainty = any(
        term in uncertainty.split()
        or term in uncertainty
        for term in uncertainty_terms
    )

    # Require some explanation rather than a single word.
    has_explanation = len(uncertainty.split()) >= 8

    if has_uncertainty and has_explanation:
        return 100.0

    if has_uncertainty or has_explanation:
        return 50.0

    return 0.0


def calculate_hypothesis_relevance(
    hypothesis: str,
    expected_keywords: list[str]
) -> float:
    """Estimate hypothesis relevance using expected keywords."""

    return calculate_keyword_coverage(
        hypothesis,
        expected_keywords
    )


def evaluate_investigation_quality(
    investigation: dict,
    supplied_evidence: list[str],
    expected_keywords: list[str]
) -> dict:
    """Evaluate investigation quality using heuristic metrics."""

    unsupported = find_unsupported_evidence(
        supplied_evidence,
        investigation["supporting_evidence"]
    )

    evidence_score = calculate_evidence_utilization(
        supplied_evidence,
        investigation["supporting_evidence"]
    )

    recommendation_score = (
        calculate_recommendation_actionability(
            investigation["recommendations"]
        )
    )

    uncertainty_score = calculate_uncertainty_completeness(
        investigation["uncertainty"]
    )

    hypothesis_score = calculate_hypothesis_relevance(
        investigation["root_cause_hypothesis"],
        expected_keywords
    )

    weighted_score = round(
        evidence_score * 0.30
        + recommendation_score * 0.30
        + uncertainty_score * 0.20
        + hypothesis_score * 0.20,
        2
    )

    quality_gate_passed = len(unsupported) == 0

    return {
        "evidence_utilization": evidence_score,
        "recommendation_actionability": recommendation_score,
        "uncertainty_completeness": uncertainty_score,
        "hypothesis_relevance": hypothesis_score,
        "unsupported_evidence": unsupported,
        "quality_gate_passed": quality_gate_passed,
        "overall_quality_score": (
            weighted_score if quality_gate_passed else 0.0
        )
    }
