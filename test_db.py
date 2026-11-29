
import logging

from sqlalchemy import text

from database import engine

logger = logging.getLogger(__name__)

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        logger.info("Database connected successfully!")
        logger.info("Database result: %s", result.scalar())

except Exception:
    logger.exception("Database connection failed!")
