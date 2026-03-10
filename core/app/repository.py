from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from sqlite3 import Connection

from core.app.config import DetectorConfig
from core.app.models import ClassificationResult, ScanIngestPayload


class Repository:
    def __init__(self, connection: Connection):
        self.connection = connection

    def store_run(
        self,
        payload: ScanIngestPayload,
        results: list[tuple[dict, ClassificationResult]],
        config: DetectorConfig,
    ) -> dict:
        run_id = str(uuid.uuid4())
        duration_ms = int((payload.completed_at - payload.started_at).total_seconds() * 1000)
        counts = {
            "trusted": sum(1 for _, result in results if result.classification == "trusted"),
            "suspect": sum(1 for _, result in results if result.classification == "suspect"),
            "anomaly": sum(1 for _, result in results if result.classification == "anomaly"),
        }
        now = datetime.now(timezone.utc).isoformat()
        self.connection.execute(
            """
            INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                payload.started_at.isoformat(),
                payload.completed_at.isoformat(),
                now,
                payload.status,
                payload.interface,
                payload.transaction_id,
                payload.client_mac,
                payload.timeout_seconds,
                payload.retries,
                len(results),
                counts["trusted"],
                counts["suspect"],
                counts["anomaly"],
                duration_ms,
                json.dumps(payload.errors),
            ),
        )

        stored_responses = []
        for raw_response, result in results:
            response_id = str(uuid.uuid4())
            self.connection.execute(
                """
                INSERT INTO responses VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    response_id,
                    run_id,
                    raw_response["timestamp"],
                    raw_response["interface"],
                    raw_response.get("source_ip"),
                    raw_response.get("source_mac"),
                    raw_response.get("server_identifier"),
                    raw_response["message_type"],
                    raw_response["transaction_id"],
                    raw_response.get("offered_ip"),
                    json.dumps(raw_response.get("options", {})),
                    result.classification,
                    result.reason,
                    result.matched_trusted_server,
                ),
            )
            stored_responses.append((response_id, raw_response, result))

        events = []
        for response_id, raw_response, result in stored_responses:
            if result.classification != "suspect":
                continue
            event_id = str(uuid.uuid4())
            payload_json = {
                "event_type": "rogue_dhcp_detected",
                "severity": result.severity,
                "timestamp": raw_response["timestamp"],
                "interface": raw_response["interface"],
                "detected_server": {
                    "ip": raw_response.get("source_ip"),
                    "mac": raw_response.get("source_mac"),
                    "server_identifier": raw_response.get("server_identifier"),
                },
                "dhcp_message_type": raw_response["message_type"],
                "transaction_id": raw_response["transaction_id"],
                "reason": result.reason,
                "trusted_list_version": config.trusted_list_version,
                "raw_options_present": bool(raw_response.get("options")),
            }
            self.connection.execute(
                """
                INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    run_id,
                    response_id,
                    raw_response["timestamp"],
                    "rogue_dhcp_detected",
                    result.severity,
                    raw_response["interface"],
                    json.dumps(payload_json),
                ),
            )
            events.append(payload_json)

        self.connection.commit()
        return {"run_id": run_id, "counts": counts, "events": events}

    def fetch_runs(self, limit: int = 12) -> list[dict]:
        rows = self.connection.execute(
            "SELECT * FROM runs ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                key: value
                for key, value in dict(row).items()
                if key != "errors_json"
            }
            | {"errors": json.loads(row["errors_json"])}
            for row in rows
        ]

    def fetch_events(self, limit: int = 12) -> list[dict]:
        rows = self.connection.execute(
            "SELECT * FROM events ORDER BY rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                key: value
                for key, value in dict(row).items()
                if key != "payload_json"
            }
            | {"payload": json.loads(row["payload_json"])}
            for row in rows
        ]

    def fetch_metrics(self) -> dict:
        row = self.connection.execute(
            """
            SELECT
                COUNT(*) AS total_runs,
                COALESCE(SUM(suspect_count), 0) AS total_suspects,
                COALESCE(SUM(trusted_count), 0) AS total_trusted,
                COALESCE(SUM(anomaly_count), 0) AS total_anomalies,
                COALESCE(AVG(duration_ms), 0) AS avg_duration_ms
            FROM runs
            """
        ).fetchone()
        return dict(row)
