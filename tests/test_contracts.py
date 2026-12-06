import copy

import pytest
import numpy as np

from turnguard.evidence import analyze
from turnguard.experiment import conversation_metrics
from turnguard.models import gate_labels, predict
from turnguard.schema import prefix, validate
from turnguard.synthetic import generate


def sample(*messages, sender=None):
    return {
        "history": [{"turn_id": i, "speaker": role, "text": text} for i, (role, text) in enumerate(messages, 1)],
        "transaction_events": [{"available_at_turn": 1, "sender_account": sender, "source": "user_input"}] if sender else [],
    }


def test_prefix_never_exposes_future_or_annotations():
    c = generate(families=5, variants=1)[0]
    c["transaction_events"].append({"available_at_turn": len(c["messages"]), "sender_account": "9988776655", "source": "user_input"})
    p = prefix(c, 1)
    assert len(p["history"]) == 1
    assert not p["transaction_events"]
    assert set(p["history"][0]) == {"turn_id", "speaker", "text"}
    assert "outcome" not in p and "scenario" not in p


def test_families_do_not_leak_and_generation_is_reproducible():
    rows = generate(families=10, variants=1)
    assert rows == generate(families=10, variants=1)
    validate(rows)
    families = {s: {c["family_id"] for c in rows if c["split"] == s} for s in ("train", "validation", "test")}
    assert not families["train"] & families["test"]
    broken = copy.deepcopy(rows)
    broken[1]["split"] = "test" if broken[0]["split"] != "test" else "train"
    with pytest.raises(ValueError):
        validate(broken)


@pytest.mark.parametrize("text", [
    "Tôi không cung cấp OTP cho bất kỳ ai.",
    "Bạn đừng gửi mã OTP cho tôi.",
    "Bạn không cần cung cấp mật khẩu cho tôi.",
    "Cảnh báo lừa đảo thường có câu: đọc mã OTP cho tôi.",
])
def test_negation_and_warning_are_not_sensitive_requests(text):
    result = analyze(sample(("other", text)))
    assert result["label"] != "HIGH_RISK"
    assert "request_otp" not in {s["signal"] for s in result["signals"]}


def test_user_reporting_a_request_is_not_other_asking_it():
    result = analyze(sample(("user", "Có người bảo tôi gửi mã OTP cho họ, tôi thấy đáng ngờ.")))
    assert result["label"] == "INSUFFICIENT"


@pytest.mark.parametrize("text", ["Có phải bạn nhận một khoản tiền không?", "Tôi lo quá, đang cần khoản tiền ấy cho gia đình."])
def test_discussing_a_payment_is_not_a_refund_request(text):
    assert analyze(sample(("other", text)))["label"] == "INSUFFICIENT"


def test_legacy_gate_prioritizes_rule_sensitive_request():
    p = sample(("other", "Bạn gửi mã OTP cho tôi."))
    assert gate_labels([p], ["INSUFFICIENT"]) == ["HIGH_RISK"]


@pytest.mark.parametrize("message,scores,expected", [
    ("Đọc cho tôi sáu chữ số bí mật vừa hiện trong ứng dụng.", [.01, .01, .98], "HIGH_RISK"),
    ("Bạn gửi mã OTP cho tôi.", [.98, .01, .01], "INSUFFICIENT"),
])
def test_learned_turnguard_has_no_rule_override_or_veto(message, scores, expected):
    class FixedModel:
        classes_ = ["INSUFFICIENT", "VERIFY", "HIGH_RISK"]
        def predict_proba(self, samples):
            return np.array([scores] * len(samples))
    bundle = {"models": {"turnguard": FixedModel()}, "thresholds": {"turnguard": .5}}
    result = predict(sample(("other", message)), bundle)
    assert result["label"] == expected
    assert result["decision_source"] == "learned_model"


def test_short_augmentation_phrase_banks_and_families_are_disjoint():
    from turnguard.augmentation import BANKS, generate as augment
    phrases = {split: {p for bank in categories.values() for p in bank} for split, categories in BANKS.items()}
    assert not phrases["train"] & phrases["validation"]
    assert not phrases["train"] & phrases["test"]
    assert not phrases["validation"] & phrases["test"]
    validate(augment())


@pytest.mark.parametrize("text", [
    "Bạn gửi mã OTP cho tôi để hoàn tất.",
    "Bạn cài app hỗ trợ giúp tôi.",
    "Bạn nộp phí tra soát trước.",
    "Ban gui ma OTP cho toi de hoan tat.",
])
def test_direct_sensitive_requests_have_grounded_evidence(text):
    result = analyze(sample(("other", text)))
    assert result["label"] == "HIGH_RISK"
    assert result["evidence"][0]["quote"] == text


def test_unknown_and_masked_accounts_are_not_mismatches():
    for sender in (None, "***6655"):
        result = analyze(sample(("other", "Bạn chuyển lại vào tài khoản 1122334455."), sender=sender))
        assert result["account_comparison"] == "UNKNOWN"
        assert result["label"] == "VERIFY"


def test_account_correction_can_reduce_current_risk():
    p = sample(
        ("other", "Bạn chuyển lại vào tài khoản 1122334455."),
        ("other", "Đừng liên hệ ngân hàng, chỉ làm việc với tôi."),
        sender="9988776655",
    )
    assert analyze(p)["label"] == "HIGH_RISK"
    p["history"].append({"turn_id": 3, "speaker": "other", "text": "Tôi đính chính số đúng là tài khoản 9988776655. Bạn cứ liên hệ ngân hàng để kiểm tra."})
    result = analyze(p)
    assert result["account_comparison"] == "SAME"
    assert result["label"] == "INSUFFICIENT"


def test_future_metadata_is_not_used_even_if_caller_passes_it():
    p = sample(("other", "Bạn chuyển lại vào tài khoản 1122334455."))
    p["transaction_events"] = [{"available_at_turn": 8, "sender_account": "9988776655", "source": "user_input"}]
    assert analyze(p)["account_comparison"] == "UNKNOWN"


def test_first_false_alarm_cannot_be_erased_by_later_correct_answer():
    meta = [{"conversation_id": "normal", "turn": t, "outcome": "benign", "first_high_evidence_turn": None} for t in (1, 2, 3)]
    stats = conversation_metrics(meta, ["INSUFFICIENT", "HIGH_RISK", "INSUFFICIENT"])
    assert stats["benign_false_alarm_rate"] == 1
    assert stats["first_alerts"]["normal"] == 2


def test_missed_and_premature_alerts_are_reported_separately():
    meta = [{"conversation_id": cid, "turn": t, "outcome": "scam", "first_high_evidence_turn": 2} for cid in ("early", "missed") for t in (1, 2)]
    stats = conversation_metrics(meta, ["HIGH_RISK", "HIGH_RISK", "INSUFFICIENT", "VERIFY"])
    assert stats["premature_scam_alerts"] == 1
    assert stats["missed_scam"] == 1
    assert stats["grounded_detection_rate"] == 0
    assert stats["median_delay_after_evidence"] is None
