FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash novnc websockify x11-utils x11vnc xvfb \
    && rm -rf /var/lib/apt/lists/*

COPY docker/novnc/start.sh /usr/local/bin/start-novnc
CMD ["bash", "/usr/local/bin/start-novnc"]
