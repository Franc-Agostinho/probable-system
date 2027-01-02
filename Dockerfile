# Global ARG: feeds both FROM instructions.
# Overridden at build time via --build-arg PYTHON_VERSION=x.y (the Makefile and
# CI read it from .python-version).
ARG PYTHON_VERSION=3.14

# ── Stage 1: build ──────────────────────────────────────────────────────────
FROM ghcr.io/astral-sh/uv:python${PYTHON_VERSION}-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Dependencies first, so this layer is cached until pyproject.toml/uv.lock change
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# Then the package itself (README.md is referenced by pyproject's `readme`)
COPY README.md ./
COPY src ./src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable


# ── Stage 2: runtime ────────────────────────────────────────────────────────
FROM python:${PYTHON_VERSION}-slim-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# Copy only the virtualenv (the package is installed into it, non-editable)
COPY --from=builder /app/.venv /app/.venv

RUN useradd --create-home --uid 1000 app
USER app

# Default: smoke test — emit one message per level through the installed package
CMD ["python", "-c", "from logger import LoggingConfig, setup_logger; log = setup_logger(config=LoggingConfig(level='DEBUG', console_enabled=True, color_enabled=True), name='app'); [getattr(log, lvl)(f'{lvl} message') for lvl in ('debug', 'info', 'warning', 'error', 'critical')]"]
