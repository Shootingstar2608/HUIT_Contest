"""Grounded signal extraction; annotation event codes are never used here.

This is a deliberately inspectable prototype with manually authored patterns.
It detects statements, not identities, bank balances, or criminal intent.
"""
from __future__ import annotations

import re
import unicodedata

SIGNAL_NAMES = {
    "authority_claim": "Tự xưng có thẩm quyền",
    "urgency": "Thúc ép hoặc đe dọa",
    "avoid_verification": "Ngăn xác minh độc lập",
    "request_otp": "Yêu cầu cung cấp mã bí mật",
    "request_install": "Yêu cầu cài ứng dụng / chia sẻ màn hình",
    "request_fee": "Yêu cầu trả phí trước",
    "external_link": "Gửi đường dẫn bên ngoài",
    "refund_request": "Yêu cầu hoàn tiền",
    "cooperation": "Đồng ý xác minh độc lập",
}

# Expressions describe requested actions, not just topical keywords.
PATTERNS = {
    "authority_claim": [r"(?:toi|anh|chi|em|ben toi|minh) (?:la|thuoc|tu) (?:nhan vien|bo phan|phong|ngan hang)", r"(?:nhan vien|bo phan) (?:ngan hang|ho tro|tra soat) (?:day|lien he)"],
    "urgency": [r"(?:trong|con) \d+ phut", r"(?:lam|chuyen|xu ly|hoan tien).{0,18}(?:ngay|gap)", r"(?:khoa|phong toa) tai khoan", r"(?:bao|trinh bao) cong an", r"khong duoc cham tre"],
    "avoid_verification": [r"(?:dung|khong duoc|khoi|khong can|tuyet doi khong) (?:tu |goi |ra |den |lien he |hoi |bao )*(?:ngan hang|tong dai|chi nhanh)", r"chi (?:lam viec|trao doi) voi (?:toi|anh|chi|em)", r"giu kin.{0,25}(?:ngan hang|gia dinh)"],
    "request_otp": [r"(?:doc|gui|dua|cung cap|cho|nhan|nhap).{0,35}(?:otp|ma xac thuc|mat khau|ma pin)", r"(?:otp|ma xac thuc|mat khau|ma pin).{0,25}(?:cho toi|cho anh|cho chi|cho em|vao link|vao trang)"],
    "request_install": [r"(?:cai|tai|bat|mo).{0,25}(?:ung dung|app|chia se man hinh|dieu khien tu xa)", r"(?:chia se man hinh|cap quyen truy cap).{0,20}(?:cho toi|cho anh|cho chi|cho em)"],
    "request_fee": [r"(?:dong|nop|chuyen|tra|thanh toan).{0,35}(?:phi xu ly|phi tra soat|phi hoan tien|phi xac minh|phi mo khoa|phi dich vu)", r"(?:phi xu ly|phi tra soat|phi hoan tien|phi xac minh|phi mo khoa).{0,20}(?:truoc|ngay)"],
    "external_link": [r"https?://[^\s]+"],
    "refund_request": [r"\b(?:chuyen|hoan|gui|tra)\b.{0,15}\b(?:lai|tien|vao tai khoan|ve tai khoan)\b", r"(?:stk|tai khoan) (?:nhan|hoan|tra)"],
    "cooperation": [r"(?:cu|hay|nen|dong y|de).{0,20}(?:lien he|goi|ra|den|xac minh).{0,20}(?:ngan hang|tong dai|chi nhanh)", r"(?:cho|doi|theo) (?:ngan hang|ket qua tra soat)", r"khong can chuyen (?:lai|tien)", r"khong can (?:cung cap|gui|doc).{0,15}(?:otp|mat khau)"],
}


def normalize(text: str) -> str:
    text = text.lower().replace("đ", "d")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text).strip()


def complete_account(value: str | None) -> str | None:
    if value is None:
        return None
    # Masked / partial account numbers cannot support equality or inequality.
    value = str(value).strip()
    return value if re.fullmatch(r"\d{8,18}", value) else None


def negated_request(sentence: str, start: int) -> bool:
    before = sentence[max(0, start - 70):start]
    immediate = re.search(r"(?:khong|dung|chang|chua|khong can|khong duoc)\s*$", before)
    # Reverse patterns can start at 'OTP' after the already-negated verb.
    earlier_verb = re.search(r"(?:khong can|khong duoc|khong|dung|chang|chua)\s+(?:doc|gui|dua|cung cap|cho|nhap|cai|tai|bat|mo|nop|chuyen|tra|thanh toan)\b[^,;]{0,40}$", before)
    return bool(immediate or earlier_verb)


def analyze(sample: dict) -> dict:
    history = sample.get("history", [])
    signals: dict[str, dict] = {}
    ledger = []
    sender = None
    target = None
    target_turn = None
    sender_turn = None
    nturn = history[-1]["turn_id"] if history else 0
    events = sorted(
        [e for e in sample.get("transaction_events", []) if e["available_at_turn"] <= nturn],
        key=lambda e: e["available_at_turn"],
    )
    for event in events:
        sender = complete_account(event.get("sender_account"))
        sender_turn = event["available_at_turn"]
        ledger.append({"field": "sender_account", "value": event.get("sender_account"), "source": event.get("source", "user_input"), "turn": sender_turn, "status": "Người dùng cung cấp; chưa xác minh với ngân hàng"})

    for m in history:
        text = m["text"]
        normalized = normalize(text)
        if m["speaker"] == "user":
            # This parses a user report only, never a bank-side verification.
            match = re.search(r"(?:tai khoan gui|tai khoan chuyen den|stk gui|tien den tu tai khoan)\s*(?:la|:)??\s*(\d{8,18})(?!\d)", normalized)
            if match and (sender_turn is None or m["turn_id"] >= sender_turn):
                sender = match.group(1)
                sender_turn = m["turn_id"]
                ledger.append({"field": "sender_account", "value": sender, "source": "user_message", "turn": sender_turn, "status": "Người dùng cung cấp; chưa xác minh với ngân hàng"})
            continue

        # A quoted warning/report must not become a request by the interlocutor.
        reported = bool(re.search(r"(?:canh bao|vi du|tin nhan lua dao|ho bao toi|duoc dan rang|dung tin cau)", normalized))
        for code, patterns in PATTERNS.items():
            if reported and code in ("request_otp", "request_install", "request_fee", "avoid_verification"):
                continue
            for sentence in re.split(r"[.!?;\n]+", normalized):
                for pattern in patterns:
                    match = re.search(pattern, sentence)
                    if not match:
                        continue
                    if code in ("request_otp", "request_install", "request_fee", "refund_request") and negated_request(sentence, match.start()):
                        continue
                    signals[code] = {"signal": code, "name": SIGNAL_NAMES[code], "turn_id": m["turn_id"], "quote": text, "speaker": "other"}
                    break
                if code in signals and signals[code]["turn_id"] == m["turn_id"]:
                    break

        if not reported:
            match = re.search(r"(?:tai khoan|stk)\s*(?:nhan|hoan|tra)?\s*(?:la|:)?\s*(\d{8,18})(?!\d)", normalized)
            if match and ("refund_request" in signals or re.search(r"(?:dinh chinh|nham so|so dung|sua lai)", normalized)):
                target = match.group(1)
                target_turn = m["turn_id"]
                ledger.append({"field": "refund_account", "value": target, "source": "other_message", "turn": target_turn, "status": "Tài khoản đối phương yêu cầu"})

        if re.search(r"(?:dong y|cu|hay|de).{0,25}(?:lien he|goi|ra|den).{0,20}(?:ngan hang|tong dai)", normalized):
            # Explicit cooperation can retract a previous refusal to verify.
            signals.pop("avoid_verification", None)

    comparison = "UNKNOWN" if sender is None or target is None else ("SAME" if sender == target else "DIFFERENT")
    strong = [k for k in ("request_otp", "request_install", "request_fee") if k in signals]
    if "avoid_verification" in signals and comparison == "DIFFERENT":
        strong.append("avoid_verification")
    if strong:
        label = "HIGH_RISK"
        selected = strong
        reason = "Có yêu cầu thao tác nhạy cảm hoặc tổ hợp dấu hiệu cần cảnh báo."
    elif comparison == "DIFFERENT" or "avoid_verification" in signals or (
        "refund_request" in signals and comparison == "UNKNOWN"
    ) or ("authority_claim" in signals and "urgency" in signals):
        label = "VERIFY"
        selected = [k for k in ("refund_request", "avoid_verification", "authority_claim", "urgency") if k in signals]
        reason = "Có thông tin chưa rõ hoặc cần đối chiếu trước khi thực hiện yêu cầu."
    else:
        label = "INSUFFICIENT"
        selected = []
        reason = "Chưa tìm thấy bằng chứng đủ mạnh theo bộ tín hiệu hiện có; không đồng nghĩa an toàn."

    evidence = [signals[k] for k in selected]
    if comparison == "DIFFERENT":
        for m in history:
            if m["turn_id"] in (sender_turn, target_turn) and not any(e["turn_id"] == m["turn_id"] for e in evidence):
                evidence.append({"signal": "account_comparison", "name": "Thông tin tài khoản cần đối chiếu", "turn_id": m["turn_id"], "quote": m["text"], "speaker": m["speaker"]})
    missing = []
    if sender is None:
        missing.append("Chưa có số tài khoản gửi đầy đủ do người dùng cung cấp.")
    if "refund_request" in signals and target is None:
        missing.append("Chưa xác định được tài khoản được yêu cầu nhận lại tiền.")
    if "authority_claim" in signals:
        missing.append("Danh tính và vai trò người liên hệ chưa được xác minh độc lập.")
    return {
        "label": label, "reason": reason, "signals": list(signals.values()),
        "evidence": sorted(evidence, key=lambda e: e["turn_id"]),
        "ledger": ledger, "sender_account": sender, "refund_account": target,
        "account_comparison": comparison, "missing_information": missing,
        "note": "Nguyên mẫu nghiên cứu; không xác minh ngân hàng hoặc kết luận danh tính.",
    }


def numeric_features(sample: dict) -> dict[str, float]:
    result = analyze(sample)
    flags = {s["signal"] for s in result["signals"]}
    return {
        **{f"signal_{s}": float(s in flags) for s in SIGNAL_NAMES},
        **{f"accounts_{v.lower()}": float(result["account_comparison"] == v) for v in ("UNKNOWN", "SAME", "DIFFERENT")},
        "has_sender": float(result["sender_account"] is not None),
        "has_target": float(result["refund_account"] is not None),
    }
