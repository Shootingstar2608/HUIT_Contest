"""TurnGuard API + phục vụ giao diện đã build (frontend/dist) trên cùng một cổng."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import db, errors
from app.jobs import queue
from app.routers import analyses, analyze, conversations, methods, scenarios, system
from app.services import turnguard_adapter

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.migrate()  # tạo/nâng cấp SQLite trong thư mục dữ liệu runtime
    turnguard_adapter.warmup()  # nạp mô hình + encoder + dữ liệu một lần khi khởi động
    queue.start()
    yield
    queue.stop()


app = FastAPI(
    title="TurnGuard API",
    description="API phân tích hội thoại chuyển nhầm tiền theo từng lượt, bọc package turnguard.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [o.strip() for o in os.getenv(
    "CORS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

errors.install(app)
app.include_router(system.router)
app.include_router(conversations.router)
app.include_router(analyses.router)
app.include_router(methods.router)
app.include_router(scenarios.router)
app.include_router(analyze.router)


# ---- Giao diện (chỉ khi đã build frontend) -----------------------------------
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        file = DIST / path
        if path and file.is_file() and DIST in file.resolve().parents:
            return FileResponse(file)
        return FileResponse(DIST / "index.html")
