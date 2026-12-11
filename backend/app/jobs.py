"""Hàng đợi phân tích nền cục bộ (1 worker, giới hạn số tác vụ chờ). Không cần Redis.

Trạng thái: queued -> running -> succeeded | failed; superseded nếu hội thoại đã sang revision mới
(trước khi chạy: bỏ qua; sau khi chạy: vẫn lưu kết quả nhưng không coi là kết quả hiện hành).
"""
from __future__ import annotations

import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from app import config, db
from app.errors import ApiError
from app.schemas import AnalyzeRequest
from app.services import turnguard_adapter as adapter

log = logging.getLogger("turnguard.jobs")


class AnalysisQueue:
    def __init__(self) -> None:
        self._executor: ThreadPoolExecutor | None = None
        self._lock = threading.Lock()
        self._pending = 0
        self.running_id: str | None = None

    def start(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="analysis")
        self._recover()

    def stop(self) -> None:
        if self._executor:
            self._executor.shutdown(wait=False, cancel_futures=True)

    @property
    def pending(self) -> int:
        return self._pending

    def submit(self, analysis_id: str) -> None:
        with self._lock:
            if self._pending >= config.MAX_QUEUE:
                raise ApiError(429, "queue_full", "Đang có quá nhiều yêu cầu phân tích. Thử lại sau ít giây.")
            self._pending += 1
        assert self._executor is not None, "AnalysisQueue chưa start()"
        self._executor.submit(self._run_safe, analysis_id)

    def _recover(self) -> None:
        """Sau khi khởi động lại: tác vụ đang chạy dở -> failed, tác vụ chờ -> chạy lại."""
        with db.tx() as conn:
            conn.execute("UPDATE analyses SET status='failed', error=?, finished_at=? WHERE status='running'",
                         ("Dịch vụ bị khởi động lại khi đang phân tích. Hãy chạy lại.", db.now()))
            queued = [r[0] for r in conn.execute("SELECT id FROM analyses WHERE status='queued' ORDER BY created_at")]
        for aid in queued:
            try:
                self.submit(aid)
            except ApiError:
                break

    def _run_safe(self, aid: str) -> None:
        try:
            self._run(aid)
        except Exception:  # noqa: BLE001
            log.exception("Tác vụ %s lỗi ngoài dự kiến", aid)
            with db.tx() as conn:
                conn.execute("UPDATE analyses SET status='failed', error=?, finished_at=? WHERE id=? "
                             "AND status IN ('queued','running')", ("Lỗi máy chủ khi phân tích.", db.now(), aid))
        finally:
            with self._lock:
                self._pending -= 1
            self.running_id = None

    def _run(self, aid: str) -> None:
        with db.tx() as conn:
            row = conn.execute("SELECT * FROM analyses WHERE id = ?", (aid,)).fetchone()
            if row is None or row["status"] != "queued":
                return
            conv = conn.execute("SELECT revision FROM conversations WHERE id = ?", (row["conversation_id"],)).fetchone()
            if conv is None:
                return
            if conv["revision"] != row["revision"]:
                conn.execute("UPDATE analyses SET status='superseded', finished_at=? WHERE id=?", (db.now(), aid))
                return
            conn.execute("UPDATE analyses SET status='running', started_at=? WHERE id=?", (db.now(), aid))
            snap, method = json.loads(row["input_snapshot"]), row["method"]
        self.running_id = aid

        try:
            trace = adapter.analyze_trace(AnalyzeRequest(**snap, method=method))
            result = {"final": trace.turns[-1].analysis.model_dump(),
                      "turns": [t.model_dump() for t in trace.turns],
                      "first_high_turn": trace.first_high_turn}
            status, error = "succeeded", None
        except (adapter.ModelUnavailable, ValueError) as exc:
            result, status, error = None, "failed", str(exc)

        with db.tx() as conn:
            conv = conn.execute("SELECT revision FROM conversations WHERE id = ?",
                                (row["conversation_id"],)).fetchone()
            if conv is None:  # phiên đã bị xoá trong lúc chạy
                return
            if status == "succeeded" and conv["revision"] != row["revision"]:
                status = "superseded"  # giữ kết quả để đối chiếu, không ghi đè kết quả của revision mới
            conn.execute("UPDATE analyses SET status=?, result=?, error=?, finished_at=? WHERE id=?",
                         (status, json.dumps(result, ensure_ascii=False) if result else None, error, db.now(), aid))


queue = AnalysisQueue()
