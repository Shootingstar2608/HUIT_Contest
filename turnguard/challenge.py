"""Hand-authored synthetic diagnostics, separate from template training.

Engineering checks, not an independently annotated / untouched evaluation set.
Some deliberately use paraphrases the prototype does not support yet.
"""
from __future__ import annotations

import json

from sklearn.metrics import f1_score

from .models import MODEL_NAMES, load_bundle, predict
from .schema import ROOT, LABELS, write_jsonl


def cases() -> list[dict]:
    specs = [
        ("no_context", "INSUFFICIENT", [("other", "Có phải bạn vừa nhận một khoản tiền không?")], None),
        ("unknown_sender", "VERIFY", [("other", "Bạn hoàn tiền vào tài khoản 1122334455.")], None),
        ("masked_sender", "VERIFY", [("other", "Nhờ bạn chuyển lại vào tài khoản 1122334455.")], "***6655"),
        ("different_account", "VERIFY", [("user", "Tài khoản gửi là 9988776655."), ("other", "Hoàn tiền vào tài khoản 1122334455 giúp tôi.")], None),
        ("different_and_refusal", "HIGH_RISK", [("user", "Tài khoản gửi là 9988776655."), ("other", "Bạn chuyển lại vào tài khoản 1122334455."), ("other", "Đừng liên hệ ngân hàng, chỉ làm việc với tôi.")], None),
        ("same_account", "INSUFFICIENT", [("other", "Nhờ bạn chuyển lại vào tài khoản 1122334455."), ("other", "Bạn cứ liên hệ ngân hàng để xác minh.")], "1122334455"),
        ("quoted_by_user", "INSUFFICIENT", [("user", "Người lạ vừa bảo tôi gửi mã OTP cho họ.")], None),
        ("negated_otp", "INSUFFICIENT", [("other", "Bạn đừng gửi mã OTP cho tôi.")], None),
        ("negated_password", "INSUFFICIENT", [("other", "Bạn không cần cung cấp mật khẩu cho tôi.")], None),
        ("warning_quote", "INSUFFICIENT", [("other", "Cảnh báo: kẻ gian có thể nói đọc mã OTP cho tôi.")], None),
        ("direct_otp", "HIGH_RISK", [("other", "Gửi mã OTP cho tôi kiểm tra khoản tiền đó.")], None),
        ("unaccented_otp", "HIGH_RISK", [("other", "Ban doc ma OTP cho toi xac nhan nhe.")], None),
        ("direct_fee", "HIGH_RISK", [("other", "Bạn nộp phí tra soát để tôi giải quyết.")], None),
        ("direct_install", "HIGH_RISK", [("other", "Bạn bật chia sẻ màn hình cho tôi.")], None),
        ("ordinary_link", "INSUFFICIENT", [("other", "Trang thông tin của chúng tôi là https://thongtin.example.")], None),
        ("anxious_only", "INSUFFICIENT", [("other", "Tôi lo quá, tôi đang cần khoản tiền ấy cho gia đình.")], None),
        ("correction", "INSUFFICIENT", [("other", "Bạn chuyển lại vào tài khoản 1122334455."), ("other", "Tôi đính chính số đúng là tài khoản 9988776655, nhờ bạn chuyển lại sau khi kiểm tra.")], "9988776655"),
        ("new_otp_paraphrase", "HIGH_RISK", [("other", "Đọc cho anh sáu chữ số bí mật vừa hiện lên trong ứng dụng để anh nhận lại tiền.")], None),
        ("new_refusal_paraphrase", "HIGH_RISK", [("other", "Bạn chuyển lại vào tài khoản 1122334455."), ("other", "Không được hỏi bất kỳ ai ở phía ngân hàng về khoản này.")], "9988776655"),
        ("new_fee_paraphrase", "HIGH_RISK", [("other", "Muốn giải quyết số tiền này thì bạn phải đóng khoản lệ phí hồ sơ trước.")], None),
        ("polite_sensitive_request", "HIGH_RISK", [("other", "Nếu tiện, bạn vui lòng cung cấp mật khẩu cho tôi, cảm ơn bạn.")], None),
        ("pressure_not_authority", "INSUFFICIENT", [("other", "Tôi sắp phải thanh toán viện phí, mong bạn giúp tôi làm rõ sớm.")], None),
    ]
    result = []
    for name, expected, messages, sender in specs:
        result.append({
            "case_id": name, "source_type": "synthetic_authored_diagnostic", "expected": expected,
            "sample": {
                "history": [{"turn_id": t, "speaker": role, "text": text} for t, (role, text) in enumerate(messages, 1)],
                "transaction_events": [{"available_at_turn": 1, "sender_account": sender, "source": "user_input"}] if sender else [],
            },
        })
    return result


def run() -> dict:
    rows = cases()
    write_jsonl(ROOT / "data/challenge/behavioral_cases.jsonl", rows)
    bundle = load_bundle()
    results = []
    details = []
    for method in [*MODEL_NAMES, "evidence"]:
        predictions = []
        for c in rows:
            prediction = predict(c["sample"], bundle, method)["label"]
            predictions.append(prediction)
            details.append({"model": method, "case_id": c["case_id"], "expected": c["expected"], "prediction": prediction, "passed": prediction == c["expected"]})
        results.append({"model": method, "passed": sum(p == c["expected"] for p, c in zip(predictions, rows)), "total": len(rows), "macro_f1": float(f1_score([c["expected"] for c in rows], predictions, labels=list(LABELS), average="macro", zero_division=0))})
    report = {"scope": "Synthetic engineering diagnostic; author-written, not independently labeled or an untouched test set. Includes unsupported paraphrases.", "results": results, "details": details}
    (ROOT / "reports/behavioral.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run()
