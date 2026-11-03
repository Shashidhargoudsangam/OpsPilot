
from unittest.mock import patch
from pathlib import Path

from app.log_tools import search_logs


# Simulate the log file being missing
with patch("app.log_tools.LOG_FILE", Path("missing_logs.txt")):
    try:
        search_logs("ERROR")
    except FileNotFoundError as error:
        print("Missing file handled successfully!")
        print(error)
    else:
        print("Test failed: missing file was not detected.")
