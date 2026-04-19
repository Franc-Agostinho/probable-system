# 📖 Overview

**probable-system** is a personal Python utilities package focused on logging. It provides a lightweight, configurable logging library with optional colored console output and rotating file support. Built for reuse across projects, it exposes a clean public API installable via `uv`.

---

## ✨ Features

- Single `setup_logger()` call to configure a fully-featured logger
- Dataclass-based configuration (`LoggingConfig`) with sensible defaults
- Colored console output using ANSI escape codes — zero extra dependencies
- Plain file logging or rotating file logging via `RotatingFileHandler`
- Installable as a package — import from anywhere in your project
- 100% test coverage with `pytest` and `pytest-cov`
- Type-checked with `mypy`, linted with `ruff`

---

## ✅ Requirements

- Python 3.14+
- [uv](https://github.com/astral-sh/uv) package manager

---

## 🚀 Installation

Clone the repository and sync dependencies:

```bash
git clone https://github.com/Franc-Agostinho/probable-system.git
cd probable-system
uv sync
```

---

## 🛠️ Usage

### Console logging with colors

```python
from logger import LoggingConfig, setup_logger

config = LoggingConfig(
    level="DEBUG",
    console_enabled=True,
    color_enabled=True,
)

logger = setup_logger(config, name="my_app")

logger.debug("Debug message")
logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message")
logger.critical("Critical message")
```

### File logging with rotation

```python
from pathlib import Path
from logger import LoggingConfig, setup_logger

config = LoggingConfig(
    level="INFO",
    console_enabled=True,
    color_enabled=False,
    file_path=Path("logs/app.log"),
    rotate=True,
    max_bytes=1_000_000,
    backup_count=3,
)

logger = setup_logger(config, name="my_app")
```

### Smoke test

```bash
uv run -m src.logger
```

---

## 📦 Technologies

- **Python 3.14** — core language
- **uv** — package and environment management
- **hatchling** — build backend
- **pytest / pytest-cov** — testing and coverage
- **mypy** — static type checking
- **ruff** — linting and formatting

---

## 🔧 Configuration

All configuration is handled through the `LoggingConfig` dataclass:

| Field | Type | Default | Description |
|---|---|---|---|
| `level` | `str` | `"INFO"` | Minimum log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) |
| `console_enabled` | `bool` | `True` | Write log output to the console |
| `color_enabled` | `bool` | `True` | Colorize console output using ANSI codes |
| `file_path` | `Path \| None` | `None` | Path to log file; `None` disables file logging |
| `rotate` | `bool` | `False` | Use `RotatingFileHandler` instead of plain `FileHandler` |
| `max_bytes` | `int` | `1_000_000` | Max file size before rotation (bytes) |
| `backup_count` | `int` | `3` | Number of rotated backup files to keep |
| `format` | `str` | see below | Log line format string |
| `date_format` | `str` | `"%Y-%m-%d %H:%M:%S"` | Timestamp format |
| `clear_handlers` | `bool` | `True` | Clear existing handlers before setup (avoids duplicate output) |

Default format: `%(asctime)s | %(name)-s | %(levelname)-8s | %(message)s`

---

## 🗂️ Repository Structure

```
probable-system/
├── src/
│   └── logger/                  # Core logging package
│       ├── __init__.py          # Public API — exports LoggingConfig and setup_logger
│       ├── config_class.py      # LoggingConfig dataclass — all configuration fields
│       ├── logging_setup.py     # setup_logger() function and ColoredFormatter class
│       └── __main__.py          # Smoke test entry point (uv run -m src.logger)
├── unit_tests/
│   └── logger/                  # Pytest test suite for the logger package
│       ├── test_config_class.py # Tests for LoggingConfig defaults and custom values
│       └── test_logging_setup.py# Tests for ColoredFormatter and setup_logger branches
├── .github/
│   └── agents/
│       └── readme-writer.agent.md  # Copilot agent for generating README files
├── pyproject.toml               # Project metadata, dependencies, and tooling config
├── uv.lock                      # Locked dependency versions for reproducible installs
└── README.md                    # This file
```

---

## 🔗 Flow Chart

```mermaid
flowchart TD
    A[Caller] -->|creates| B[LoggingConfig]
    B -->|passed to| C[setup_logger]
    C -->|console_enabled| D[StreamHandler]
    C -->|file_path set| E[FileHandler / RotatingFileHandler]
    D -->|color_enabled| F[ColoredFormatter]
    D -->|color disabled| G[logging.Formatter]
    E --> G
    F --> H[logging.Logger]
    G --> H
```

---

## 🤝 Contributing

1. Fork the repository and create a branch from `main`
2. Make your changes and add tests
3. Ensure all checks pass:
   ```bash
   uv run pytest --cov
   uv run mypy src
   uv run ruff check src
   ```
4. Open a pull request against `main`

---

## ❤️ Acknowledgements

- Python's built-in [`logging`](https://docs.python.org/3/library/logging.html) module
- [uv](https://github.com/astral-sh/uv) by Astral for fast, reliable Python packaging
