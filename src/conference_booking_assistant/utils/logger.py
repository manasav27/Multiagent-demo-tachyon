"""Consistent application logging."""

import logging
import os


def get_logger(name: str) -> logging.Logger:
    """Return a consistently configured logger without duplicate handlers."""
    level = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)
    logger = logging.getLogger(name)
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=level,
            format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        )
    logger.setLevel(level)
    return logger
