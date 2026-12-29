FROM pytorch/pytorch:2.7.1-cuda12.8-cudnn9-runtime

# bitsandbytes が使う Triton は初回に CUDA ドライバー連携用コードをコンパイルする。
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY src/vlm_env/requirements.txt ./vlm_env/requirements.txt
RUN python -m pip install --no-cache-dir -r vlm_env/requirements.txt
COPY src/vlm_env/infer_image.py ./vlm_env/infer_image.py
COPY src/vlm_env/benchmark_florence.py ./vlm_env/benchmark_florence.py
COPY src/vlm_env/benchmark_florence_gmot.py ./vlm_env/benchmark_florence_gmot.py
COPY src/vlm_env/benchmark_moondream_gmot.py ./vlm_env/benchmark_moondream_gmot.py
COPY docker/vlm-env/entrypoint.sh /app/entrypoint.sh

ENTRYPOINT ["sh", "/app/entrypoint.sh"]
