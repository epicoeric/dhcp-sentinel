#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-fixture}"
curl -fsS -X POST "http://127.0.0.1:8999/scan" \
  -H 'Content-Type: application/json' \
  -d "{\"mode\": \"$MODE\"}"
echo
