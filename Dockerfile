FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH" \
    DATABASE_PATH="/tmp/conference_booking.db"

EXPOSE 8080
CMD ["sh", "-c", "adk api_server src --host 0.0.0.0 --port ${PORT:-8080}"]
