import logging

from utils.logging_config import setup_logging

setup_logging()

logger = logging.getLogger(__name__)

logger.info("Bank Loan Application started")
logger.warning("Login attempt limit approaching")
logger.error("Loan creation failed")