import time
from datetime import datetime, timezone
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

import sensor.app.runtime as runtime_module
import sensor.app.service as sensor_service
from sensor.app.runtime import SensorRuntime


FIXTURE_PATH = Path(__file__).resolve().parents[1] / "sensor" / "fixtures" / "sample-scan.json"


def build_sensor_config(tmp_path, default_mode="live", autostart=False, interval=1):
    config_path = tmp_path / "detector.sensor.yml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "interface": "en0",
                "timeout_seconds": 1,
                "retries": 1,
                "validation_mode": "strict",
                "trusted_list_version": "2026-03-10",
                "trusted_dhcp_servers": [],
                "logging": {
                    "level": "info",
                    "format": "json",
                    "path": str(tmp_path / "sensor.log"),
                },
                "transport": {
                    "mode": "http",
                    "endpoint": "http://127.0.0.1:8000/api/v1/ingest",
                },
                "sensor": {
                    "host": "127.0.0.1",
                    "port": 8999,
                    "allow_fixture_mode": True,
                    "default_mode": default_mode,
                    "watchdog_interval_seconds": interval,
                    "watchdog_autostart": autostart,
                },
                "storage": {
                    "database_path": str(tmp_path / "detector.db"),
                    "snapshot_path": str(tmp_path / "config-snapshot.json"),
                },
            }
        ),
        encoding="utf-8",
    )
    return config_path


def fake_live_scan(_config):
    now = datetime.now(timezone.utc).isoformat()
    return {
        "sensor_id": "dhcp-sensor-host",
        "started_at": now,
        "completed_at": now,
        "status": "ok",
        "interface": "en0",
        "timeout_seconds": 1,
        "retries": 1,
        "transaction_id": "0xabc123",
        "client_mac": "02:00:00:00:00:01",
        "responses": [],
        "errors": [],
    }


def test_watchdog_start_stop_and_status(tmp_path, monkeypatch):
    config_path = build_sensor_config(tmp_path, default_mode="watchdog", interval=1)
    sensor_service.runtime.shutdown()
    monkeypatch.setattr(runtime_module, "run_live_scan", fake_live_scan)
    monkeypatch.setattr(runtime_module, "post_scan", lambda config, payload, timeout=8: {"status": "stored", "run_id": "run-1", "counts": {"suspect": 0}})
    monkeypatch.setattr(runtime_module, "flush_spool", lambda root, config: [])
    monkeypatch.setattr(sensor_service, "runtime", SensorRuntime(tmp_path, config_path, FIXTURE_PATH))

    with TestClient(sensor_service.app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["watchdog"]["running"] is False

        started = client.post("/watchdog/start")
        assert started.status_code == 200
        assert started.json()["watchdog"]["running"] is True

        time.sleep(0.1)
        status = client.get("/watchdog/status")
        assert status.status_code == 200
        assert status.json()["watchdog"]["iterations"] >= 1

        stopped = client.post("/watchdog/stop")
        assert stopped.status_code == 200
        assert stopped.json()["watchdog"]["running"] is False


def test_scan_endpoint_respects_default_watchdog_mode(tmp_path, monkeypatch):
    config_path = build_sensor_config(tmp_path, default_mode="watchdog", interval=1)
    sensor_service.runtime.shutdown()
    monkeypatch.setattr(runtime_module, "run_live_scan", fake_live_scan)
    monkeypatch.setattr(runtime_module, "post_scan", lambda config, payload, timeout=8: {"status": "stored", "run_id": "run-2", "counts": {"suspect": 0}})
    monkeypatch.setattr(runtime_module, "flush_spool", lambda root, config: [])
    monkeypatch.setattr(sensor_service, "runtime", SensorRuntime(tmp_path, config_path, FIXTURE_PATH))

    with TestClient(sensor_service.app) as client:
        response = client.post("/scan")
        assert response.status_code == 200
        assert response.json()["sensor_status"] == "watchdog_running"
        client.post("/watchdog/stop")
