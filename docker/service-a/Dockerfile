FROM python:3.12-slim

ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local

RUN apt-get update && apt-get install -y --no-install-recommends \
    libibverbs1 ibverbs-providers librdmacm1 libibverbs-dev librdmacm-dev ibverbs-utils rdmacm-utils \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
COPY service_a/pyproject.toml service_a/uv.lock ./service_a/
RUN uv export --project service_a --locked --no-emit-project --no-dev -o /tmp/requirements.txt \
    && uv pip install --system -r /tmp/requirements.txt
COPY common ./common
COPY service_a ./service_a

CMD ["python", "-u", "-m", "service_a.main"]
