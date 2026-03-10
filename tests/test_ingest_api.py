import yaml
from pathlib import Path

from fastapi.testclient import TestClient

import core.app.main as main_module


FIXTURE_PATH = Path(__file__).resolve().parents[1] / "sensor" / "fixtures" / "sample-scan.json"


def test_ingest_fixture_scan(tmp_path, monkeypatch) -> None:
    config_path = tmp_path / "detector.test.yml"
    db_path = tmp_path / "detector.test.db"
    log_path = tmp_path / "detector.test.log"
    snapshot_path = tmp_path / "config-snapshot.json"

    config_path.write_text(
        yaml.safe_dump(
            {
                "interface": "en0",
                "timeout_seconds": 5,
                "retries": 1,
                "validation_mode": "strict",
                "trusted_list_version": "2026-03-10",
                "trusted_dhcp_servers": [
                    {
                        "name": "dhcp-core-01",
                        "ip": "192.168.1.10",
                        "mac": "00:11:22:33:44:55",
                        "server_identifier": "192.168.1.10",
                    }
                ],
                "logging": {
                    "level": "info",
                    "format": "json",
                    "path": str(log_path),
                },
                "transport": {
                    "mode": "http",
                    "endpoint": "http://127.0.0.1:8000/api/v1/ingest",
                },
                "sensor": {
                    "host": "127.0.0.1",
                    "port": 8999,
                    "allow_fixture_mode": True,
                    "default_mode": "fixture",
                },
                "storage": {
                    "database_path": str(db_path),
                    "snapshot_path": str(snapshot_path),
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(main_module, "CONFIG_PATH", config_path)
    main_module.initialize_state()
    client = TestClient(main_module.app)
    payload = FIXTURE_PATH.read_text(encoding="utf-8")

    ingest = client.post("/api/v1/ingest", content=payload, headers={"Content-Type": "application/json"})
    assert ingest.status_code == 200
    body = ingest.json()
    assert body["counts"]["suspect"] == 1

    dashboard = client.get("/api/v1/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["metrics"]["total_runs"] >= 1
    assert main_module.state.repository is not None
