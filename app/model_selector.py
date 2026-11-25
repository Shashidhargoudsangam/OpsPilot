
"""
OpsPilot AI Model Selector.

Selects primary and fallback AI models
based on incident severity.
"""


from dataclasses import dataclass
from typing import Literal


FAST_MODEL = "llama3.2:3b"
DEEP_MODEL = "qwen3:latest"

RoutingMode = Literal["legacy", "auto", "fast", "deep"]


@dataclass(frozen=True)
class RoutingDecision:
    """Structured and immutable AI model routing decision."""

    severity: str
    mode: RoutingMode
    evidence_count: int
    primary_model: str | None
    fallback_model: str | None
    reason: str
    requires_llm: bool


MODEL_ROUTING = {
    "critical": {
        "primary": "qwen3:latest",
        "fallback": "llama3.2:3b"
    },
    "high": {
        "primary": "qwen3:latest",
        "fallback": "llama3.2:3b"
    },
    "medium": {
        "primary": "llama3.2:3b",
        "fallback": "qwen3:latest"
    },
    "low": {
        "primary": "llama3.2:3b",
        "fallback": "qwen3:latest"
    }
}


def select_model(severity: str) -> tuple[str, str]:
    """
    Select primary and fallback models
    according to incident severity.
    """

    routing = MODEL_ROUTING.get(severity.lower())

    if routing is None:
        raise ValueError(
            f"Unsupported incident severity: {severity}"
        )

    return (
        routing["primary"],
        routing["fallback"]
    )


def route_model(
    severity: str,
    evidence_count: int,
    mode: RoutingMode = "legacy"
) -> RoutingDecision:
    """Select AI models using a traceable routing policy."""

    # Step 1: Validate incident severity
    if not isinstance(severity, str):
        raise ValueError("Incident severity must be a string.")

    severity = severity.lower()

    if severity not in MODEL_ROUTING:
        raise ValueError(
            f"Unsupported incident severity: {severity}"
        )

    # Step 2: Validate routing mode
    if mode not in ("legacy", "auto", "fast", "deep"):
        raise ValueError(
            f"Unsupported routing mode: {mode}"
        )

    # Step 3: Validate evidence count
    if (
        not isinstance(evidence_count, int)
        or isinstance(evidence_count, bool)
        or evidence_count < 0
    ):
        raise ValueError(
            "Evidence count must be a non-negative integer."
        )

    # Step 4: Avoid unnecessary AI execution
    if evidence_count == 0:
        return RoutingDecision(
            severity=severity,
            mode=mode,
            evidence_count=evidence_count,
            primary_model=None,
            fallback_model=None,
            reason="No evidence available. LLM execution skipped.",
            requires_llm=False
        )

    # Step 5: Apply routing policy
    if mode == "legacy":
        primary, fallback = select_model(severity)
        reason = "Existing severity-based routing policy."

    elif mode == "fast":
        primary, fallback = FAST_MODEL, DEEP_MODEL
        reason = "Explicit fast investigation requested."

    elif mode == "deep":
        primary, fallback = DEEP_MODEL, FAST_MODEL
        reason = "Explicit deep investigation requested."

    elif severity == "critical":
        primary, fallback = FAST_MODEL, DEEP_MODEL
        reason = "Prioritize rapid critical incident triage."

    elif severity == "high":
        primary, fallback = DEEP_MODEL, FAST_MODEL
        reason = "Prioritize detailed high-severity investigation."

    else:
        primary, fallback = FAST_MODEL, DEEP_MODEL
        reason = "Prioritize low-latency investigation."

    # Step 6: Return structured routing decision
    return RoutingDecision(
        severity=severity,
        mode=mode,
        evidence_count=evidence_count,
        primary_model=primary,
        fallback_model=fallback,
        reason=reason,
        requires_llm=True
    )
