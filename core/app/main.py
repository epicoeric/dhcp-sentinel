from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core.app.classifier import classify_response
from core.app.config import DetectorConfig, load_config, resolve_path
from core.app.database import connect, init_db
from core.app.logging_utils import append_json_log
from core.app.models import DashboardEnvelope, ScanIngestPayload
from core.app.repository import Repository


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "data" / "config" / "detector.yml"
STATIC_DIR = ROOT / "core" / "static"


class AppState:
    def __init__(self) -> None:
        self.config: Optional[DetectorConfig] = None
        self.repository: Optional[Repository] = None
        self.log_path: Optional[Path] = None


state = AppState()


def initialize_state() -> None:
    state.config = load_config(CONFIG_PATH)
    db_path = resolve_path(ROOT, state.config.storage.database_path)
    log_path = resolve_path(ROOT, state.config.logging.path)
    connection = connect(db_path)
    init_db(connection)
    state.repository = Repository(connection)
    state.log_path = log_path
    append_json_log(log_path, "core_started", {"config_path": str(CONFIG_PATH)})


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_state()
    yield


app = FastAPI(title="Q7 OPS DHCP Sentinel", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="assets")


@app.get("/api/v1/health")
def health() -> dict:
    if not state.config or not state.repository:
        raise HTTPException(status_code=503, detail="core_not_ready")
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "validation_mode": state.config.validation_mode,
        "trusted_servers": len(state.config.trusted_dhcp_servers),
    }


@app.get("/api/v1/config")
def config_summary() -> dict:
    if not state.config:
        raise HTTPException(status_code=503, detail="config_not_loaded")
    return {
        "interface": state.config.interface,
        "timeout_seconds": state.config.timeout_seconds,
        "retries": state.config.retries,
        "validation_mode": state.config.validation_mode,
        "trusted_list_version": state.config.trusted_list_version,
        "transport": state.config.transport.model_dump(),
        "sensor": state.config.sensor.model_dump(),
        "trusted_servers": [server.model_dump() for server in state.config.trusted_dhcp_servers],
    }


@app.post("/api/v1/ingest")
def ingest(payload: ScanIngestPayload) -> dict:
    if not state.config or not state.repository or not state.log_path:
        raise HTTPException(status_code=503, detail="core_not_ready")

    classified = []
    for response in payload.responses:
        result = classify_response(response, state.config)
        classified.append((response.model_dump(mode="json"), result))

    summary = state.repository.store_run(payload, classified, state.config)
    append_json_log(
        state.log_path,
        "scan_ingested",
        {
            "run_id": summary["run_id"],
            "status": payload.status,
            "counts": summary["counts"],
            "events": summary["events"],
        },
    )
    return {"status": "stored", **summary}


@app.get("/api/v1/dashboard", response_model=DashboardEnvelope)
def dashboard() -> DashboardEnvelope:
    if not state.config or not state.repository:
        raise HTTPException(status_code=503, detail="core_not_ready")
    runs = state.repository.fetch_runs()
    events = state.repository.fetch_events()
    config_data = config_summary()
    return DashboardEnvelope(
        generated_at=datetime.now(timezone.utc),
        metrics=state.repository.fetch_metrics(),
        latest_run=runs[0] if runs else None,
        recent_runs=runs,
        recent_events=events,
        trusted_servers=config_data["trusted_servers"],
        config_summary={
            key: value
            for key, value in config_data.items()
            if key not in {"trusted_servers"}
        },
    )


@app.get("/api/v1/events")
def list_events() -> list[dict]:
    if not state.repository:
        raise HTTPException(status_code=503, detail="core_not_ready")
    return state.repository.fetch_events(40)


@app.get("/api/v1/runs")
def list_runs() -> list[dict]:
    if not state.repository:
        raise HTTPException(status_code=503, detail="core_not_ready")
    return state.repository.fetch_runs(40)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )
