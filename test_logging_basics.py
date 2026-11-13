import logging

logger = logging.getLogger(__name__)

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger.info("AI investigation started")

logger.warning("No evidence supplied")

logger.error("AI investigation failed")