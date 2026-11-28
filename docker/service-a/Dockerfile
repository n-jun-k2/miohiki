FROM python:3.12-slim

ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
COPY src/service_a/pyproject.toml src/service_a/uv.lock ./service_a/
RUN uv sync --project service_a --locked --no-install-project
COPY src/common ./common
COPY src/service_a ./service_a
COPY data/HD /data/HD
COPY data/FHD /data/FHD
COPY data/QHD /data/QHD

CMD ["python", "-u", "-m", "service_a.main"]
