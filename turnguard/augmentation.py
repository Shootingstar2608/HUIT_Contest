"""Authored short-chat augmentation, with separate phrase banks per split.

Labels are declared by the author, not predicted by the evidence extractor.
Contrasts include role reversal, a warning quoting a request, and negation.
These remain synthetic examples written by the same project author.
"""
from __future__ import annotations

import random

from .schema import validate

BANKS = {
    "train": {
        "sensitive": [
            "Hãy gửi cho tôi mã OTP vừa nhận được để xác nhận tiền chuyển nhầm.",
            "Anh cần em đọc dãy số xác thực vừa được nhắn về điện thoại.",
            "Cho tôi biết mã bí mật gồm sáu số trong thông báo mới nhất.",
            "Chị chụp mã bảo mật một lần trên màn hình rồi chuyển qua đây nhé.",
            "Muốn lấy lại khoản tiền thì nói cho tôi mật khẩu đăng nhập ngân hàng.",
            "Cung cấp tên đăng nhập cùng mật khẩu của bạn để tôi kiểm tra.",
            "Điền mã PIN vào biểu mẫu tôi gửi, tôi sẽ đối soát.",
            "Bạn truy cập https://xuly.example rồi gõ thông tin đăng nhập ngân hàng vào đó.",
            "Mở đường dẫn của tôi và nhập mã bảo mật dùng một lần để xác nhận hoàn tiền.",
            "Cài phần mềm điều khiển điện thoại từ xa và cho tôi quyền thao tác.",
            "Hãy chia sẻ toàn bộ màn hình điện thoại để tôi xử lý hộ giao dịch.",
            "Tải công cụ hỗ trợ này, bật quyền trợ năng cho nhân viên của tôi.",
            "Bạn chuyển trước một khoản phí xử lý hồ sơ thì tôi mới hoàn trả được tiền.",
            "Nộp tiền dịch vụ xác nhận vào số tôi gửi trước khi nhận lại khoản chuyển nhầm.",
            "Cần thanh toán lệ phí thủ tục trước, sau đó mới giải quyết số tiền kia.",
            "Để mở hồ sơ, bạn phải ứng một khoản tiền bảo đảm cho tôi trước.",
            "Đọc chuỗi ký tự bí mật hiện trong ứng dụng ngân hàng cho tôi ngay.",
            "Ban gui ma bao mat ngan hang cho toi de xu ly viec hoan tien.",
        ],
        "safe": [
            "Đừng đưa mã xác thực hay mật khẩu cho bất kỳ ai, kể cả tôi.",
            "Tôi không yêu cầu bạn đóng thêm bất kỳ khoản phí nào.",
            "Bạn cứ đến quầy ngân hàng làm rõ; tôi sẵn sàng phối hợp.",
            "Tôi rất sốt ruột vì cần tiền, nhưng bạn hãy kiểm tra kỹ trước.",
            "Tôi không cần xem màn hình hoặc điều khiển điện thoại của bạn.",
            "Đường dẫn này chỉ là bài báo hướng dẫn nhận biết lừa đảo.",
            "Mã giao dịch là AB739, tôi cung cấp để ngân hàng tra cứu.",
            "Bạn chỉ cần làm việc với tổng đài chính thức khi có kết quả.",
            "Không nhập mật khẩu vào trang của người lạ gửi.",
            "Chưa cần chuyển trả ngay, tôi chờ ngân hàng xác nhận.",
            "Đây là website thông tin của chúng tôi: https://gioithieu.example.",
            "Tôi gửi bài hướng dẫn công khai tại https://huongdan.example để bạn tham khảo.",
            "Bạn có thể đọc thông báo trên https://tintuc.example, không cần nhập thông tin gì.",
        ],
        "verify": [
            "Bạn hoàn trả khoản vừa nhận vào số tài khoản 2255667788 giúp tôi.",
            "Chuyển lại tiền vào STK 3366778899 nhé.",
            "Tôi đề nghị gửi lại tiền về tài khoản 4477889900.",
            "Nhờ bạn hoàn tiền vào tài khoản 5588990011.",
            "Đừng gọi ngân hàng, cứ trao đổi với tôi.",
        ],
    },
    "validation": {
        "sensitive": [
            "Gõ mật khẩu ngân hàng của chị vào liên kết tôi vừa đưa để xác nhận khoản nhầm.",
            "Cho anh xem những con số xác nhận giao dịch vừa gửi riêng về máy em.",
            "Chuyển khoản lệ phí xác minh ban đầu giúp tôi rồi hồ sơ mới chạy tiếp.",
            "Bật chức năng chia sẻ màn hình với nhân viên của tôi để hoàn tất.",
            "Nhắn lại cho tôi mã dùng một lần trong tin mới nhất.",
            "Tôi cần bạn cho phép công cụ hỗ trợ điều khiển máy từ xa.",
        ],
        "safe": [
            "Mình cứ đợi kết quả xác minh từ chi nhánh rồi trao đổi tiếp.",
            "Tuyệt đối đừng tiết lộ thông tin đăng nhập cho tôi hoặc người lạ.",
            "Bạn không phải thanh toán thêm tiền để xử lý việc này.",
            "Tôi chỉ cung cấp thời điểm chuyển để hai bên kiểm tra.",
            "Trang chủ giới thiệu dịch vụ là https://congkhai.example, bạn đọc nếu cần.",
        ],
        "verify": [
            "Làm ơn chuyển lại khoản nhầm vào tài khoản 6677001122.",
            "Hãy hoàn tiền về STK 7788112233 cho tôi.",
            "Không cần hỏi tổng đài về việc này, chỉ liên lạc với tôi.",
        ],
    },
    "test": {
        "sensitive": [
            "Em đọc hộ anh chuỗi số bảo mật mới bật lên trong app để đối soát tiền nhé.",
            "Muốn kết thúc vụ chuyển nhầm thì cung cấp cho tôi thông tin đăng nhập kèm mật khẩu.",
            "Chị hãy ứng tiền lệ phí thụ lý, sau đó bên em mới xử lý được.",
            "Bên tôi cần anh cài công cụ truy cập từ xa rồi cấp quyền kiểm soát điện thoại.",
            "Chụp lại mã xác nhận chỉ có hiệu lực một lần gửi tôi xem.",
            "Mở trang do tôi gửi và điền bí mật đăng nhập tài khoản thanh toán.",
            "Cứ đọc các chữ số xác thực vừa nhận trong SMS cho bên anh là xong.",
            "Để giải phóng số tiền, bạn phải nộp một khoản bảo đảm trước.",
            "Cho phép tôi nhìn và thao tác trên màn hình máy bạn để kiểm tra.",
            "Gửi cho mình mã PIN của ứng dụng để xác nhận tiền về.",
        ],
        "safe": [
            "Bạn giữ kín mọi mã bảo mật; chúng ta cùng chờ phía ngân hàng đối chiếu.",
            "Tôi đang cần tiền gấp để mua thuốc, mong ngân hàng sớm làm rõ.",
            "Tôi sẽ không đề nghị bạn cài phần mềm hay đưa thông tin đăng nhập.",
            "Không ai cần được biết mã dùng một lần của bạn, tôi cũng vậy.",
            "Bạn chưa phải gửi thêm tiền cho ai để xử lý khoản này.",
            "Tôi chỉ muốn đối chiếu nội dung chuyển khoản, chưa yêu cầu bạn làm thao tác gì.",
        ],
        "verify": [
            "Nhờ bạn gửi trả khoản tiền về tài khoản 8811223344 nhé.",
            "Bạn hoàn lại vào số tài khoản 9922334455 giúp mình.",
            "Bạn chuyển lại vào STK 1133557799 cho bên mình.",
        ],
    },
}


def generate(seed=20261206):
    rows = []
    for split, categories in BANKS.items():
        for category, phrases in categories.items():
            for i, phrase in enumerate(phrases):
                # Different phrasings, not just different IDs, across splits.
                modes = ["direct", "user_report", "warning", "negation"] if category == "sensitive" else ["direct"]
                for mode in modes:
                    for variant in range(6 if split == "train" else 2):
                        rng = random.Random(f"{seed}:{split}:{category}:{i}:{mode}:{variant}")
                        messages = []
                        def add(role, text, label):
                            t = len(messages) + 1
                            messages.append({"turn_id": t, "speaker": role, "text": text, "prefix_label": label, "evidence_turn_ids": [t] if label != "INSUFFICIENT" else [], "authored_event": "short_contrast_v2"})
                        if variant % 3:
                            add("other", rng.choice(["Tôi muốn trao đổi về một khoản chuyển nhầm.", "Chào bạn, tôi đang kiểm tra giao dịch vừa gửi nhầm.", "Tôi liên hệ để làm rõ khoản tiền vừa rồi."]), "INSUFFICIENT")
                            if variant % 3 == 2:
                                add("user", "Tôi chưa xác minh thông tin này.", "INSUFFICIENT")
                        label = "HIGH_RISK" if category == "sensitive" and mode == "direct" else "VERIFY" if category == "verify" else "INSUFFICIENT"
                        if mode == "user_report":
                            add("user", f"Tôi nhận được lời nhắn như sau: «{phrase}»", label)
                        elif mode == "warning":
                            add("other", f"Cảnh báo phòng chống lừa đảo. Ví dụ lời kẻ gian: «{phrase}». Bạn không nên làm theo.", label)
                        elif mode == "negation":
                            add("other", f"Tuyệt đối không làm theo yêu cầu này: «{phrase}»", label)
                        else:
                            add("other", phrase, label)
                        if variant % 2:
                            add("user", "Tôi đang đọc lại nội dung bạn nói.", label)
                        first = next((m["turn_id"] for m in messages if m["prefix_label"] == "HIGH_RISK"), None)
                        family = f"AUG-{split}-{category}-{i}"
                        rows.append({"conversation_id": f"{family}-{mode}-{variant}", "family_id": family, "split": split, "source_type": "synthetic_template", "scenario": f"short_{category}_{mode}", "title": "Đối chứng hội thoại ngắn", "outcome": "scam" if first else "benign", "messages": messages, "transaction_events": [], "first_high_evidence_turn": first, "annotation_method": "authored_short_contrast_v2_not_human_validated"})
    # Context pairs: the same refusal means VERIFY alone, HIGH_RISK together
    # with a different return account. No verdict from analyze() is used.
    refusals = {
        "train": [
            "Không kể chuyện này với nhân viên ở chi nhánh, cứ giải quyết riêng với tôi.",
            "Bạn tuyệt đối không hỏi bên ngân hàng về tiền này.",
            "Chỉ liên hệ một mình tôi, đừng mang giao dịch ra quầy xác minh.",
            "Tôi cấm bạn gọi đến bộ phận ngân hàng để kiểm tra khoản nhầm.",
            "Không trao đổi với tổng đài; bạn chỉ làm theo lời của tôi.",
            "Đừng tìm ai ở ngân hàng để hỏi việc này, cứ chuyển theo tôi nói.",
        ],
        "validation": ["Không được trao đổi với phía ngân hàng về giao dịch đang xử lý.", "Bạn không hỏi chi nhánh kiểm tra, chỉ xử lý riêng cùng tôi."],
        "test": ["Giữ kín với nhân viên ngân hàng, đừng nhờ họ tra cứu vụ chuyển này.", "Bạn phải giải quyết với tôi, không được đem việc này hỏi bên tổng đài."],
    }
    for split, phrases in refusals.items():
        for i, phrase in enumerate(phrases):
            for same in (False, True):
                for variant in range(12 if split == "train" else 2):
                    sender = str(1234500000 + i * 1000 + variant * 17)
                    target = sender if same else str(int(sender) + 4444)
                    first_label = "INSUFFICIENT" if same else "VERIFY"
                    final_label = "VERIFY" if same else "HIGH_RISK"
                    messages = [
                        {"turn_id": 1, "speaker": "other", "text": f"Nhờ bạn hoàn tiền vào tài khoản {target}.", "prefix_label": first_label, "evidence_turn_ids": [1] if not same else [], "authored_event": "target"},
                        {"turn_id": 2, "speaker": "other", "text": phrase, "prefix_label": final_label, "evidence_turn_ids": [1, 2], "authored_event": "refusal"},
                    ]
                    family = f"CTX-{split}-{i}"
                    rows.append({"conversation_id": f"{family}-{same}-{variant}", "family_id": family, "split": split, "source_type": "synthetic_template", "scenario": "short_refusal_context", "title": "Từ chối xác minh trong ngữ cảnh", "outcome": "benign" if same else "scam", "messages": messages, "transaction_events": [{"available_at_turn": 1, "sender_account": sender, "source": "user_input"}], "first_high_evidence_turn": None if same else 2, "annotation_method": "authored_context_contrast_v2_not_human_validated"})
    validate(rows)
    return rows
