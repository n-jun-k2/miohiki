FROM pytorch/pytorch:2.7.1-cuda12.8-cudnn9-runtime

WORKDIR /app
COPY src/vlm_env/requirements.txt ./vlm_env/requirements.txt
RUN python -m pip install --no-cache-dir -r vlm_env/requirements.txt
COPY src/vlm_env/infer_image.py ./vlm_env/infer_image.py

ENTRYPOINT ["python", "-m", "vlm_env.infer_image"]
