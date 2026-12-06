"""Data contracts and strict prefix construction."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("INSUFFICIENT", "VERIFY", "HIGH_RISK")
LABEL_NAMES = {
    "INSUFFICIENT": "Chưa đủ bằng chứng",
    "VERIFY": "Cần xác minh thêm",
    "HIGH_RISK": "Có dấu hiệu rủi ro cao",
}


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def prefix(conversation: dict, turn: int) -> dict:
    """Return only observable fields. Labels, outcome and future events never pass."""
    if turn < 0 or turn > len(conversation["messages"]):
        raise ValueError("Lượt hội thoại nằm ngoài phạm vi")
    return {
        "history": [
            {"turn_id": m["turn_id"], "speaker": m["speaker"], "text": m["text"]}
            for m in conversation["messages"][:turn]
        ],
        "transaction_events": [
            {k: e[k] for k in ("available_at_turn", "sender_account", "source")}
            for e in conversation.get("transaction_events", [])
            if e["available_at_turn"] <= turn
        ],
    }


def validate(conversations: list[dict]) -> None:
    ids = set()
    family_splits: dict[str, str] = {}
    for c in conversations:
        cid = c["conversation_id"]
        if cid in ids:
            raise ValueError(f"ID trùng: {cid}")
        ids.add(cid)
        if c["source_type"] not in ("synthetic_template", "human_roleplay", "consented_real"):
            raise ValueError("Nguồn dữ liệu không hợp lệ")
        previous = family_splits.setdefault(c["family_id"], c["split"])
        if previous != c["split"]:
            raise ValueError("Một họ tình huống xuất hiện trong nhiều tập")
        if c["outcome"] not in ("scam", "benign", "unknown"):
            raise ValueError("Outcome không hợp lệ")
        for t, m in enumerate(c["messages"], 1):
            if m["turn_id"] != t or m["speaker"] not in ("user", "other"):
                raise ValueError("Lượt hoặc người nói không hợp lệ")
            if m["prefix_label"] not in LABELS or not m["text"].strip():
                raise ValueError("Nhãn hoặc nội dung không hợp lệ")
            for evidence in m.get("evidence_turn_ids", []):
                if not 1 <= evidence <= t:
                    raise ValueError("Bằng chứng tham chiếu tương lai")
        for event in c.get("transaction_events", []):
            if not 1 <= event["available_at_turn"] <= len(c["messages"]):
                raise ValueError("Thời điểm thông tin giao dịch không hợp lệ")

