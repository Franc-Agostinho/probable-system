"""Logger package — public API."""

from .config_class import LoggingConfig
from .logging_setup import setup_logger

__all__ = [
    # classes
    "LoggingConfig",
    # functions
    "setup_logger",
]
