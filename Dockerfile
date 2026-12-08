# Multi-stage non-root production container for Bazaar Radar
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY locales ./locales

RUN uv sync --no-dev --frozen || uv sync --no-dev

FROM python:3.12-slim AS runtime

RUN useradd --create-home --shell /usr/sbin/nologin appuser
WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
COPY --from=builder /app/locales /app/locales

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BAZAAR_RADAR_MCP_HOST=0.0.0.0 \
    BAZAAR_RADAR_MCP_PORT=8088

USER appuser
EXPOSE 8088

CMD ["bazaar-radar", "serve", "--host", "0.0.0.0", "--port", "8088"]
