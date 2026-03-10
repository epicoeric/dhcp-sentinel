#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$ROOT_DIR/.venv-sensor"
PID_FILE="$ROOT_DIR/data/state/sensor-service.pid"
SENSOR_LOG="$ROOT_DIR/data/logs/sensor-service.log"
CONFIG_FILE="$ROOT_DIR/data/config/detector.yml"
EXAMPLE_CONFIG="$ROOT_DIR/config/detector.example.yml"

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Prerequisito ausente: $1" >&2
    exit 1
  }
}

healthcheck() {
  local url="$1"
  for _ in {1..20}; do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Healthcheck falhou para $url" >&2
  exit 1
}

require_cmd docker
require_cmd python3
require_cmd curl

mkdir -p "$ROOT_DIR/data/config" "$ROOT_DIR/data/logs" "$ROOT_DIR/data/state"
[[ -f "$CONFIG_FILE" ]] || cp "$EXAMPLE_CONFIG" "$CONFIG_FILE"

if [[ ! -d "$VENV_DIR" ]]; then
  python3 -m venv "$VENV_DIR"
fi
"$VENV_DIR/bin/pip" install --quiet -r "$ROOT_DIR/sensor/requirements.txt"

docker compose -f "$ROOT_DIR/docker-compose.yml" up -d --build core

if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" >/dev/null 2>&1; then
  kill "$(cat "$PID_FILE")"
  rm -f "$PID_FILE"
fi

nohup "$VENV_DIR/bin/python" -m uvicorn sensor.app.service:app --host 127.0.0.1 --port 8999 >"$SENSOR_LOG" 2>&1 &
echo $! >"$PID_FILE"

healthcheck "http://127.0.0.1:8000/api/v1/health"
healthcheck "http://127.0.0.1:8999/health"

echo "Core:   http://127.0.0.1:8000"
echo "Sensor: http://127.0.0.1:8999"
echo "PID:    $(cat "$PID_FILE")"
echo "Use scripts/run-scan.sh live|watchdog para acionar o sensor."
