import platform

from fastapi import APIRouter

from app import config, db, repository as repo
from app.jobs import queue
from app.services import turnguard_adapter as adapter

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health() -> dict:
    info = adapter.model_info()
    return {"status": "ok", "model_loaded": info["model_loaded"], "default_method": info["default_method"]}


@router.get("/model/status")
def model_status() -> dict:
    with db.read() as conn:
        schema = conn.execute("PRAGMA user_version").fetchone()[0]
    return {
        **adapter.model_info(),
        "queue": {"pending": queue.pending, "running": queue.running_id, "max": config.MAX_QUEUE},
        "storage": {"engine": "SQLite", "path": str(config.DB_PATH), "schema_version": schema, **repo.stats()},
        "python": platform.python_version(),
    }
