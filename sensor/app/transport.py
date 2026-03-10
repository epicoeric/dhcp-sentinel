from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from core.app.config import DetectorConfig, resolve_path


def _spool_dir(root: Path) -> Path:
    path = root / "data" / "state" / "spool"
    path.mkdir(parents=True, exist_ok=True)
    return path


def post_scan(config: DetectorConfig, payload: dict[str, Any], timeout: int = 8) -> dict[str, Any]:
    response = requests.post(config.transport.endpoint, json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def spool_scan(root: Path, payload: dict[str, Any]) -> Path:
    file_name = f"scan-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}.json"
    target = _spool_dir(root) / file_name
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def flush_spool(root: Path, config: DetectorConfig) -> list[str]:
    flushed = []
    for file_path in sorted(_spool_dir(root).glob("scan-*.json")):
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        post_scan(config, payload)
        flushed.append(file_path.name)
        file_path.unlink()
    return flushed
