"""Setup of the Logging system."""

import logging
from logging import Handler
from logging.handlers import RotatingFileHandler
from pathlib import Path
from config_class import LoggingConfig


def setup_logger(config: LoggingConfig, name: str = "app") -> logging.Logger:
    """Set up a logger based on the provided configuration."""
    # Get or create a logger with the given name; loggers with the same name are shared across the app
    logger = logging.getLogger(name)

    # Set the minimum severity level — messages below this level are ignored
    logger.setLevel(config.level)

    # Remove any existing handlers to avoid duplicate output on repeated setup calls
    if config.clear_handlers:
        logger.handlers.clear()

    # Create a formatter that controls the layout and timestamp format of each log line
    formatter = logging.Formatter(fmt=config.format, datefmt=config.date_format)

    if config.console_enabled:
        # StreamHandler writes log output to the console (stderr by default)
        console_handler = logging.StreamHandler()
        # Attach the formatter so the handler uses the configured layout
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    if config.file_path is not None:
        if config.rotate:
            # RotatingFileHandler writes to a file and creates backups once the file exceeds max_bytes
            file_handler: Handler = RotatingFileHandler(
                filename=config.file_path,
                maxBytes=config.max_bytes,
                backupCount=config.backup_count,
            )
        else:
            # FileHandler writes log output to a plain file with no rotation
            file_handler = logging.FileHandler(config.file_path)

        # Attach the same formatter to the file handler for consistent output
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    # Return the fully configured logger for use by the caller
    return logger


if __name__ == "__main__":
    logger_config = LoggingConfig(level="DEBUG", console_enabled=True)
    logger = setup_logger(config=logger_config, name="app")

    logger.debug("This is a debug message.")
    logger.info("Logger setup complete.")
    logger.warning("This is a warning message.")
    logger.error("This is an error message.")
    logger.critical("This is a critical message.")
