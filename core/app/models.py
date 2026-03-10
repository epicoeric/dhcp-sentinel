from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ObservedDhcpResponse(BaseModel):
    timestamp: datetime
    interface: str
    source_ip: Optional[str] = None
    source_mac: Optional[str] = None
    server_identifier: Optional[str] = None
    message_type: str = "offer"
    transaction_id: str
    offered_ip: Optional[str] = None
    options: dict[str, Any] = Field(default_factory=dict)

    @field_validator("source_mac")
    @classmethod
    def normalize_mac(cls, value: Optional[str]) -> Optional[str]:
        return value.lower() if value else value


class ScanIngestPayload(BaseModel):
    sensor_id: str = "dhcp-sensor-host"
    started_at: datetime
    completed_at: datetime
    status: Literal["ok", "no_response", "error"]
    interface: str
    timeout_seconds: int
    retries: int
    transaction_id: str
    client_mac: str
    responses: list[ObservedDhcpResponse] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class TriggerScanPayload(BaseModel):
    mode: Optional[Literal["live", "fixture"]] = None


class ClassificationResult(BaseModel):
    classification: Literal["trusted", "suspect", "anomaly"]
    reason: str
    matched_trusted_server: Optional[str] = None
    severity: Literal["low", "medium", "high"]


class DashboardEnvelope(BaseModel):
    generated_at: datetime
    metrics: dict[str, Any]
    latest_run: Optional[dict[str, Any]]
    recent_runs: list[dict[str, Any]]
    recent_events: list[dict[str, Any]]
    trusted_servers: list[dict[str, Any]]
    config_summary: dict[str, Any]
