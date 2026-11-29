FROM python:3.12-slim

ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
COPY src/io_env/pyproject.toml src/io_env/uv.lock ./io_env/
RUN uv sync --project io_env --locked --no-install-project
COPY src/io_env ./io_env
COPY pytest.ini ./pytest.ini

CMD ["python", "-u", "-m", "io_env.main"]
