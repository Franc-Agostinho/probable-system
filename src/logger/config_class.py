"""Configuration of the Logging system."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class LoggingConfig:
    """Configuration of the Logging system."""

    level: str = "INFO"  # Default logging level
    console_enabled: bool = True  # Whether to log to the console
    color_enabled: bool = True  # Whether to use colored output in the console
    file_path: Path | None = (
        None  # Path to the log file, if None, file logging is disabled
    )
    rotate: bool = False  # Whether to rotate log files when they reach a certain size
    max_bytes: int = 1_000_000  # Maximum size of a log file before rotation
    backup_count: int = 3  # Number of backup files to keep when rotating
    format: str = (
        "%(asctime)s | %(name)-s | %(levelname)-8s | %(message)s"  # Log message format
    )
    date_format: str = "%Y-%m-%d %H:%M:%S"  # Date format for log messages
    clear_handlers: bool = (
        True  # Whether to clear existing handlers before adding new ones
    )
