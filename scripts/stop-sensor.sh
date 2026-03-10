#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="$ROOT_DIR/data/state/sensor-service.pid"

if [[ ! -f "$PID_FILE" ]]; then
  echo "Sensor não está em execução."
  exit 0
fi

PID="$(cat "$PID_FILE")"
if kill -0 "$PID" >/dev/null 2>&1; then
  kill "$PID"
  echo "Sensor finalizado: $PID"
fi
rm -f "$PID_FILE"
