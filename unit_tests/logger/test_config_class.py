"""Unit tests for LoggingConfig."""

from pathlib import Path

import pytest

from logger.config_class import LoggingConfig


class TestLoggingConfigDefaults:
    def test_default_level(self):
        config = LoggingConfig()
        assert config.level == "INFO"

    def test_default_console_enabled(self):
        config = LoggingConfig()
        assert config.console_enabled is True

    def test_default_color_enabled(self):
        config = LoggingConfig()
        assert config.color_enabled is True

    def test_default_file_path_is_none(self):
        config = LoggingConfig()
        assert config.file_path is None

    def test_default_rotate_is_false(self):
        config = LoggingConfig()
        assert config.rotate is False

    def test_default_max_bytes(self):
        config = LoggingConfig()
        assert config.max_bytes == 1_000_000

    def test_default_backup_count(self):
        config = LoggingConfig()
        assert config.backup_count == 3

    def test_default_clear_handlers(self):
        config = LoggingConfig()
        assert config.clear_handlers is True

    def test_default_format_contains_levelname(self):
        config = LoggingConfig()
        assert "%(levelname)" in config.format

    def test_default_date_format(self):
        config = LoggingConfig()
        assert config.date_format == "%Y-%m-%d %H:%M:%S"


class TestLoggingConfigCustomValues:
    def test_custom_level(self):
        config = LoggingConfig(level="DEBUG")
        assert config.level == "DEBUG"

    def test_custom_file_path(self):
        config = LoggingConfig(file_path=Path("/tmp/test.log"))
        assert config.file_path == Path("/tmp/test.log")

    def test_custom_rotate(self):
        config = LoggingConfig(rotate=True)
        assert config.rotate is True

    def test_console_disabled(self):
        config = LoggingConfig(console_enabled=False)
        assert config.console_enabled is False

    def test_color_disabled(self):
        config = LoggingConfig(color_enabled=False)
        assert config.color_enabled is False

    def test_custom_max_bytes(self):
        config = LoggingConfig(max_bytes=500_000)
        assert config.max_bytes == 500_000

    def test_custom_backup_count(self):
        config = LoggingConfig(backup_count=5)
        assert config.backup_count == 5

    def test_clear_handlers_false(self):
        config = LoggingConfig(clear_handlers=False)
        assert config.clear_handlers is False
