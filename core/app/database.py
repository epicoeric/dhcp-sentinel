from __future__ import annotations

import sqlite3
from pathlib import Path


def connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            completed_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            interface_name TEXT NOT NULL,
            transaction_id TEXT NOT NULL,
            client_mac TEXT NOT NULL,
            timeout_seconds INTEGER NOT NULL,
            retries INTEGER NOT NULL,
            total_responses INTEGER NOT NULL,
            trusted_count INTEGER NOT NULL,
            suspect_count INTEGER NOT NULL,
            anomaly_count INTEGER NOT NULL,
            duration_ms INTEGER NOT NULL,
            errors_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS responses (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
            timestamp TEXT NOT NULL,
            interface_name TEXT NOT NULL,
            source_ip TEXT,
            source_mac TEXT,
            server_identifier TEXT,
            message_type TEXT NOT NULL,
            transaction_id TEXT NOT NULL,
            offered_ip TEXT,
            options_json TEXT NOT NULL,
            classification TEXT NOT NULL,
            reason TEXT NOT NULL,
            matched_trusted_server TEXT
        );

        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
            response_id TEXT NOT NULL REFERENCES responses(id) ON DELETE CASCADE,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            interface_name TEXT NOT NULL,
            payload_json TEXT NOT NULL
        );
        """
    )
    connection.commit()
