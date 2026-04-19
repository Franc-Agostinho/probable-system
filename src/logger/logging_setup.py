"""Setup of the Logging system."""

import logging
from logging import Handler
from logging.handlers import RotatingFileHandler
from .config_class import LoggingConfig

### Setting up the color formatter

# Map each log level name to its ANSI escape code color
COLORS = {
    "DEBUG": "\033[36m",  # Cyan
    "INFO": "\033[32m",  # Green
    "WARNING": "\033[33m",  # Yellow
    "ERROR": "\033[31m",  # Red
    "CRITICAL": "\033[1;31m",  # Bold red
}
# ANSI escape code that resets all formatting back to the terminal default
RESET = "\033[0m"


class ColoredFormatter(logging.Formatter):
    """Custom formatter that adds color to log messages based on their severity level."""

    def format(self, record: logging.LogRecord) -> str:
        # Get the color code for the current log level, or empty string if not found
        color = COLORS.get(record.levelname, "")
        # Wrap the level name in the color code and reset code for colored output
        record.levelname = f"{color}{record.levelname}{RESET}"
        # Wrap the message in the color code and reset code for colored output
        record.msg = f"{color}{record.msg}{RESET}"
        # Call the base class to format the rest of the message as usual
        return super().format(record)


### Main function to set up the logger based on the provided configuration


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
        if config.color_enabled:
            console_handler.setFormatter(
                ColoredFormatter(fmt=config.format, datefmt=config.date_format)
            )
        # Attach the formatter so the handler uses the configured layout
        else:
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


logger_config = LoggingConfig(level="DEBUG", console_enabled=True)
logger = setup_logger(config=logger_config, name="app")

logger.debug("This is a debug message.")
logger.info("Logger setup complete.")
logger.warning("This is a warning message.")
logger.error("This is an error message.")
logger.critical("This is a critical message.")
