#!/usr/bin/env bash
set -euo pipefail

Xvfb :0 -screen 0 1280x720x24 -listen tcp -ac &
xvfb_pid=$!
trap 'kill "$xvfb_pid" "${vnc_pid:-}" "${web_pid:-}" 2>/dev/null || true' EXIT

for ((attempt = 0; attempt < 50; attempt++)); do
    if DISPLAY=:0 xdpyinfo >/dev/null 2>&1; then
        break
    fi
    if ! kill -0 "$xvfb_pid" 2>/dev/null; then
        echo 'Xvfb failed to start' >&2
        exit 1
    fi
    sleep 0.1
done
DISPLAY=:0 xdpyinfo >/dev/null

x11vnc -display :0 -localhost -forever -shared -nopw &
vnc_pid=$!
websockify --web=/usr/share/novnc 6080 localhost:5900 &
web_pid=$!
wait -n "$xvfb_pid" "$vnc_pid" "$web_pid"
exit 1
