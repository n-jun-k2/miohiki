FROM python:3.9-slim

ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local

RUN apt-get update && apt-get install -y --no-install-recommends \
    libibverbs1 ibverbs-providers librdmacm1 libibverbs-dev librdmacm-dev ibverbs-utils rdmacm-utils \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
COPY service_b/pyproject.toml service_b/uv.lock ./service_b/
RUN uv export --project service_b --locked --no-emit-project --no-dev -o /tmp/requirements.txt \
    && uv pip install --system -r /tmp/requirements.txt
COPY common ./common
COPY service_b ./service_b

CMD ["python", "-u", "-m", "service_b.main"]
