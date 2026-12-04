
import logging
from app.runtime_security import secure_runtime_file
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Log file location
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "opspilot.log"


def setup_logging():

    # Get the root logger
    root_logger = logging.getLogger()

    # Set logging level
    root_logger.setLevel(logging.INFO)

    # Check whether OpsPilot logging is already configured
    if any(
        getattr(handler, "_opspilot_handler", False)
        for handler in root_logger.handlers
    ):
        return

    # Create logs directory if it does not exist
    secure_runtime_file(LOG_FILE)

    # Create log format
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - "
        "%(levelname)s - %(message)s"
    )

    # Create file handler
    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8"
    )

    # Create terminal handler
    console_handler = logging.StreamHandler()

    # Apply formatting
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Mark handlers as OpsPilot handlers
    file_handler._opspilot_handler = True
    console_handler._opspilot_handler = True

    # Add handlers to root logger
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
