FROM python:3.14-slim AS builder

ENV POETRY_VIRTUALENVS_IN_PROJECT=true
WORKDIR /app
RUN pip install --no-cache-dir poetry==2.5.3
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-interaction

FROM python:3.14-slim

WORKDIR /app
RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        texlive-latex-base texlive-latex-recommended texlive-latex-extra texlive-pictures texlive-fonts-recommended \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:4f06db8de016fe5e4109d7b6d4e6078b14958aca0e8528cd1d6620e9853ddba7 \
    https://mirrors.ctan.org/install/fonts/libertine.tds.zip /tmp/libertine.zip
RUN python -m zipfile -e /tmp/libertine.zip /usr/local/share/texmf \
    && rm /tmp/libertine.zip \
    && mktexlsr \
    && updmap-sys --enable Map=libertine.map
RUN useradd --system --no-create-home api
COPY --from=builder /app/.venv .venv
COPY app app
USER api
EXPOSE 8000
CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
