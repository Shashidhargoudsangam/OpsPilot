
import logging

import app.logger as logger_module


def test_setup_logging_skips_duplicate_handlers(
    tmp_path,
    monkeypatch
):
    """Verify logging is not configured twice."""

    # Arrange: Create a handler already marked by OpsPilot
    existing_handler = logging.StreamHandler()
    existing_handler._opspilot_handler = True

    root_logger = logging.getLogger()

    # Isolate this test from other logging handlers
    monkeypatch.setattr(
        root_logger,
        "handlers",
        [existing_handler]
    )

    # Use a temporary directory that does not exist yet
    log_dir = tmp_path / "logs"

    monkeypatch.setattr(
        logger_module,
        "LOG_DIR",
        log_dir
    )

    # Act: Configure logging again
    logger_module.setup_logging()

    # Assert: Existing handler prevents duplicate setup
    assert root_logger.handlers == [existing_handler]
    assert not log_dir.exists()
