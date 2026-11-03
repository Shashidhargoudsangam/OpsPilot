
from pathlib import Path


# Find the project folder relative to this Python file
PROJECT_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_DIR / "data" / "sample_logs.txt"


def search_logs(keyword: str) -> list[str]:
    """Find log lines containing a keyword."""

    if not keyword or not keyword.strip():
        raise ValueError("Search keyword cannot be empty.")

    if not LOG_FILE.exists():
        raise FileNotFoundError(
            f"Log file not found: {LOG_FILE}"
        )

    with LOG_FILE.open("r", encoding="utf-8") as file:
        lines = file.readlines()

    matches = [
        line.strip()
        for line in lines
        if keyword.lower() in line.lower()
    ]

    return matches
