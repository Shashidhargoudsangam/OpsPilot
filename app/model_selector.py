
"""
OpsPilot AI Model Selector.

Selects primary and fallback AI models
based on incident severity.
"""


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
