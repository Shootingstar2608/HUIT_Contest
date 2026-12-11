#!/usr/bin/env bash
# Chạy website TurnGuard: giao diện React (frontend/) + API FastAPI (backend/) bọc package turnguard/.
#
#   bash run_web.sh        -> build giao diện (nếu cần) rồi chạy tất cả ở http://127.0.0.1:8000
#   bash run_web.sh dev    -> chế độ phát triển: Vite hot-reload :5173 + API tự reload :8000
#   bash run_web.sh test   -> chạy kiểm thử backend (API workspace, tình huống nghiệm thu C1)
#   PORT=9000 bash run_web.sh   -> đổi cổng
#   TURNGUARD_DATA_DIR=...       -> đổi thư mục lưu SQLite (mặc định webdata/)
#
# Demo Streamlit cũ vẫn chạy bằng: bash run_demo.sh
set -euo pipefail
cd -- "$(dirname -- "$0")"

MODE="${1:-prod}"
PORT="${PORT:-8000}"
PY=".venv/bin/python"

say() { printf '\033[1;36m[TurnGuard]\033[0m %s\n' "$*"; }

# 1) Môi trường Python ----------------------------------------------------------
if [ ! -x "$PY" ]; then
  say "Chưa có .venv, đang tạo và cài thư viện (lần đầu sẽ hơi lâu)..."
  python3 -m venv .venv
  "$PY" -m pip install -q --upgrade pip
  "$PY" -m pip install -r requirements.txt
fi
if ! "$PY" -c "import fastapi, uvicorn" 2>/dev/null; then
  say "Cài FastAPI/uvicorn cho backend..."
  "$PY" -m pip install -q -r backend/requirements.txt
fi
if [ ! -f models/turnguard.joblib ]; then
  say "Chưa có models/turnguard.joblib: chỉ dùng được phương pháp luật (Từ khóa / Bộ kiểm tra bằng chứng)."
  say "Muốn có mô hình AI, chạy một lần: $PY run_pipeline.py"
fi

# 2) Giao diện -----------------------------------------------------------------
need_node() {
  command -v npm >/dev/null 2>&1 || { say "Cần Node.js 20+ (brew install node hoặc https://nodejs.org)."; exit 1; }
  [ -d frontend/node_modules ] || { say "Cài thư viện giao diện (npm install)..."; (cd frontend && npm install --no-audit --no-fund); }
}

open_when_ready() {  # mở trình duyệt khi server đã sẵn sàng
  local url="$1" health="$2"
  for _ in $(seq 1 120); do
    if curl -fsS "$health" >/dev/null 2>&1; then
      say "Sẵn sàng: $url  (Ctrl+C để dừng)"
      command -v open >/dev/null 2>&1 && open "$url" || true
      return
    fi
    sleep 1
  done
}

if [ "$MODE" = "test" ]; then
  "$PY" -c "import pytest" 2>/dev/null || "$PY" -m pip install -q pytest
  cd backend && exec env PYTHONDONTWRITEBYTECODE=1 "../$PY" -m pytest -q -p no:cacheprovider tests
fi

if [ "$MODE" = "dev" ]; then
  need_node
  say "Chế độ dev: API :$PORT, giao diện http://127.0.0.1:5173"
  "$PY" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port "$PORT" --reload --reload-dir backend &
  API_PID=$!
  trap 'kill $API_PID 2>/dev/null || true' EXIT INT TERM
  open_when_ready "http://127.0.0.1:5173" "http://127.0.0.1:$PORT/api/health" &
  cd frontend && TURNGUARD_API="http://127.0.0.1:$PORT" npm run dev
  exit 0
fi

# Build lại khi chưa có dist hoặc mã giao diện mới hơn bản build
if [ ! -f frontend/dist/index.html ] || \
   [ -n "$(find frontend/src frontend/public frontend/index.html frontend/package.json frontend/vite.config.ts -newer frontend/dist/index.html 2>/dev/null | head -n 1)" ]; then
  need_node
  say "Build giao diện..."
  (cd frontend && npm run build)
fi

say "Khởi động (đang nạp mô hình)..."
open_when_ready "http://127.0.0.1:$PORT" "http://127.0.0.1:$PORT/api/health" &
exec "$PY" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port "$PORT"
