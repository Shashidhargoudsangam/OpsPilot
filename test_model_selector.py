import pytest

from app.model_selector import select_model


@pytest.mark.parametrize(
    "severity, expected",
    [
        ("critical", ("qwen3:latest", "llama3.2:3b")),
        ("high", ("qwen3:latest", "llama3.2:3b")),
        ("medium", ("llama3.2:3b", "qwen3:latest")),
        ("low", ("llama3.2:3b", "qwen3:latest")),
    ],
)
def test_select_model_by_severity(severity, expected):
    assert select_model(severity) == expected


def test_select_model_with_uppercase_severity():
    assert select_model("CRITICAL") == (
        "qwen3:latest",
        "llama3.2:3b",
    )


def test_select_model_with_invalid_severity():
    with pytest.raises(ValueError, match="Unsupported incident severity"):
        select_model("unknown")