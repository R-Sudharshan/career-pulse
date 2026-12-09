FROM node:24-slim AS popup
WORKDIR /src
COPY extension/package*.json ./
RUN npm ci
COPY extension .
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"
COPY backend backend
COPY alembic.ini .
COPY migrations migrations
COPY --from=popup /src/.output/chrome-mv3 /app/popup
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn backend.main:app --host 0.0.0.0 --port 8000"]
