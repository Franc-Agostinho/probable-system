"""Manual smoke test for the logger module.

Run with: uv run scripts/testing_logging.py
"""

from logger import LoggingConfig, setup_logger

logging_config = LoggingConfig(level="DEBUG", color_enabled=True)
logger = setup_logger(config=logging_config, name="app")

logger.debug("This is a debug message.")
logger.info("This is an info message.")
logger.warning("This is a warning message.")
logger.error("This is an error message.")
logger.critical("This is a critical message.")
