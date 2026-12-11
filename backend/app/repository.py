"""Truy cập dữ liệu workspace. Mọi thay đổi đầu vào đều tăng revision trong cùng transaction."""
from __future__ import annotations

import json
import re
import sqlite3
import uuid
from typing import Any

from app import config, db
from app.errors import ApiError, not_found
from app.schemas_workspace import (
    AnalysisOut,
    AnalysisResult,
    AnalysisSummary,
    ConversationDetail,
    ConversationSummary,
    FactIn,
    FactOut,
    MessageIn,
    MessageOut,
)
from app.services.turnguard_adapter import SPEAKER_TO_TG, SPEAKER_TO_VI, method_name

FACT_LABELS = {"sender_account": "Tài khoản gửi ban đầu"}
SOURCE_LABELS = {"user_input": "Người dùng cung cấp"}


def new_id() -> str:
    return uuid.uuid4().hex[:16]


# ---- helpers -----------------------------------------------------------------
def _conv_row(conn: sqlite3.Connection, cid: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM conversations WHERE id = ?", (cid,)).fetchone()
    if row is None:
        raise not_found("phiên hội thoại")
    return row


def _bump(conn: sqlite3.Connection, cid: str) -> int:
    conn.execute("UPDATE conversations SET revision = revision + 1, updated_at = ? WHERE id = ?", (db.now(), cid))
    return conn.execute("SELECT revision FROM conversations WHERE id = ?", (cid,)).fetchone()[0]


def _count_messages(conn: sqlite3.Connection, cid: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM messages WHERE conversation_id = ?", (cid,)).fetchone()[0]


def _ensure_capacity(conn: sqlite3.Connection, cid: str, adding: int) -> None:
    if _count_messages(conn, cid) + adding > config.MAX_MESSAGES_PER_CONVERSATION:
        raise ApiError(422, "too_many_messages",
                       f"Một phiên tối đa {config.MAX_MESSAGES_PER_CONVERSATION} tin nhắn.", "messages")


def normalize_account(value: str) -> str:
    v = re.sub(r"[\s.\-]", "", value)
    if not re.fullmatch(r"[0-9*xX]{4,24}", v):
        raise ApiError(422, "invalid_account",
                       "Số tài khoản chỉ gồm chữ số (có thể che bằng * hoặc x), dài 4–24 ký tự.", "value")
    return v


def _insert_messages(conn, cid: str, messages: list[MessageIn], start: int) -> None:
    t = db.now()
    conn.executemany(
        "INSERT INTO messages (id, conversation_id, position, speaker, text, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(new_id(), cid, start + i, SPEAKER_TO_TG[m.speaker], m.text, t, t) for i, m in enumerate(messages)],
    )


def _renumber(conn, cid: str) -> None:
    """Đánh lại vị trí 1..N liên tục (dùng số âm tạm để không vi phạm UNIQUE)."""
    rows = conn.execute("SELECT id FROM messages WHERE conversation_id = ? ORDER BY position", (cid,)).fetchall()
    for i, r in enumerate(rows, 1):
        conn.execute("UPDATE messages SET position = ? WHERE id = ?", (-i, r["id"]))
    conn.execute("UPDATE messages SET position = -position WHERE conversation_id = ?", (cid,))


def _fact_out(r: sqlite3.Row) -> FactOut:
    return FactOut(id=r["id"], kind=r["kind"], label=FACT_LABELS.get(r["kind"], r["kind"]), value=r["value"],
                   source=r["source"], source_label=SOURCE_LABELS.get(r["source"], r["source"]),
                   available_at_turn=r["available_at_turn"], created_at=r["created_at"])


def _analysis_summary(r: sqlite3.Row, current_revision: int) -> AnalysisSummary:
    label = None
    if r["result"]:
        label = json.loads(r["result"])["final"]["label"]
    return AnalysisSummary(
        id=r["id"], conversation_id=r["conversation_id"], revision=r["revision"], method=r["method"],
        method_name=method_name(r["method"]), model_version=r["model_version"], status=r["status"],
        is_stale=r["revision"] < current_revision, label=label, error=r["error"], created_at=r["created_at"],
        started_at=r["started_at"], finished_at=r["finished_at"],
    )


def _analysis_out(r: sqlite3.Row, current_revision: int) -> AnalysisOut:
    s = _analysis_summary(r, current_revision)
    result = AnalysisResult(**json.loads(r["result"])) if r["result"] else None
    return AnalysisOut(**s.model_dump(), result=result)


# ---- conversations ------------------------------------------------------------
def list_conversations(q: str | None = None) -> list[ConversationSummary]:
    sql = """
      SELECT c.*, (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count,
        (SELECT a.result FROM analyses a WHERE a.conversation_id = c.id AND a.result IS NOT NULL
           ORDER BY a.created_at DESC LIMIT 1) AS latest_result,
        (SELECT a.revision FROM analyses a WHERE a.conversation_id = c.id AND a.result IS NOT NULL
           ORDER BY a.created_at DESC LIMIT 1) AS latest_rev
      FROM conversations c {where} ORDER BY c.updated_at DESC LIMIT 500"""
    params: tuple[Any, ...] = ()
    where = ""
    if q and q.strip():
        where, params = "WHERE c.title LIKE ? ESCAPE '\\'", ("%" + q.strip().replace("%", "\\%").replace("_", "\\_") + "%",)
    with db.read() as conn:
        rows = conn.execute(sql.format(where=where), params).fetchall()
    out = []
    for r in rows:
        label = json.loads(r["latest_result"])["final"]["label"] if r["latest_result"] else None
        out.append(ConversationSummary(
            id=r["id"], title=r["title"], revision=r["revision"], message_count=r["message_count"],
            created_at=r["created_at"], updated_at=r["updated_at"], latest_label=label,
            latest_is_stale=bool(r["latest_rev"] is not None and r["latest_rev"] < r["revision"]),
        ))
    return out


def create_conversation(title: str | None, messages: list[MessageIn], facts: list[FactIn]) -> str:
    cid, t = new_id(), db.now()
    with db.tx() as conn:
        n = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        conn.execute("INSERT INTO conversations (id, title, revision, created_at, updated_at) VALUES (?,?,1,?,?)",
                     (cid, (title or "").strip() or f"Hội thoại {n + 1}", t, t))
        _insert_messages(conn, cid, messages, 1)
        for f in facts:
            conn.execute("INSERT INTO facts (id, conversation_id, kind, value, source, available_at_turn, created_at) "
                         "VALUES (?,?,?,?,?,?,?)", (new_id(), cid, f.kind, normalize_account(f.value), "user_input",
                                                    f.available_at_turn, t))
    return cid


def get_conversation(cid: str) -> ConversationDetail:
    with db.read() as conn:
        c = _conv_row(conn, cid)
        msgs = conn.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY position", (cid,)).fetchall()
        facts = conn.execute("SELECT * FROM facts WHERE conversation_id = ? ORDER BY created_at", (cid,)).fetchall()
        latest = conn.execute("SELECT * FROM analyses WHERE conversation_id = ? AND result IS NOT NULL "
                              "ORDER BY created_at DESC LIMIT 1", (cid,)).fetchone()
        last = conn.execute("SELECT * FROM analyses WHERE conversation_id = ? ORDER BY created_at DESC LIMIT 1",
                            (cid,)).fetchone()
        active = conn.execute("SELECT * FROM analyses WHERE conversation_id = ? AND status IN ('queued','running') "
                              "ORDER BY created_at DESC LIMIT 1", (cid,)).fetchone()
    rev = c["revision"]
    latest_out = _analysis_out(latest, rev) if latest else None
    return ConversationDetail(
        id=c["id"], title=c["title"], revision=rev, message_count=len(msgs), created_at=c["created_at"],
        updated_at=c["updated_at"], latest_label=latest_out.label if latest_out else None,
        latest_is_stale=bool(latest_out and latest_out.is_stale),
        messages=[MessageOut(id=m["id"], turn_id=m["position"], speaker=SPEAKER_TO_VI[m["speaker"]], text=m["text"])
                  for m in msgs],
        facts=[_fact_out(f) for f in facts],
        latest_analysis=latest_out,
        active_analysis=_analysis_summary(active, rev) if active else None,
        last_attempt=_analysis_summary(last, rev) if last else None,
    )


def rename_conversation(cid: str, title: str) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        conn.execute("UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?", (title.strip(), db.now(), cid))


def delete_conversation(cid: str) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        # ON DELETE CASCADE xoá messages, facts, analyses
        conn.execute("DELETE FROM conversations WHERE id = ?", (cid,))


# ---- messages -------------------------------------------------------------------
def add_message(cid: str, msg: MessageIn, position: int | None = None) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        _ensure_capacity(conn, cid, 1)
        n = _count_messages(conn, cid)
        if position is None or position > n:
            _insert_messages(conn, cid, [msg], n + 1)
        else:
            if position < 1:
                raise ApiError(422, "invalid_position", "Vị trí lượt phải từ 1.", "position")
            # dời các tin phía sau xuống một lượt
            conn.execute("UPDATE messages SET position = -(position + 1) WHERE conversation_id = ? AND position >= ?",
                         (cid, position))
            conn.execute("UPDATE messages SET position = -position WHERE conversation_id = ? AND position < 0", (cid,))
            _insert_messages(conn, cid, [msg], position)
        _bump(conn, cid)


def bulk_messages(cid: str, messages: list[MessageIn], mode: str) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        if mode == "replace":
            conn.execute("DELETE FROM messages WHERE conversation_id = ?", (cid,))
        _ensure_capacity(conn, cid, len(messages))
        _insert_messages(conn, cid, messages, _count_messages(conn, cid) + 1)
        _bump(conn, cid)


def update_message(cid: str, mid: str, speaker: str | None, text: str | None) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        row = conn.execute("SELECT * FROM messages WHERE id = ? AND conversation_id = ?", (mid, cid)).fetchone()
        if row is None:
            raise not_found("tin nhắn")
        new_speaker = SPEAKER_TO_TG[speaker] if speaker else row["speaker"]
        new_text = text.strip() if text is not None else row["text"]
        if not new_text:
            raise ApiError(422, "invalid_input", "Nội dung tin nhắn không được để trống.", "text")
        if new_speaker == row["speaker"] and new_text == row["text"]:
            return  # không đổi gì -> không tạo revision
        conn.execute("UPDATE messages SET speaker = ?, text = ?, updated_at = ? WHERE id = ?",
                     (new_speaker, new_text, db.now(), mid))
        _bump(conn, cid)


def delete_message(cid: str, mid: str) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        cur = conn.execute("DELETE FROM messages WHERE id = ? AND conversation_id = ?", (mid, cid))
        if cur.rowcount == 0:
            raise not_found("tin nhắn")
        _renumber(conn, cid)
        _bump(conn, cid)


# ---- facts -------------------------------------------------------------------------
def set_fact(cid: str, fact: FactIn) -> None:
    """Mỗi loại thông tin giữ một giá trị: ghi mới sẽ thay giá trị cũ (vẫn tạo revision mới)."""
    value = normalize_account(fact.value)
    with db.tx() as conn:
        _conv_row(conn, cid)
        conn.execute("DELETE FROM facts WHERE conversation_id = ? AND kind = ?", (cid, fact.kind))
        conn.execute("INSERT INTO facts (id, conversation_id, kind, value, source, available_at_turn, created_at) "
                     "VALUES (?,?,?,?,?,?,?)", (new_id(), cid, fact.kind, value, "user_input",
                                                fact.available_at_turn, db.now()))
        _bump(conn, cid)


def delete_fact(cid: str, fid: str) -> None:
    with db.tx() as conn:
        _conv_row(conn, cid)
        if conn.execute("DELETE FROM facts WHERE id = ? AND conversation_id = ?", (fid, cid)).rowcount == 0:
            raise not_found("thông tin")
        _bump(conn, cid)


# ---- analyses ----------------------------------------------------------------------
def snapshot(conn, cid: str) -> tuple[int, dict]:
    """Ảnh chụp đầu vào của revision hiện tại (để phân tích và mở lại đối chiếu)."""
    c = _conv_row(conn, cid)
    msgs = conn.execute("SELECT position, speaker, text FROM messages WHERE conversation_id = ? ORDER BY position",
                        (cid,)).fetchall()
    facts = conn.execute("SELECT kind, value, source, available_at_turn FROM facts WHERE conversation_id = ?",
                         (cid,)).fetchall()
    return c["revision"], {
        "history": [{"turn_id": m["position"], "speaker": SPEAKER_TO_VI[m["speaker"]], "text": m["text"]} for m in msgs],
        "transaction_events": [{"sender_account": f["value"], "source": f["source"],
                                "available_at_turn": f["available_at_turn"]} for f in facts if f["kind"] == "sender_account"],
    }


def create_analysis(cid: str, method: str, model_version: str) -> tuple[AnalysisSummary, bool]:
    """Tạo tác vụ cho revision hiện tại. Trả (tác vụ, mới_tạo). Bấm nhiều lần không tạo trùng."""
    with db.tx() as conn:
        revision, snap = snapshot(conn, cid)
        if not snap["history"]:
            raise ApiError(422, "empty_conversation", "Hội thoại chưa có tin nhắn nào để phân tích.", "messages")
        existing = conn.execute(
            "SELECT * FROM analyses WHERE conversation_id = ? AND revision = ? AND method = ? "
            "AND status IN ('queued','running') ORDER BY created_at DESC LIMIT 1", (cid, revision, method)).fetchone()
        if existing:
            return _analysis_summary(existing, revision), False
        # tác vụ cũ đang chờ của phiên này không còn ý nghĩa
        conn.execute("UPDATE analyses SET status = 'superseded', finished_at = ? WHERE conversation_id = ? "
                     "AND status = 'queued'", (db.now(), cid))
        aid = new_id()
        conn.execute("INSERT INTO analyses (id, conversation_id, revision, method, model_version, status, "
                     "input_snapshot, created_at) VALUES (?,?,?,?,?,'queued',?,?)",
                     (aid, cid, revision, method, model_version, json.dumps(snap, ensure_ascii=False), db.now()))
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (aid,)).fetchone()
        return _analysis_summary(row, revision), True


def get_analysis(aid: str, with_snapshot: bool = False) -> tuple[AnalysisOut, dict | None]:
    with db.read() as conn:
        r = conn.execute("SELECT * FROM analyses WHERE id = ?", (aid,)).fetchone()
        if r is None:
            raise not_found("lần phân tích")
        rev = conn.execute("SELECT revision FROM conversations WHERE id = ?", (r["conversation_id"],)).fetchone()[0]
    return _analysis_out(r, rev), (json.loads(r["input_snapshot"]) if with_snapshot else None)


def list_analyses(cid: str) -> list[AnalysisSummary]:
    with db.read() as conn:
        rev = _conv_row(conn, cid)["revision"]
        rows = conn.execute("SELECT * FROM analyses WHERE conversation_id = ? ORDER BY created_at DESC LIMIT 50",
                            (cid,)).fetchall()
    return [_analysis_summary(r, rev) for r in rows]


def export_conversation(cid: str) -> dict:
    detail = get_conversation(cid)
    with db.read() as conn:
        rows = conn.execute("SELECT * FROM analyses WHERE conversation_id = ? ORDER BY created_at", (cid,)).fetchall()
    analyses = []
    for r in rows:
        a = _analysis_out(r, detail.revision).model_dump()
        a["input_snapshot"] = json.loads(r["input_snapshot"])
        analyses.append(a)
    data = detail.model_dump(exclude={"latest_analysis", "active_analysis", "last_attempt"})
    return {"format": "turnguard-conversation", "version": 1, "exported_at": db.now(),
            "conversation": data, "analyses": analyses}


def stats() -> dict:
    with db.read() as conn:
        return {k: conn.execute(f"SELECT COUNT(*) FROM {k}").fetchone()[0]
                for k in ("conversations", "messages", "facts", "analyses")}
