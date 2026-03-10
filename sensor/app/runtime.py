from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event, Lock, Thread, current_thread
from typing import Optional

from core.app.config import DetectorConfig, load_config
from sensor.app.scanner import run_fixture_scan, run_live_scan
from sensor.app.transport import flush_spool, post_scan, spool_scan
class SensorBusyError(RuntimeError):
    pass
class SensorRuntime:
    def __init__(self, root: Path, config_path: Path, fixture_path: Path):
        self.root = root
        self.config_path = config_path
        self.fixture_path = fixture_path
        self.config: Optional[DetectorConfig] = None
        self.scan_lock = Lock()
        self.watchdog_lock = Lock()
        self.watchdog_stop_event = Event()
        self.watchdog_thread: Optional[Thread] = None
        self.watchdog_started_at: Optional[str] = None
        self.watchdog_last_run_started_at: Optional[str] = None
        self.watchdog_last_run_completed_at: Optional[str] = None
        self.watchdog_next_run_at: Optional[str] = None
        self.watchdog_last_error: Optional[str] = None
        self.watchdog_last_result: Optional[dict] = None
        self.watchdog_iterations = 0

    def initialize(self) -> None:
        self.shutdown()
        self._reset_watchdog_state()
        self.config = load_config(self.config_path)
        try:
            flush_spool(self.root, self.config)
        except Exception:
            pass
        if self.config.sensor.watchdog_autostart:
            self.start_watchdog()
    def shutdown(self) -> None:
        self.stop_watchdog(join_timeout=2)
    def health(self) -> dict:
        if not self.config:
            raise RuntimeError("sensor_not_ready")
        return {
            "status": "ok",
            "interface": self.config.interface,
            "default_mode": self.config.sensor.default_mode,
            "fixture_allowed": self.config.sensor.allow_fixture_mode,
            "watchdog": self.watchdog_status(),
        }

    def perform_scan(self, mode: str, trigger: str = "manual") -> dict:
        if not self.config:
            raise RuntimeError("sensor_not_ready")
        if mode == "watchdog":
            status = self.start_watchdog()
            return {
                "sensor_status": "watchdog_running",
                "mode": mode,
                "trigger": trigger,
                "watchdog": status,
            }
        if mode not in {"live", "fixture"}:
            raise RuntimeError("unsupported_scan_mode")
        if not self.scan_lock.acquire(blocking=False):
            raise SensorBusyError("scan_in_progress")
        try:
            if mode == "fixture":
                if not self.config.sensor.allow_fixture_mode:
                    raise RuntimeError("fixture_mode_disabled")
                scan_payload = run_fixture_scan(self.config, self.fixture_path)
            else:
                scan_payload = run_live_scan(self.config)
            return self._deliver_scan(mode, trigger, scan_payload)
        finally:
            self.scan_lock.release()

    def watchdog_status(self) -> dict:
        interval = self.config.sensor.watchdog_interval_seconds if self.config else None
        autostart = self.config.sensor.watchdog_autostart if self.config else None
        return {
            "running": self.watchdog_running(),
            "stop_requested": self.watchdog_stop_event.is_set(),
            "interval_seconds": interval,
            "autostart": autostart,
            "started_at": self.watchdog_started_at,
            "last_run_started_at": self.watchdog_last_run_started_at,
            "last_run_completed_at": self.watchdog_last_run_completed_at,
            "next_run_at": self.watchdog_next_run_at,
            "last_error": self.watchdog_last_error,
            "last_result": self.watchdog_last_result,
            "iterations": self.watchdog_iterations,
        }

    def start_watchdog(self) -> dict:
        if not self.config:
            raise RuntimeError("sensor_not_ready")
        with self.watchdog_lock:
            if self.watchdog_running():
                return self.watchdog_status()
            self.watchdog_stop_event.clear()
            self.watchdog_started_at = datetime.now(timezone.utc).isoformat()
            self.watchdog_last_run_started_at = self.watchdog_last_run_completed_at = None
            self.watchdog_next_run_at = datetime.now(timezone.utc).isoformat()
            self.watchdog_last_error = self.watchdog_last_result = None
            self.watchdog_iterations = 0
            self.watchdog_thread = Thread(target=self._watchdog_loop, name="dhcp-watchdog", daemon=True)
            self.watchdog_thread.start()
        return self.watchdog_status()

    def stop_watchdog(self, join_timeout: int = 8) -> dict:
        with self.watchdog_lock:
            thread = self.watchdog_thread
            if thread is None:
                self.watchdog_stop_event.clear()
                self.watchdog_next_run_at = None
                return self.watchdog_status()
            self.watchdog_stop_event.set()
        if thread.is_alive():
            thread.join(join_timeout)
        with self.watchdog_lock:
            if self.watchdog_thread and not self.watchdog_thread.is_alive():
                self.watchdog_thread = None
            if not self.watchdog_running():
                self.watchdog_next_run_at = None
                self.watchdog_stop_event.clear()
        return self.watchdog_status()

    def watchdog_running(self) -> bool:
        return self.watchdog_thread is not None and self.watchdog_thread.is_alive()

    def _deliver_scan(self, mode: str, trigger: str, scan_payload: dict) -> dict:
        result = {
            "mode": mode,
            "trigger": trigger,
            "scan_status": scan_payload.get("status"),
            "response_count": len(scan_payload.get("responses", [])),
            "transaction_id": scan_payload.get("transaction_id"),
        }
        try:
            core_response = post_scan(self.config, scan_payload)
            flushed = flush_spool(self.root, self.config)
            return result | {
                "sensor_status": "forwarded",
                "core_response": core_response,
                "flushed_spool": flushed,
            }
        except Exception:
            spool_path = spool_scan(self.root, scan_payload)
            return result | {
                "sensor_status": "spooled",
                "spool_path": str(spool_path),
                "scan_payload": scan_payload,
            }

    def _reset_watchdog_state(self) -> None:
        self.watchdog_started_at = self.watchdog_last_run_started_at = None
        self.watchdog_last_run_completed_at = self.watchdog_next_run_at = None
        self.watchdog_last_error = self.watchdog_last_result = None
        self.watchdog_iterations = 0

    def _watchdog_loop(self) -> None:
        while not self.watchdog_stop_event.is_set():
            self.watchdog_last_run_started_at = datetime.now(timezone.utc).isoformat()
            self.watchdog_next_run_at = None
            try:
                result = self.perform_scan("live", trigger="watchdog")
                self.watchdog_last_result = self._summarize_result(result)
                self.watchdog_last_error = None
            except Exception as exc:
                self.watchdog_last_error = str(exc)
            finally:
                self.watchdog_iterations += 1
                self.watchdog_last_run_completed_at = datetime.now(timezone.utc).isoformat()
            if self.watchdog_stop_event.is_set():
                break
            interval = self.config.sensor.watchdog_interval_seconds if self.config else 60
            self.watchdog_next_run_at = (datetime.now(timezone.utc) + timedelta(seconds=interval)).isoformat()
            if self.watchdog_stop_event.wait(interval):
                break

        with self.watchdog_lock:
            if self.watchdog_thread and current_thread() is self.watchdog_thread:
                self.watchdog_thread = None
            self.watchdog_next_run_at = None
            self.watchdog_stop_event.clear()

    @staticmethod
    def _summarize_result(result: dict) -> dict:
        core_response = result.get("core_response") or {}
        counts = core_response.get("counts") or {}
        return {
            "sensor_status": result.get("sensor_status"),
            "scan_status": result.get("scan_status"),
            "response_count": result.get("response_count"),
            "run_id": core_response.get("run_id"),
            "suspect_count": counts.get("suspect"),
        }
