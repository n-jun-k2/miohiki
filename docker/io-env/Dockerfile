FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libxkbcommon-x11-0 \
    libxcb-xinerama0 \
    libxcb-cursor0 \
    && rm -rf /var/lib/apt/lists/*

ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
COPY src/io_env/pyproject.toml src/io_env/uv.lock ./io_env/
RUN uv sync --project io_env --locked --no-install-project
COPY src/io_env ./io_env
COPY src/common ./common
COPY pytest.ini ./pytest.ini

CMD ["python", "-u", "-m", "io_env.main"]
