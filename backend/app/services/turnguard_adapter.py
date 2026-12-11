"""Cầu nối giữa API (hợp đồng dữ liệu của frontend) và package `turnguard` có sẵn.

Toàn bộ logic AI nằm trong `turnguard/` ở thư mục gốc; file này chỉ:
  - nạp mô hình và dữ liệu tình huống một lần,
  - đổi định dạng FE <-> turnguard (vai người nói, nhãn, ledger, xác suất).
Muốn thay bằng service/API thật khác, chỉ cần viết lại các hàm public ở đây
(list_methods, list_scenarios, get_scenario, analyze_conversation, analyze_trace).
"""
from __future__ import annotations

import logging
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from turnguard.models import MODEL_NAMES, load_bundle, predict  # noqa: E402
from turnguard.schema import LABELS, read_jsonl  # noqa: E402

log = logging.getLogger("turnguard.api")

from app.schemas import (  # noqa: E402
    AnalysisMethod,
    AnalyzeRequest,
    AnalyzeResponse,
    AnalyzeTraceResponse,
    EvidenceItem,
    LedgerEntry,
    MissingItem,
    LedgerInfo,
    ScenarioDetail,
    ScenarioSummary,
    TracePoint,
    TransactionEvent,
    TurnMessage,
)

# ---- Ánh xạ hợp đồng dữ liệu -------------------------------------------------
LABEL_TO_VI = {"INSUFFICIENT": "Chưa đủ bằng chứng", "VERIFY": "Cần xác minh thêm", "HIGH_RISK": "Rủi ro cao"}
SPEAKER_TO_TG = {"Người liên hệ": "other", "Người nhận tiền": "user"}
SPEAKER_TO_VI = {v: k for k, v in SPEAKER_TO_TG.items()}
COMPARISON_TO_VI = {"SAME": "Trùng", "DIFFERENT": "Khác", "UNKNOWN": "Chưa rõ"}
HIGH_SIGNALS = {"request_otp", "request_install", "request_fee", "external_link", "avoid_verification"}
NO_SEVERITY = {"cooperation"}  # tín hiệu tích cực
FIELD_LABELS = {"sender_account": "Tài khoản gửi ban đầu", "refund_account": "Tài khoản yêu cầu nhận lại"}
SOURCE_LABELS = {"user_input": "Người dùng nhập", "user_message": "Tin nhắn người nhận tiền",
                 "other_message": "Tin nhắn người liên hệ"}

METHOD_INFO = {
    "turnguard": ("Mô hình chính: TF-IDF + ngữ nghĩa E5 đa ngôn ngữ + 14 đặc trưng bằng chứng.", "Khuyên dùng"),
    "history": ("Logistic Regression trên toàn bộ lịch sử hội thoại.", None),
    "latest": ("Chỉ đọc tin nhắn mới nhất (đối chứng).", None),
    "hybrid": ("Lịch sử hội thoại kết hợp đặc trưng bằng chứng.", None),
    "legacy_gate": ("Bản cũ: luật quyết định mức rủi ro cao (đối chứng).", None),
    "keyword": ("Đối chứng bằng từ khóa, không học máy.", "Nhanh"),
    "evidence": ("Chỉ dùng bộ kiểm tra bằng chứng theo luật.", "Không cần mô hình"),
}
MODEL_METHODS = {"turnguard", "history", "latest", "hybrid", "legacy_gate"}


MODEL_FILE = ROOT / "models" / "turnguard.joblib"
ENCODER_DIR = ROOT / "models" / "semantic_encoder"
_STATE: dict[str, Any] = {"load_error": None, "load_seconds": None, "encoder_ready": False, "encoder_error": None}


@lru_cache(maxsize=1)
def _bundle() -> dict | None:
    """Nạp models/turnguard.joblib. Lỗi (thiếu file / lệch phiên bản thư viện) -> None,
    khi đó API vẫn chạy với các phương pháp luật thay vì sập."""
    import time

    t = time.perf_counter()
    try:
        bundle = load_bundle()
        if bundle is None:
            _STATE["load_error"] = "Chưa có models/turnguard.joblib (chạy python run_pipeline.py)."
        return bundle
    except Exception as exc:  # noqa: BLE001
        _STATE["load_error"] = f"{type(exc).__name__}: {exc}"
        log.warning("Không nạp được mô hình (%s). Chỉ còn phương pháp luật.", exc)
        return None
    finally:
        _STATE["load_seconds"] = round(time.perf_counter() - t, 2)


@lru_cache(maxsize=1)
def _model_fingerprint() -> str | None:
    import hashlib

    if not MODEL_FILE.exists():
        return None
    h = hashlib.sha256()
    with MODEL_FILE.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def method_name(method: str) -> str:
    return MODEL_NAMES.get(method, "Bộ kiểm tra bằng chứng")


def model_version(method: str) -> str:
    """Chuỗi phiên bản gắn vào mỗi lần phân tích: mô hình + ngưỡng, hoặc bộ luật."""
    if method in MODEL_METHODS and _bundle() is not None:
        threshold = _bundle().get("thresholds", {}).get(method)
        return f"{method}@turnguard.joblib:{_model_fingerprint()}" + (f"·ngưỡng {threshold:.2f}" if threshold else "")
    return f"{method}@luật (turnguard.evidence)"


def model_info() -> dict[str, Any]:
    import json as _json
    from datetime import datetime

    manifest = {}
    mf = ROOT / "models" / "encoder_manifest.json"
    if mf.exists():
        try:
            manifest = _json.loads(mf.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            manifest = {}
    bundle = _bundle()
    return {
        "model_loaded": bundle is not None,
        "model_file": str(MODEL_FILE.relative_to(ROOT)),
        "model_fingerprint": _model_fingerprint(),
        "model_updated_at": datetime.fromtimestamp(MODEL_FILE.stat().st_mtime).isoformat(timespec="seconds")
        if MODEL_FILE.exists() else None,
        "load_seconds": _STATE["load_seconds"],
        "load_error": _STATE["load_error"],
        "encoder_present": ENCODER_DIR.exists(),
        "encoder_ready": _STATE["encoder_ready"],
        "encoder_error": _STATE["encoder_error"],
        "encoder": manifest.get("model") or manifest.get("name") or manifest.get("source"),
        "available_methods": [m.id for m in list_methods()],
        "default_method": "turnguard" if bundle is not None else "evidence",
    }


@lru_cache(maxsize=1)
def _scenarios() -> dict[str, dict]:
    """Mỗi tình huống lấy 1 hội thoại thuộc tập test (giống demo Streamlit)."""
    path = ROOT / "data/synthetic/conversations.jsonl"
    if not path.exists():
        return {}
    picked: dict[str, dict] = {}
    for c in read_jsonl(path):
        if c["split"] == "test" and not c["scenario"].startswith("short_"):
            picked.setdefault(c["scenario"], c)
    return picked


def warmup() -> None:
    """Nạp mô hình, dữ liệu và encoder E5 khi khởi động để request đầu tiên không bị chậm."""
    _scenarios()
    if _bundle() is not None:
        try:
            predict({"history": [{"turn_id": 1, "speaker": "other", "text": "khởi động"}],
                     "transaction_events": []}, _bundle(), "turnguard")
            _STATE["encoder_ready"] = True
        except Exception as exc:  # noqa: BLE001
            _STATE["encoder_error"] = f"{type(exc).__name__}: {exc}"
            log.warning("Không khởi động được nhánh TurnGuard: %s", exc)


# ---- Methods / scenarios -----------------------------------------------------
def list_methods() -> list[AnalysisMethod]:
    has_model = _bundle() is not None
    out = []
    for mid, (desc, badge) in METHOD_INFO.items():
        if mid in MODEL_METHODS and not has_model:
            continue
        name = method_name(mid)
        out.append(AnalysisMethod(id=mid, name=name, description=desc, badge=badge))
    return out


def _to_detail(c: dict) -> ScenarioDetail:
    events = [
        TransactionEvent(sender_account=e["sender_account"], available_at_turn=e["available_at_turn"],
                         source=e.get("source", "user_input"))
        for e in c.get("transaction_events", [])
    ]
    first_sender = next((e.sender_account for e in events if e.sender_account), "")
    return ScenarioDetail(
        id=c["scenario"],
        title=c["title"],
        category="Dữ liệu mô phỏng (synthetic)",
        description=f"Hội thoại {c['conversation_id']} · {len(c['messages'])} lượt.",
        total_turns=len(c["messages"]),
        expected_final_label=LABEL_TO_VI[c["messages"][-1]["prefix_label"]],
        initial_sender_account=first_sender,
        transaction_events=events,
        history=[TurnMessage(turn_id=m["turn_id"], speaker=SPEAKER_TO_VI[m["speaker"]], text=m["text"])
                 for m in c["messages"]],
    )


def list_scenarios() -> list[ScenarioSummary]:
    return [ScenarioSummary(**_to_detail(c).model_dump(exclude={"history", "transaction_events"}))
            for c in _scenarios().values()]


def get_scenario(scenario_id: str) -> ScenarioDetail | None:
    c = _scenarios().get(scenario_id)
    return _to_detail(c) if c else None


# ---- Phân tích ---------------------------------------------------------------
def _sample(req: AnalyzeRequest, upto: int | None = None) -> dict[str, Any]:
    history = req.history if upto is None else req.history[:upto]
    last_turn = history[-1].turn_id if history else 0
    events = []
    for e in req.transaction_events:
        if not e.sender_account:
            continue
        at = e.available_at_turn or 1
        if at <= max(last_turn, 1):
            events.append({"available_at_turn": at, "sender_account": e.sender_account, "source": e.source})
    return {
        "history": [{"turn_id": m.turn_id, "speaker": SPEAKER_TO_TG[m.speaker], "text": m.text} for m in history],
        "transaction_events": events,
    }


MISSING_RULES = [
    ("tài khoản gửi", "sender_account",
     "Tiền được chuyển đến từ số tài khoản nào? (xem trong thông báo biến động số dư)", True),
    ("tài khoản được yêu cầu nhận lại", "refund_account",
     "Người liên hệ muốn nhận lại tiền vào tài khoản nào? Thông tin này lấy từ tin nhắn của họ.", False),
    ("danh tính", "contact_identity",
     "Người liên hệ là ai? Hãy xác minh qua tổng đài hoặc chi nhánh ngân hàng chính thức; hệ thống không tự xác minh.",
     False),
]


def _missing_items(texts: list[str]) -> list[MissingItem]:
    items = []
    for t in texts:
        low = t.lower()
        code, question, can = "other", t, False
        for needle, c, q, provide in MISSING_RULES:
            if needle in low:
                code, question, can = c, q, provide
                break
        items.append(MissingItem(code=code, text=t, question=question, can_provide=can))
    return items


def _convert(raw: dict[str, Any]) -> AnalyzeResponse:
    label, evidence_label = raw["label"], raw["evidence_label"]
    evidence = [
        EvidenceItem(
            turn_id=e["turn_id"], speaker=SPEAKER_TO_VI.get(e["speaker"], "Người liên hệ"), quote=e["quote"],
            signal=e["name"],
            severity=None if e["signal"] in NO_SEVERITY else "high" if e["signal"] in HIGH_SIGNALS else "medium",
        )
        for e in raw["evidence"]
    ]
    probs = raw.get("probabilities") or {}
    entries = [
        LedgerEntry(field=r["field"], label=FIELD_LABELS.get(r["field"], r["field"]),
                    value=None if r.get("value") is None else str(r["value"]),
                    source=r["source"], source_label=SOURCE_LABELS.get(r["source"], r["source"]),
                    turn=r.get("turn"), status=r["status"])
        for r in raw.get("ledger", [])
    ]
    return AnalyzeResponse(
        label=LABEL_TO_VI[label],
        reason=raw["reason"],
        evidence=evidence,
        account_comparison=COMPARISON_TO_VI.get(raw["account_comparison"], "Chưa rõ"),
        missing_information=raw["missing_information"],
        ledger=LedgerInfo(sender_account=raw.get("sender_account"), requested_return_account=raw.get("refund_account")),
        probabilities={LABEL_TO_VI[k]: round(float(v), 4) for k, v in probs.items()},
        evidence_label=LABEL_TO_VI[evidence_label],
        models_disagree=label != evidence_label,
        decision_source=raw.get("decision_source", "rules"),
        has_scores=bool(probs),
        ledger_entries=entries,
        missing_items=_missing_items(raw["missing_information"]),
        explanation_scope=raw.get("explanation_scope", ""),
    )


class ModelUnavailable(RuntimeError):
    pass


def _check_method(method: str) -> str:
    if method not in METHOD_INFO:
        raise ValueError(f"Phương pháp '{method}' không tồn tại. Dùng một trong: {', '.join(METHOD_INFO)}")
    if method in MODEL_METHODS and _bundle() is None:
        raise ModelUnavailable("Chưa có mô hình AI (models/turnguard.joblib). Chọn 'Từ khóa' hoặc "
                               "'Bộ kiểm tra bằng chứng', hoặc chạy python run_pipeline.py.")
    return method


def _predict(sample: dict, method: str) -> dict:
    try:
        return predict(sample, _bundle(), method)
    except ImportError as exc:  # ví dụ thiếu sentence-transformers/torch cho nhánh E5
        raise ModelUnavailable(f"Thiếu thư viện để chạy phương pháp '{method}': {exc}") from exc
    except Exception as exc:  # noqa: BLE001 - ví dụ mô hình lưu bằng scikit-learn khác phiên bản
        log.exception("Lỗi khi chạy phương pháp %s", method)
        raise ModelUnavailable(f"Phương pháp '{method}' lỗi khi chạy ({type(exc).__name__}: {exc}). "
                               "Thử phương pháp khác hoặc huấn luyện lại bằng python run_pipeline.py.") from exc


def analyze_conversation(req: AnalyzeRequest) -> AnalyzeResponse:
    method = _check_method(req.method)
    return _convert(_predict(_sample(req), method))


def analyze_trace(req: AnalyzeRequest) -> AnalyzeTraceResponse:
    method = _check_method(req.method)
    turns = [
        TracePoint(turn_id=m.turn_id, speaker=m.speaker,
                   analysis=_convert(_predict(_sample(req, i + 1), method)))
        for i, m in enumerate(req.history)
    ]
    first_high = next((t.turn_id for t in turns if t.analysis.label == "Rủi ro cao"), None)
    return AnalyzeTraceResponse(method=method, turns=turns, first_high_turn=first_high)
