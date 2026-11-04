FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends pandoc \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONPATH=/app/backend/src

COPY pyproject.toml uv.lock* ./
RUN uv sync --group dev --no-install-project

COPY backend ./backend
RUN mkdir -p uploads

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "quilllane.web.app:app", "--reload", "--host", "0.0.0.0", "--port", "8000"]
