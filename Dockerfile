FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.12 python3.12-venv python3-pip \
    ca-certificates curl \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY nbki_uploader /app/nbki_uploader
COPY alembic /app/alembic
COPY alembic.ini /app/alembic.ini

RUN python3.12 -m venv /opt/venv \
  && /opt/venv/bin/pip install -U pip \
  && /opt/venv/bin/pip install -e .

ENV PATH="/opt/venv/bin:${PATH}"
ENV PYTHONUNBUFFERED=1

# В контейнере CryptoPro обычно монтируется volume'ом в /opt/cprocsp
# (или ставится в образ отдельно, если у вас есть репозиторий/дистрибутив).

EXPOSE 8000

CMD ["uvicorn", "nbki_uploader.app:app", "--host", "0.0.0.0", "--port", "8000"]

