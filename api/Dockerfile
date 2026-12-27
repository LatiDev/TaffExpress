FROM python:3.14-slim AS builder

ENV POETRY_VIRTUALENVS_IN_PROJECT=true
WORKDIR /app
RUN pip install --no-cache-dir poetry==2.5.3
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-interaction

FROM python:3.14-slim

WORKDIR /app
RUN useradd --system --no-create-home api
COPY --from=builder /app/.venv .venv
COPY app app
USER api
EXPOSE 8000
CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
