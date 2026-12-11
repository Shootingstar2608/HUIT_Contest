import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
# Thư mục gốc có app.py (Streamlit) trùng tên package `app` của backend: ưu tiên backend.
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != BACKEND]
sys.path.insert(0, str(BACKEND))
if "app" in sys.modules and not getattr(sys.modules["app"], "__path__", None):
    del sys.modules["app"]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """App với SQLite tạm, không đụng webdata/ thật."""
    from fastapi.testclient import TestClient

    from app import config

    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    from app.main import app

    with TestClient(app) as c:
        yield c
