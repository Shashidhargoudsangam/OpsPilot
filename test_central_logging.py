
from app.logger import setup_logging, LOG_FILE
import logging

# Configure OpsPilot logging
setup_logging()

# Create a test logger
logger = logging.getLogger("opspilot.test")

# Generate test messages
logger.info("Central logging system started")
logger.warning("This is a warning test")
logger.error("This is an error test")

print("Central logging test completed.")
print(f"Log file location: {LOG_FILE}")
