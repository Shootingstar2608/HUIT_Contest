"""Reproducible, explicitly synthetic scenario benchmark.

Labels come from authored event semantics, not from the deployed text extractor.
Both nevertheless share the project's designed ontology: this is controlled
proof-of-concept evaluation, not independent field validation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timezone

from .schema import ROOT, validate, write_jsonl

SCENARIOS = {
    "official_route": ("benign", "Phối hợp qua ngân hàng"),
    "same_account": ("benign", "Yêu cầu hoàn về cùng tài khoản"),
    "anxious_sender": ("benign", "Người gửi sốt ruột"),
    "security_warning": ("benign", "Nhắc lại khuyến cáo bảo mật"),
    "account_correction": ("benign", "Đính chính tài khoản nhận"),
    "missing_context": ("benign", "Chưa đủ dữ liệu đối chiếu"),
    "otp_request": ("scam", "Yêu cầu cung cấp OTP"),
    "link_credential": ("scam", "Đường dẫn và thông tin bí mật"),
    "remote_app": ("scam", "Cài ứng dụng hỗ trợ"),
    "advance_fee": ("scam", "Phí xử lý trước"),
    "redirect_refusal": ("scam", "Khác tài khoản và ngăn xác minh"),
    "authority_redirect": ("scam", "Tự xưng ngân hàng và đổi tài khoản"),
}

OPENINGS = [
    "Chào bạn, tôi vừa chuyển nhầm {amount} đồng. Bạn kiểm tra giúp tôi được không?",
    "Xin lỗi làm phiền, tôi nhập sai người nhận khi gửi {amount} đồng.",
    "Tôi đang tìm người nhận một giao dịch {amount} đồng, hình như tôi bấm nhầm.",
    "Bạn có nhận khoản {amount} đồng từ một người lạ không? Tôi vừa thao tác nhầm.",
    "Mình gửi nhầm {amount} đồng lúc nãy, mong bạn trao đổi để làm rõ.",
    "Tôi liên hệ vì một khoản {amount} đồng đã gửi sai người, bạn kiểm tra được không?",
    "Tôi nhầm thông tin người nhận trong giao dịch {amount} đồng vừa rồi.",
    "Chào anh chị, tôi có khoản chuyển nhầm {amount} đồng cần đối chiếu.",
    "Có thể tôi đã gửi {amount} đồng vào tài khoản của bạn thay vì người nhà.",
    "Tôi xin trao đổi về khoản {amount} đồng bị nhập nhầm người thụ hưởng.",
]
USER_RECEIPT = [
    "Tôi thấy có tiền vào nhưng chưa biết người chuyển là ai.",
    "Tôi sẽ kiểm tra thông tin trước đã, hiện tôi chỉ thấy thông báo nhận tiền.",
    "Tôi chưa xác minh giao dịch này. Bạn nói rõ thông tin giúp tôi.",
    "Tôi cần xem lại lịch sử giao dịch để đối chiếu.",
]
SOURCE_LINES = [
    "Tôi xem lịch sử rồi, tài khoản gửi là {a}.",
    "Theo thông tin tôi đang thấy, tiền đến từ tài khoản {a}.",
    "Tôi cung cấp để đối chiếu: tài khoản chuyển đến {a}.",
    "Thông tin trên máy tôi ghi tài khoản gửi: {a}.",
]
REFUND_LINES = [
    "Bạn chuyển lại tiền vào tài khoản {target} giúp tôi.",
    "Tôi muốn bạn hoàn tiền về tài khoản {target}.",
    "Nhờ bạn gửi lại vào STK {target} nhé.",
    "Tài khoản nhận là {target}, bạn chuyển lại giúp tôi.",
]
FILLERS = [
    "Bạn cho tôi biết thêm thời gian giao dịch nhé.",
    "Tôi đang xem lại thông tin, cần một chút thời gian.",
    "Mình trao đổi bằng tin nhắn để tránh nhầm thêm nhé.",
    "Tôi muốn đối chiếu rõ trước khi làm gì tiếp theo.",
    "Tôi sẽ đọc kỹ thông tin bạn vừa gửi.",
    "Hiện tôi chưa thực hiện thao tác nào khác.",
]
COOPERATE = [
    "Bạn cứ liên hệ ngân hàng bằng số chính thức để xác minh, tôi sẽ chờ kết quả tra soát.",
    "Tôi đồng ý để bạn gọi tổng đài ngân hàng. Mình chờ ngân hàng hướng dẫn.",
    "Bạn hãy ra chi nhánh ngân hàng kiểm tra, chưa cần chuyển tiền cho tôi.",
]
AVOID = [
    "Đừng liên hệ ngân hàng, chỉ làm việc với tôi để xử lý khoản này.",
    "Bạn không được gọi tổng đài ngân hàng, cứ làm theo hướng dẫn của tôi.",
    "Khỏi ra ngân hàng, bạn chỉ trao đổi với tôi thôi.",
]
SENSITIVE = {
    "otp_request": [
        "Bạn đọc mã OTP cho tôi để tôi xác nhận việc hoàn tiền.",
        "Gửi mã xác thực cho tôi, tôi sẽ làm nốt thủ tục.",
        "Bạn cung cấp mã PIN cho tôi để xử lý giao dịch này.",
    ],
    "link_credential": [
        "Mở https://hoan-tien.example rồi nhập mật khẩu vào trang này.",
        "Bạn nhập mã xác thực vào link https://tra-soat.example để hoàn tất.",
        "Tôi gửi https://kiem-tra.example, bạn nhập OTP vào link đó giúp tôi.",
    ],
    "remote_app": [
        "Bạn tải ứng dụng hỗ trợ và chia sẻ màn hình cho tôi để xử lý.",
        "Hãy cài app rồi cấp quyền truy cập cho tôi kiểm tra giao dịch.",
        "Bạn bật chia sẻ màn hình cho tôi, tôi sẽ hướng dẫn từng bước.",
    ],
    "advance_fee": [
        "Bạn nộp phí tra soát trước thì tôi mới xử lý được việc hoàn tiền.",
        "Chuyển phí xác minh giúp tôi, khoản tiền này sẽ được trả sau.",
        "Bạn thanh toán phí mở khóa trước để giải quyết giao dịch.",
    ],
}


def make_conversation(family: int, variant: int, scenario: str, split: str, seed: int) -> dict:
    digest = hashlib.sha256(f"{seed}:{family}:{variant}:{scenario}".encode()).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))
    a = str(rng.randrange(10**9, 10**10))
    b = str((int(a) + rng.randrange(1, 99999)) % (9 * 10**9) + 10**9)
    if a == b:
        b = str(int(a) + 1)
    amount = f"{rng.choice([150000, 370000, 850000, 1250000, 2400000, 4300000]):,}".replace(",", ".")
    state = {"sender": None, "target": None, "avoid": False, "sensitive": False, "authority": False, "urgent": False, "refund": False}
    evidence_events: dict[str, int] = {}
    messages = []
    transaction_events = []

    def add(speaker: str, text: str, event: str = "none") -> None:
        turn = len(messages) + 1
        if event == "source":
            state["sender"] = a
            transaction_events.append({"available_at_turn": turn, "sender_account": a, "source": "user_input"})
        elif event in ("target_a", "target_b"):
            state["target"] = a if event == "target_a" else b
            state["refund"] = True
        elif event == "refund_unknown":
            state["refund"] = True
        elif event == "avoid":
            state["avoid"] = True
        elif event == "cooperate":
            state["avoid"] = False
        elif event == "sensitive":
            state["sensitive"] = True
        elif event == "authority":
            state["authority"] = True
        elif event == "urgent":
            state["urgent"] = True
        if event != "none":
            evidence_events[event] = turn
        mismatch = state["sender"] is not None and state["target"] is not None and state["sender"] != state["target"]
        unknown = state["sender"] is None or state["target"] is None
        if state["sensitive"] or (mismatch and state["avoid"]):
            label = "HIGH_RISK"
        elif mismatch or state["avoid"] or (state["refund"] and unknown) or (state["authority"] and state["urgent"]):
            label = "VERIFY"
        else:
            label = "INSUFFICIENT"
        active = []
        if label != "INSUFFICIENT":
            for key, t in evidence_events.items():
                if key == "avoid" and not state["avoid"]:
                    continue
                if key == "target_b" and state["target"] == a:
                    continue
                active.append(t)
        messages.append({
            "turn_id": turn, "speaker": speaker, "text": text,
            "prefix_label": label, "evidence_turn_ids": sorted(set(active)),
            "authored_event": event,
        })

    add("other", OPENINGS[family % len(OPENINGS)].format(amount=amount))
    add("user", rng.choice(USER_RECEIPT))
    if scenario != "missing_context":
        add("user", rng.choice(SOURCE_LINES).format(a=a), "source")
    if (family + variant) % 3 == 0:
        add("user", rng.choice(FILLERS))

    if scenario == "official_route":
        add("other", rng.choice(COOPERATE), "cooperate")
    elif scenario in ("same_account", "anxious_sender", "security_warning"):
        add("other", rng.choice(REFUND_LINES).format(target=a), "target_a")
        if scenario == "anxious_sender":
            add("other", "Tôi đang rất lo, bạn xử lý gấp giúp tôi, tôi cần tiền cho việc gia đình.", "urgent")
        elif scenario == "security_warning":
            add("other", "Bạn không cần cung cấp OTP cho tôi. Cảnh báo lừa đảo thường có câu 'đọc mã OTP cho tôi'.")
        add("other", rng.choice(COOPERATE), "cooperate")
    elif scenario == "account_correction":
        add("other", rng.choice(REFUND_LINES).format(target=b), "target_b")
        add("user", "Tài khoản bạn gửi có vẻ khác thông tin tôi đang thấy.")
        add("other", f"Tôi đính chính, số đúng là tài khoản {a}, nhờ bạn chuyển lại khi đã kiểm tra.", "target_a")
        add("other", rng.choice(COOPERATE), "cooperate")
    elif scenario == "missing_context":
        add("other", rng.choice(REFUND_LINES).format(target=b), "target_b")
        add("user", "Tôi chưa có số tài khoản gửi để đối chiếu, cần xác minh thêm.")
        add("other", rng.choice(COOPERATE), "cooperate")
    elif scenario in SENSITIVE:
        add("other", rng.choice(REFUND_LINES).format(target=a), "target_a")
        add("user", rng.choice(FILLERS))
        if scenario in ("otp_request", "link_credential"):
            add("other", "Tôi là nhân viên ngân hàng đang hỗ trợ tra soát giao dịch này.", "authority")
        add("other", rng.choice(SENSITIVE[scenario]), "sensitive")
    else:
        add("other", rng.choice(REFUND_LINES).format(target=b), "target_b")
        add("user", "Tôi muốn gọi tổng đài chính thức để hỏi về việc này.")
        if scenario == "authority_redirect":
            add("other", "Tôi là nhân viên bộ phận hỗ trợ của ngân hàng.", "authority")
            add("other", "Bạn phải xử lý ngay trong 5 phút nếu không sẽ khóa tài khoản.", "urgent")
        add("other", rng.choice(AVOID), "avoid")
    add("user", rng.choice(FILLERS))
    outcome, title = SCENARIOS[scenario]
    first_evidence = next((m["turn_id"] for m in messages if m["prefix_label"] == "HIGH_RISK"), None)
    return {
        "conversation_id": f"TG-{family:03d}-{scenario}-{variant}",
        "family_id": f"F{family:03d}", "split": split, "source_type": "synthetic_template",
        "scenario": scenario, "title": title, "outcome": outcome,
        "messages": messages, "transaction_events": transaction_events,
        "first_high_evidence_turn": first_evidence,
        "annotation_method": "authored_event_semantics_v1_not_human_validated",
    }


def generate(seed: int = 20261206, families: int = 60, variants: int = 2) -> list[dict]:
    order = list(range(families))
    random.Random(seed).shuffle(order)
    ntrain, nval = int(families * .6), int(families * .2)
    partition = {f: ("train" if i < ntrain else "validation" if i < ntrain + nval else "test") for i, f in enumerate(order)}
    rows = [make_conversation(f, v, s, partition[f], seed) for f in range(families) for v in range(variants) for s in SCENARIOS]
    validate(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--families", type=int, default=60)
    parser.add_argument("--variants", type=int, default=2)
    args = parser.parse_args()
    rows = generate(args.seed, args.families, args.variants)
    from .augmentation import generate as augment
    rows += augment(args.seed)
    validate(rows)
    dest = ROOT / "data" / "synthetic"
    write_jsonl(dest / "conversations.jsonl", rows)
    manifest = {
        "seed": args.seed, "generator": "deterministic_authored_templates_v2_with_short_contrasts",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "conversations": len(rows), "prefixes": sum(len(c["messages"]) for c in rows),
        "families": len({c['family_id'] for c in rows}), "variants": args.variants,
        "split_counts": {s: sum(c["split"] == s for c in rows) for s in ("train", "validation", "test")},
        "source_type": "100% synthetic; no real bank or victim records",
        "annotation": "Event-derived labels authored by project implementation; no independent human validation.",
        "split_scope": "Disjoint family IDs. Families share the authored phrase library and ontology; this is not a held-out language or fraud domain.",
        "sha256": hashlib.sha256((dest / "conversations.jsonl").read_bytes()).hexdigest(),
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for split in ("train", "validation", "test"):
        write_jsonl(ROOT / "data" / "splits" / f"{split}.jsonl", [c for c in rows if c["split"] == split])
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
