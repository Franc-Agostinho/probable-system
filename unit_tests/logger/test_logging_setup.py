"""Unit tests for ColoredFormatter and setup_logger."""

import logging
import logging.handlers
from pathlib import Path

from logger.config_class import LoggingConfig
from logger.logging_setup import COLORS, RESET, ColoredFormatter, setup_logger


class TestColoredFormatter:
    def _make_record(self, level: str, msg: str = "test message") -> logging.LogRecord:
        record = logging.LogRecord(
            name="test",
            level=getattr(logging, level),
            pathname="",
            lineno=0,
            msg=msg,
            args=(),
            exc_info=None,
        )
        record.levelname = level
        return record

    def test_known_level_colorizes_levelname(self):
        formatter = ColoredFormatter(fmt="%(levelname)s")
        result = formatter.format(self._make_record("DEBUG"))
        assert result == f"{COLORS['DEBUG']}DEBUG{RESET}"

    def test_known_level_colorizes_message(self):
        formatter = ColoredFormatter(fmt="%(message)s")
        result = formatter.format(self._make_record("INFO", "hello"))
        assert result == f"{COLORS['INFO']}hello{RESET}"

    def test_unknown_level_no_color(self):
        formatter = ColoredFormatter(fmt="%(levelname)s")
        record = self._make_record("DEBUG")
        record.levelname = "CUSTOM"
        result = formatter.format(record)
        # Unknown levels get no color prefix — only RESET is appended
        assert result == f"CUSTOM{RESET}"

    def test_all_defined_levels_have_colors(self):
        formatter = ColoredFormatter(fmt="%(levelname)s")
        for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            result = formatter.format(self._make_record(level))
            assert COLORS[level] in result

    def test_reset_code_appended_to_levelname(self):
        formatter = ColoredFormatter(fmt="%(levelname)s")
        result = formatter.format(self._make_record("WARNING"))
        assert result.endswith(RESET)

    def test_message_args_are_interpolated(self):
        formatter = ColoredFormatter(fmt="%(message)s")
        record = self._make_record("INFO", "value=%s")
        record.args = (42,)
        result = formatter.format(record)
        assert result == f"{COLORS['INFO']}value=42{RESET}"

    def test_record_is_not_mutated(self):
        formatter = ColoredFormatter(fmt="%(levelname)s | %(message)s")
        record = self._make_record("ERROR", "boom")
        formatter.format(record)
        assert record.levelname == "ERROR"
        assert record.msg == "boom"

    def test_returns_string(self):
        formatter = ColoredFormatter()
        record = self._make_record("ERROR", "boom")
        result = formatter.format(record)
        assert isinstance(result, str)


class TestSetupLogger:
    def setup_method(self):
        # Isolate each test by removing any lingering handlers from the named logger
        logging.getLogger("test_logger").handlers.clear()

    def test_returns_logger_instance(self):
        config = LoggingConfig(console_enabled=False)
        logger = setup_logger(config, name="test_logger")
        assert isinstance(logger, logging.Logger)

    def test_logger_name(self):
        config = LoggingConfig(console_enabled=False)
        logger = setup_logger(config, name="my_app")
        assert logger.name == "my_app"

    def test_logger_level_debug(self):
        config = LoggingConfig(level="DEBUG", console_enabled=False)
        logger = setup_logger(config, name="test_logger")
        assert logger.level == logging.DEBUG

    def test_logger_level_warning(self):
        config = LoggingConfig(level="WARNING", console_enabled=False)
        logger = setup_logger(config, name="test_logger")
        assert logger.level == logging.WARNING

    def test_console_handler_added(self):
        config = LoggingConfig(console_enabled=True, color_enabled=False)
        logger = setup_logger(config, name="test_logger")
        stream_handlers = [
            h for h in logger.handlers if isinstance(h, logging.StreamHandler)
        ]
        assert len(stream_handlers) == 1

    def test_no_console_handler_when_disabled(self):
        config = LoggingConfig(console_enabled=False)
        logger = setup_logger(config, name="test_logger")
        stream_handlers = [
            h for h in logger.handlers if type(h) is logging.StreamHandler
        ]
        assert len(stream_handlers) == 0

    def test_colored_formatter_used_when_color_enabled(self):
        config = LoggingConfig(console_enabled=True, color_enabled=True)
        logger = setup_logger(config, name="test_logger")
        stream_handler = next(
            h for h in logger.handlers if isinstance(h, logging.StreamHandler)
        )
        assert isinstance(stream_handler.formatter, ColoredFormatter)

    def test_plain_formatter_used_when_color_disabled(self):
        config = LoggingConfig(console_enabled=True, color_enabled=False)
        logger = setup_logger(config, name="test_logger")
        stream_handler = next(
            h for h in logger.handlers if isinstance(h, logging.StreamHandler)
        )
        assert type(stream_handler.formatter) is logging.Formatter

    def test_no_file_handler_when_file_path_none(self):
        config = LoggingConfig(console_enabled=False, file_path=None)
        logger = setup_logger(config, name="test_logger")
        file_handlers = [
            h for h in logger.handlers if isinstance(h, logging.FileHandler)
        ]
        assert len(file_handlers) == 0

    def test_file_handler_added(self, tmp_path: Path):
        log_file = tmp_path / "test.log"
        config = LoggingConfig(console_enabled=False, file_path=log_file)
        logger = setup_logger(config, name="test_logger")
        file_handlers = [
            h for h in logger.handlers if isinstance(h, logging.FileHandler)
        ]
        assert len(file_handlers) == 1
        # Cleanup
        for h in logger.handlers:
            h.close()

    def test_rotating_file_handler_when_rotate_true(self, tmp_path: Path):
        log_file = tmp_path / "rotating.log"
        config = LoggingConfig(console_enabled=False, file_path=log_file, rotate=True)
        logger = setup_logger(config, name="test_logger")
        rotating_handlers = [
            h
            for h in logger.handlers
            if isinstance(h, logging.handlers.RotatingFileHandler)
        ]
        assert len(rotating_handlers) == 1
        for h in logger.handlers:
            h.close()

    def test_plain_file_handler_when_rotate_false(self, tmp_path: Path):
        log_file = tmp_path / "plain.log"
        config = LoggingConfig(console_enabled=False, file_path=log_file, rotate=False)
        logger = setup_logger(config, name="test_logger")
        # Should be FileHandler but NOT RotatingFileHandler
        plain = [h for h in logger.handlers if type(h) is logging.FileHandler]
        assert len(plain) == 1
        for h in logger.handlers:
            h.close()

    def test_rotating_handler_max_bytes(self, tmp_path: Path):
        log_file = tmp_path / "rotating.log"
        config = LoggingConfig(
            console_enabled=False,
            file_path=log_file,
            rotate=True,
            max_bytes=5000,
            backup_count=2,
        )
        logger = setup_logger(config, name="test_logger")
        handler = next(
            h
            for h in logger.handlers
            if isinstance(h, logging.handlers.RotatingFileHandler)
        )
        assert handler.maxBytes == 5000
        assert handler.backupCount == 2
        for h in logger.handlers:
            h.close()

    def test_clear_handlers_removes_existing(self):
        config = LoggingConfig(
            console_enabled=True, color_enabled=False, clear_handlers=True
        )
        logger = setup_logger(config, name="test_logger")
        # Call again — should replace, not accumulate
        logger = setup_logger(config, name="test_logger")
        stream_handlers = [
            h for h in logger.handlers if type(h) is logging.StreamHandler
        ]
        assert len(stream_handlers) == 1

    def test_clear_handlers_false_accumulates(self):
        config_clear = LoggingConfig(
            console_enabled=True, color_enabled=False, clear_handlers=True
        )
        setup_logger(config_clear, name="test_logger")

        config_no_clear = LoggingConfig(
            console_enabled=True, color_enabled=False, clear_handlers=False
        )
        logger = setup_logger(config_no_clear, name="test_logger")
        stream_handlers = [
            h for h in logger.handlers if type(h) is logging.StreamHandler
        ]
        assert len(stream_handlers) == 2

    def test_formatter_uses_config_format(self):
        custom_fmt = "%(levelname)s - %(message)s"
        config = LoggingConfig(
            console_enabled=True, color_enabled=False, format=custom_fmt
        )
        logger = setup_logger(config, name="test_logger")
        handler = next(
            h for h in logger.handlers if isinstance(h, logging.StreamHandler)
        )
        assert handler.formatter._fmt == custom_fmt

    def test_formatter_uses_config_date_format(self):
        custom_datefmt = "%H:%M:%S"
        config = LoggingConfig(
            console_enabled=True, color_enabled=False, date_format=custom_datefmt
        )
        logger = setup_logger(config, name="test_logger")
        handler = next(
            h for h in logger.handlers if isinstance(h, logging.StreamHandler)
        )
        assert handler.formatter.datefmt == custom_datefmt

    def test_colored_console_does_not_leak_ansi_into_file(self, tmp_path: Path):
        log_file = tmp_path / "mixed.log"
        config = LoggingConfig(
            console_enabled=True, color_enabled=True, file_path=log_file
        )
        logger = setup_logger(config, name="test_logger")
        logger.error("boom")
        for h in logger.handlers:
            h.close()
        content = log_file.read_text(encoding="utf-8")
        assert "boom" in content
        assert "\033[" not in content
