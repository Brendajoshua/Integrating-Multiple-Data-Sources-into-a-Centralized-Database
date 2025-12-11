import logging
import os

def setup_logger(name: str = "project", level: str | None = None) -> logging.Logger:
    """
    Configure and return a logger.
    """
    # Determine log level
    level = (level or os.getenv("LOG_LEVEL") or "INFO").upper()
    level_num = getattr(logging, level, logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(level_num)

    # Avoid duplicate handlers on repeated imports
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(level_num)

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)

        logger.addHandler(handler)

    logger.propagate = False
    return logger
