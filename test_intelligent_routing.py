"""Tests for intelligent AI model routing."""

from dataclasses import FrozenInstanceError, asdict

import pytest

from app.model_selector import (
    FAST_MODEL,
    DEEP_MODEL,
    RoutingDecision,
    route_model,
    select_model
)


@pytest.mark.parametrize(
    "mode, severity, expected_primary",
    [
        ("legacy", "low", FAST_MODEL),
        ("legacy", "medium", FAST_MODEL),
        ("legacy", "high", DEEP_MODEL),
        ("legacy", "critical", DEEP_MODEL),

        ("auto", "low", FAST_MODEL),
        ("auto", "medium", FAST_MODEL),
        ("auto", "high", DEEP_MODEL),
        ("auto", "critical", FAST_MODEL),

        ("fast", "low", FAST_MODEL),
        ("fast", "medium", FAST_MODEL),
        ("fast", "high", FAST_MODEL),
        ("fast", "critical", FAST_MODEL),

        ("deep", "low", DEEP_MODEL),
        ("deep", "medium", DEEP_MODEL),
        ("deep", "high", DEEP_MODEL),
        ("deep", "critical", DEEP_MODEL),
    ]
)
def test_routing_policy_matrix(
    mode,
    severity,
    expected_primary
):
    decision = route_model(
        severity=severity,
        evidence_count=5,
        mode=mode
    )

    expected_fallback = (
        DEEP_MODEL
        if expected_primary == FAST_MODEL
        else FAST_MODEL
    )

    assert isinstance(decision, RoutingDecision)
    assert decision.primary_model == expected_primary
    assert decision.fallback_model == expected_fallback
    assert decision.severity == severity
    assert decision.mode == mode
    assert decision.evidence_count == 5
    assert decision.requires_llm is True
    assert decision.reason.strip()


@pytest.mark.parametrize(
    "mode",
    ["legacy", "auto", "fast", "deep"]
)
def test_no_evidence_skips_llm(mode):

    decision = route_model(
        severity="critical",
        evidence_count=0,
        mode=mode
    )

    assert decision.primary_model is None
    assert decision.fallback_model is None
    assert decision.requires_llm is False
    assert decision.evidence_count == 0
    assert "No evidence" in decision.reason


@pytest.mark.parametrize(
    "severity, count, mode, expected_error",
    [
        (
            "unknown", 5, "auto",
            "Unsupported incident severity"
        ),
        (
            None, 5, "auto",
            "Incident severity must be a string"
        ),
        (
            "high", 5, "invalid",
            "Unsupported routing mode"
        ),
        (
            "high", -1, "auto",
            "Evidence count must be"
        ),
        (
            "high", 2.5, "auto",
            "Evidence count must be"
        ),
        (
            "high", True, "auto",
            "Evidence count must be"
        ),
        (
            "high", False, "auto",
            "Evidence count must be"
        ),
        (
            "high", "5", "auto",
            "Evidence count must be"
        ),
        (
            "high", None, "auto",
            "Evidence count must be"
        ),
    ]
)
def test_invalid_routing_inputs(
    severity,
    count,
    mode,
    expected_error
):
    with pytest.raises(
        ValueError,
        match=expected_error
    ):
        route_model(severity, count, mode)


def test_uppercase_severity_normalization():

    decision = route_model(
        "CRITICAL",
        5,
        "auto"
    )

    assert decision.severity == "critical"
    assert decision.primary_model == FAST_MODEL


def test_default_routing_mode():

    decision = route_model("critical", 5)

    assert decision.mode == "legacy"

    assert (
        decision.primary_model,
        decision.fallback_model
    ) == select_model("critical")


def test_routing_decision_is_immutable():

    decision = route_model("critical", 5, "auto")

    with pytest.raises(FrozenInstanceError):
        decision.primary_model = DEEP_MODEL


def test_routing_decision_serialization():

    decision = route_model("critical", 5, "auto")

    data = asdict(decision)

    assert data == {
        "severity": "critical",
        "mode": "auto",
        "evidence_count": 5,
        "primary_model": FAST_MODEL,
        "fallback_model": DEEP_MODEL,
        "reason": "Prioritize rapid critical incident triage.",
        "requires_llm": True
    }


def test_single_evidence_boundary():

    decision = route_model("medium", 1, "auto")

    assert decision.requires_llm is True
    assert decision.evidence_count == 1
    assert decision.primary_model == FAST_MODEL


def test_large_evidence_count():

    decision = route_model("high", 10000, "auto")

    assert decision.evidence_count == 10000
    assert decision.requires_llm is True
    assert decision.primary_model == DEEP_MODEL
