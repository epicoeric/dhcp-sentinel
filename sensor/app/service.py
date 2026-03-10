from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from sensor.app.runtime import SensorBusyError, SensorRuntime


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "data" / "config" / "detector.yml"
FIXTURE_PATH = ROOT / "sensor" / "fixtures" / "sample-scan.json"
runtime = SensorRuntime(ROOT, CONFIG_PATH, FIXTURE_PATH)


class TriggerPayload(BaseModel):
    mode: Optional[str] = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    runtime.initialize()
    yield
    runtime.shutdown()


app = FastAPI(title="DHCP Sensor Host", version="1.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    try:
        return runtime.health()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/watchdog/status")
def watchdog_status() -> dict:
    if not runtime.config:
        raise HTTPException(status_code=503, detail="sensor_not_ready")
    return {"status": "ok", "watchdog": runtime.watchdog_status()}


@app.post("/watchdog/start")
def watchdog_start() -> dict:
    if not runtime.config:
        raise HTTPException(status_code=503, detail="sensor_not_ready")
    return {"status": "ok", "watchdog": runtime.start_watchdog()}


@app.post("/watchdog/stop")
def watchdog_stop() -> dict:
    if not runtime.config:
        raise HTTPException(status_code=503, detail="sensor_not_ready")
    return {"status": "ok", "watchdog": runtime.stop_watchdog()}


@app.post("/scan")
def scan(payload: Optional[TriggerPayload] = None) -> dict:
    if not runtime.config:
        raise HTTPException(status_code=503, detail="sensor_not_ready")
    mode = payload.mode if payload and payload.mode else None
    try:
        return runtime.perform_scan(mode or runtime.config.sensor.default_mode)
    except SensorBusyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except RuntimeError as exc:
        detail = str(exc)
        status_code = 503 if detail == "sensor_not_ready" else 403 if detail == "fixture_mode_disabled" else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
