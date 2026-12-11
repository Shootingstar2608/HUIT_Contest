"""Cấu hình chạy web. Mọi giá trị đọc từ biến môi trường để dễ đổi khi đóng gói."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Thư mục dữ liệu runtime (SQLite) tách khỏi mã nguồn
DATA_DIR = Path(os.getenv("TURNGUARD_DATA_DIR", ROOT / "webdata")).resolve()
DB_PATH = Path(os.getenv("TURNGUARD_DB", DATA_DIR / "turnguard.db")).resolve()

MAX_MESSAGE_LENGTH = 1000
MAX_MESSAGES_PER_CONVERSATION = 200
MAX_TITLE_LENGTH = 120
MAX_QUEUE = int(os.getenv("TURNGUARD_MAX_QUEUE", "20"))  # số tác vụ chờ tối đa
