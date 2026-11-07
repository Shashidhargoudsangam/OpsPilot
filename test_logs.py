
import app.log_tools as log_tools

import pytest


@pytest.mark.parametrize(
    "keyword, expected_count",
    [
        ("ERROR", 2),
        ("database", 1),
        ("INFO", 2),
    ]
)
def test_search_logs(tmp_path, monkeypatch, keyword, expected_count):

    # Step 1: Create a temporary log file
    sample_file = tmp_path / "sample_logs.txt"

    sample_file.write_text(
        "\n".join([
            "ERROR payment-service Database connection failed",
            "ERROR payment-service HTTP 500",
            "INFO payment-service Service started",
            "INFO authentication-service Login successful"
        ]),
        encoding="utf-8"
    )

    # Step 2: Point the application to the temporary file
    monkeypatch.setattr(
        log_tools,
        "LOG_FILE",
        sample_file
    )

    # Step 3: Search logs
    results = log_tools.search_logs(keyword)

    # Step 4: Verify results
    assert len(results) == expected_count

    assert all(
        keyword.lower() in line.lower()
        for line in results
    )
