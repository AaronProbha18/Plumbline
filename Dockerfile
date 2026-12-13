# One image: built UI + API on port 8000 (design D10).

FROM --platform=$BUILDPLATFORM node:24-slim AS ui
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.26 /uv /bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ ./
RUN uv sync --frozen --no-dev
COPY --from=ui /frontend/dist /app/static
COPY evals/connectors/pdf/corpus/*.pdf /app/samples/

RUN useradd --create-home app
USER app
# LiteLLM uses its bundled price map, never fetches one.
ENV LITELLM_LOCAL_MODEL_COST_MAP=True
ENV PATH="/app/backend/.venv/bin:$PATH" PLUMBLINE_UI_DIR=/app/static PLUMBLINE_SAMPLES_DIR=/app/samples
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && fastapi run src/plumbline/api/app.py --host 0.0.0.0 --port 8000"]
