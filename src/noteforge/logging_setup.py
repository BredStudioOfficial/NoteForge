"""Local rotating logs with user-home paths redacted."""

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

from noteforge.models import data_root


class PrivateFormatter(logging.Formatter):
    def format(self, record):
        value = super().format(record)
        return re.sub(re.escape(str(Path.home())), "<USER>", value, flags=re.IGNORECASE)


def configure_logging():
    directory = data_root() / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("noteforge")
    if logger.handlers:
        return directory
    logger.setLevel(logging.INFO)
    formatter = PrivateFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    for filename, level in (("application.log", logging.INFO), ("errors.log", logging.ERROR)):
        handler = RotatingFileHandler(
            directory / filename, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
        )
        handler.setLevel(level)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    processing = logging.getLogger("noteforge.processing")
    handler = RotatingFileHandler(
        directory / "processing.log", maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(formatter)
    processing.addHandler(handler)
    return directory
