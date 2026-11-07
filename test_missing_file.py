import app.log_tools as log_tools

import pytest


def test_missing_log_file(tmp_path, monkeypatch):

    # Step 1: Create a path that does not exist
    missing_file = tmp_path / "missing_logs.txt"

    # Step 2: Replace the actual log file path
    monkeypatch.setattr(
        log_tools,
        "LOG_FILE",
        missing_file
    )

    # Step 3: Verify missing file handling
    with pytest.raises(
        FileNotFoundError,
        match="Log file not found"
    ):
        log_tools.search_logs("ERROR")

    # Step 4: Verify the file is still missing
    assert not missing_file.exists()