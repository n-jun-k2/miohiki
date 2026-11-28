FROM python:3.9-slim

ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
COPY src/service_b/pyproject.toml src/service_b/uv.lock ./service_b/
RUN uv sync --project service_b --locked --no-install-project
COPY src/common ./common
COPY src/service_b ./service_b
COPY data/HD /data/HD
COPY data/FHD /data/FHD
COPY data/QHD /data/QHD

CMD ["python", "-u", "-m", "service_b.main"]
