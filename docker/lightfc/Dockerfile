FROM pytorch/pytorch:2.7.1-cuda12.8-cudnn9-runtime

ARG LIGHTFC_COMMIT=97dc3405ec8e8c5ad3d3ad95cae7f12e4f17b5b0

RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates libgl1 libglib2.0-0 libturbojpeg \
    && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/LiYunfengLYF/LightFC.git /opt/LightFC \
    && git -C /opt/LightFC checkout --detach "${LIGHTFC_COMMIT}" \
    && sed -i 's/from torch\._six import string_classes/string_classes = (str, bytes)/' /opt/LightFC/lib/train/data/loader.py

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
COPY src/track_env/lightfc/pyproject.toml src/track_env/lightfc/uv.lock /app/track_env/lightfc/
RUN uv export --project /app/track_env/lightfc --locked --no-hashes --no-emit-project \
        --prune torch --prune torchvision -o /tmp/lightfc-requirements.txt \
    && uv pip install --python /opt/conda/bin/python --no-cache --no-build-isolation \
        --no-deps -r /tmp/lightfc-requirements.txt

WORKDIR /opt/LightFC
ENV PYTHONPATH=/opt/LightFC
RUN apt-get update && apt-get install -y --no-install-recommends unzip \
    && rm -rf /var/lib/apt/lists/*
COPY docker/lightfc/download_checkpoints.sh /tmp/download_checkpoints.sh
RUN bash /tmp/download_checkpoints.sh /opt/LightFC/checkpoints
ENV PYTHONPATH=/app:/opt/LightFC
COPY src/track_env/lightfc/sample.py /app/track_env/lightfc/sample.py
COPY src/track_env/lightfc/receiver.py /app/track_env/lightfc/receiver.py
COPY src/track_env/lightfc/model.py /app/track_env/lightfc/model.py
COPY src/track_env/lightfc/__main__.py /app/track_env/lightfc/__main__.py
COPY src/track_env/lightfc/result_publisher.py /app/track_env/lightfc/result_publisher.py
CMD ["sleep", "infinity"]
