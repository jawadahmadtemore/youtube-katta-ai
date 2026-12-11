"""Structured logging setup."""
import logging, sys
def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s", stream=sys.stdout)
def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
