FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project \
    && rm -rf /root/.cache/uv

ENV PATH="/app/.venv/bin:$PATH"

RUN groupadd --system appuser \
    && useradd --system --gid appuser --create-home appuser \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser *.py ./
COPY --chown=appuser:appuser auth/ ./auth/
COPY --chown=appuser:appuser models/ ./models/
COPY --chown=appuser:appuser routers/ ./routers/
COPY --chown=appuser:appuser schemas/ ./schemas/
COPY --chown=appuser:appuser services/ ./services/

USER appuser

EXPOSE 8080

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
