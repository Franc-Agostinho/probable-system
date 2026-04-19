"""Smoke test entry point — run with: uv run -m src.logger"""

from .config_class import LoggingConfig
from .logging_setup import setup_logger

if __name__ == "__main__":
    logger_config = LoggingConfig(level="DEBUG", console_enabled=True, color_enabled=True)
    logger = setup_logger(config=logger_config, name="app")

    logger.debug("This is a debug message.")
    logger.info("Logger setup complete.")
    logger.warning("This is a warning message.")
    logger.error("This is an error message.")
    logger.critical("This is a critical message.")
