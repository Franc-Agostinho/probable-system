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
- Type-checked with `ty`, linted with `ruff`

---

## ✅ Requirements

- Python 3.12+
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

Run the script directly after installing the package:

```python
from logger import LoggingConfig, setup_logger

config = LoggingConfig(level="DEBUG", console_enabled=True, color_enabled=True)
logger = setup_logger(config, name="app")
logger.debug("Hello, logger!")
```

---

## 📦 Technologies

- **Python 3.12** — core language
- **uv** — package and environment management
- **hatchling** — build backend
- **pytest / pytest-cov** — testing and coverage
- **ty** — static type checking (Astral)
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
│   ├── __init__.py
│   └── logger/                   # Core logging package
│       ├── __init__.py           # Public API — exports LoggingConfig and setup_logger
│       ├── config_class.py       # LoggingConfig dataclass — all configuration fields
│       └── logging_setup.py      # setup_logger() function and ColoredFormatter class
├── unit_tests/
│   ├── __init__.py
│   └── logger/                   # Pytest test suite for the logger package
│       ├── __init__.py
│       ├── test_config_class.py  # Tests for LoggingConfig defaults and custom values
│       └── test_logging_setup.py # Tests for ColoredFormatter and setup_logger branches
├── .github/
│   ├── rulesets/                 # Branch rulesets as code (applied by scripts/repo_setup.py)
│   │   ├── merge-to-dev.json     # dev: PR + "ci / code-quality" required
│   │   └── merge-to-main.json    # main: PR from dev only + CI required, merge commits only
│   └── workflows/
│       ├── pipeline-dev.yaml     # PRs into dev: CI → (merged) version bump + label
│       ├── pipeline-main.yaml    # PRs into main: branch enforcement + CI → (merged) label
│       ├── ci.yaml               # Reusable: black, ruff, ty, pytest (95% gate), docker build
│       ├── branch-enforcement.yaml # Reusable: only dev may merge into main
│       └── version-bump.yaml     # Reusable: bumps pyproject version + uv.lock on dev
├── scripts/
│   └── repo_setup.py             # One-off/re-runnable GitHub repo setup (gh CLI)
├── .dockerignore
├── .gitignore
├── .python-version
├── Dockerfile                    # Multi-stage uv build; default CMD is a logger smoke test
├── Makefile                      # make check / build-test-locally / run-docker-locally
├── pyproject.toml                # Project metadata, dependencies, and tooling config
├── uv.lock                       # Locked dependency versions for reproducible installs
└── README.md                     # This file
```

---

## 🔁 CI/CD & Branch Workflow

```
feature/* ──PR──▶ dev ──PR──▶ main
             │            │
             │            └─ branch-enforcement (source must be dev) + CI
             └─ CI: black · ruff · ty · pytest (≥95% coverage) · docker build
                (merged) → version bump on dev + "vX.Y.Z" label
```

- The **version is only bumped on `dev`** (after a PR is merged); `main` promotes the same commit, so the branches never diverge.
- Bump level: label the PR `bump:major` / `bump:minor` / `bump:patch` to choose it explicitly. Otherwise it's `major` if the PR body contains `BREAKING CHANGE`, `minor` if files were added/removed under `src/`, else `patch`.
- The bump commit is pushed to `dev` with a **deploy key** (`DEPLOY_KEY` secret), which is a bypass actor on the `merge to dev` ruleset.

### Repository setup (one time, re-runnable)

Requires the [GitHub CLI](https://cli.github.com/) authenticated as a repo admin:

```bash
uv run --no-sync scripts/repo_setup.py --dry-run   # preview
uv run --no-sync scripts/repo_setup.py             # apply
```

It creates `dev` if missing, adds the deploy key + `DEPLOY_KEY` secret, syncs labels, applies `.github/rulesets/*.json` and enables merge/squash merges and auto-delete of merged branches. Edit the JSON files and re-run to change the rulesets.

### Docker

```bash
make build-test-locally    # build python-logger:local
make run-docker-locally    # run the smoke test inside the image
make check                 # run the CI checks locally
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

1. Fork the repository and create a branch from `dev`
2. Make your changes and add tests
3. Ensure all checks pass (`make check`, or):
   ```bash
   uv run black --check src unit_tests
   uv run ruff check src unit_tests
   uv run ty check
   uv run pytest --cov=src
   ```
4. Open a pull request against `dev` (`main` only accepts PRs from `dev`)

---

## ❤️ Acknowledgements

- Python's built-in [`logging`](https://docs.python.org/3/library/logging.html) module
- [uv](https://github.com/astral-sh/uv) by Astral for fast, reliable Python packaging

---

## 🗒️ TODO

Open issues flagged by Copilot code review on `src/logger/logging_setup.py`:

- **`ColoredFormatter` mutates `LogRecord` in-place** — `levelname` and `msg` are modified directly on the shared record. When a logger has both a console handler and a file handler, the file handler will receive the already-colorized values, leaking ANSI codes into log files and risking double-wrapping on repeated formatting. Fix: copy the record before mutating (e.g. `import copy; record = copy.copy(record)`) or save/restore the original fields, and only append `RESET` when a color code is actually applied.

- **`clear_handlers` closes no file descriptors** — when `clear_handlers=True`, existing handlers are removed via `logger.handlers.clear()` without calling `handler.close()` first. Repeatedly calling `setup_logger` on the same logger name will leak file descriptors for any `FileHandler` or `RotatingFileHandler` that was attached. Fix: iterate over `logger.handlers` and call `h.close()` on each before clearing the list.

