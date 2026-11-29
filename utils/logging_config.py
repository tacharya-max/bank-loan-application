
import logging
import sys
from pythonjsonlogger.json import JsonFormatter
from contextvars import ContextVar

request_id_context = ContextVar("request_id", default="-")

class RequestIDFilter(logging.Filter):

    def filter(self, record):
        record.request_id = request_id_context.get()
        return True


def setup_logging():

    logger = logging.getLogger()

    logger.setLevel(logging.DEBUG)
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    logging.getLogger("redis").setLevel(logging.WARNING)
    logging.getLogger("passlib").setLevel(logging.WARNING)

    if logger.handlers:
        return

    handler = logging.StreamHandler(sys.stdout)

    formatter = JsonFormatter(
    "%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s"
)

    handler.setFormatter(formatter)
    handler.addFilter(RequestIDFilter())

    logger.addHandler(handler)