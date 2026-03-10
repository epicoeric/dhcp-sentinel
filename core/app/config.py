from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field, field_validator


class TrustedServer(BaseModel):
    name: str
    ip: Optional[str] = None
    mac: Optional[str] = None
    server_identifier: Optional[str] = None


class LoggingConfig(BaseModel):
    level: Literal["debug", "info", "warning", "error"] = "info"
    format: Literal["json"] = "json"
    path: str = "./data/logs/dhcp-detector.log"


class TransportConfig(BaseModel):
    mode: Literal["http"] = "http"
    endpoint: str = "http://127.0.0.1:8000/api/v1/ingest"


class SensorConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8999
    allow_fixture_mode: bool = True
    default_mode: Literal["live", "fixture", "watchdog"] = "live"
    watchdog_interval_seconds: int = Field(default=60, ge=1)
    watchdog_autostart: bool = False


class StorageConfig(BaseModel):
    database_path: str = "./data/state/detector.db"
    snapshot_path: str = "./data/state/config-snapshot.json"


class DetectorConfig(BaseModel):
    interface: str = "en0"
    timeout_seconds: int = 5
    retries: int = 1
    validation_mode: Literal["strict", "lenient"] = "strict"
    trusted_list_version: str = "2026-03-10"
    trusted_dhcp_servers: list[TrustedServer] = Field(default_factory=list)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    transport: TransportConfig = Field(default_factory=TransportConfig)
    sensor: SensorConfig = Field(default_factory=SensorConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)

    @field_validator("trusted_list_version", mode="before")
    @classmethod
    def normalize_version(cls, value: object) -> str:
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        return str(value)

    def ensure_paths(self, root: Path) -> None:
        for raw_path in (
            self.logging.path,
            self.storage.database_path,
            self.storage.snapshot_path,
        ):
            resolved = (root / raw_path).resolve() if raw_path.startswith("./") else Path(raw_path)
            resolved.parent.mkdir(parents=True, exist_ok=True)

    def write_snapshot(self, root: Path) -> None:
        snapshot_path = resolve_path(root, self.storage.snapshot_path)
        snapshot_path.write_text(json.dumps(self.model_dump(), indent=2), encoding="utf-8")


def resolve_path(root: Path, raw_path: str) -> Path:
    return (root / raw_path).resolve() if raw_path.startswith("./") else Path(raw_path)


def load_config(config_path: Path) -> DetectorConfig:
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    config = DetectorConfig.model_validate(raw)
    root = config_path.parent.parent.parent if config_path.parts[-3:] == ("data", "config", config_path.name) else config_path.parent
    config.ensure_paths(root)
    config.write_snapshot(root)
    return config
