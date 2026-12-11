# Bàn giao phần B — TurnGuard 0.4

Phần B bàn giao lõi AI và lớp suy luận local. Người C tích hợp vào web; người A giữ và đánh giá test độc lập. Dữ liệu và mô hình mặc định v0.2 được giữ làm đối chứng.

## Nội dung đã triển khai

- Hybrid bốn nhánh: lịch sử, các lượt gần nhất, E5 theo vai và 58 đặc trưng thời gian/bằng chứng. Bổ sung yêu cầu còn hiệu lực, yêu cầu rút lại và thứ tự xác minh.
- GRU CPU với frame 401 chiều, encoder E5 frozen; chạy ba seed 17/42/73 và các phương án trung bình xác suất. Chọn trên selection, không chọn theo test.
- Thư viện synthetic B riêng trong `reports/model_b/authored_development.jsonl`. Không ghi đè train/validation của A. Tất cả biến thể cùng template được giữ cùng partition; dữ liệu này chỉ dùng phát triển.
- Calibration nhiệt độ trên một phần validation riêng; nhận/từ chối và chọn ngưỡng trên policy. Xuất NLL/Brier/ECE, lỗi và bất đồng AI/bộ trích xuất.
- Sáu kiểm tra QA bắt buộc và các ca chẩn đoán bổ sung; chỉ bàn giao khi qua ca bắt buộc. Kiểm tra thứ tự, phủ định, lời dẫn, vai, tài khoản, thu hồi yêu cầu, không dấu và hội thoại dài.
- Ablation fit lại khi bỏ từng nhánh; đối chứng kiến trúc v0.2 fit trên cùng dữ liệu; bootstrap theo family và Wilson có ghi rõ giới hạn phụ thuộc dữ liệu.
- Service hỗ trợ batch/dedup/cache LRU có giới hạn, trả bản sao kết quả, khóa suy luận, xác thực input, kiểm tra SHA256 tùy chọn và xác suất đầu ra.
- Kiểm thử đơn vị và artifact thật; so sánh single/batch, nhiều luồng, sửa input và loại bỏ metadata tương lai. Kiểm thử Streamlit dùng bản sao train trong bộ nhớ, không mở corpus test để phát triển B.

## Chạy lại

Từ thư mục project, dùng môi trường đã cài dependencies:

```bash
.venv/bin/python scripts/run_model_b.py
```

Script sao lưu kết quả B cũ vào `reports/model_b_archive/`, rồi lần lượt huấn luyện, QA, chẩn đoán, benchmark, chạy toàn bộ test và sinh báo cáo. Nếu thất bại, alias bundle/manifest bàn giao trước đó được khôi phục. Script không chạy pipeline sinh lại dữ liệu, không thay `models/turnguard.joblib`, không đánh giá test giữ riêng.

Các thư mục model/report được tạo khi chạy, thường bị `.gitignore` loại. Khi bàn giao máy khác, chuyển bundle, manifest và đúng encoder theo manifest; không chỉ chuyển mã nguồn. Chỉ nạp file joblib có nguồn tin cậy.

## Tích hợp cho C

```python
import json
from pathlib import Path
from turnguard.model_b_service import ModelBService

manifest = json.loads(Path("models/turnguard_b_manifest.json").read_text())
service = ModelBService(expected_sha256=manifest["bundle"]["sha256"])
service.warmup()  # backend startup; tạo một lần mỗi tiến trình

result = service.predict({
    "history": [{"turn_id": 1, "speaker": "other",
                 "text": "Bạn gửi mã OTP cho tôi."}],
    "transaction_events": [],
})
print(result["label"], result["probabilities"])
```

Các phương thức khác: `predict_many(list)`, `status()`, `clear_cache()`. `status()` trả phiên bản/hash/ngưỡng và thống kê cache. Vai hợp lệ là `other`/`user`; lượt là số nguyên liên tiếp từ 1. Metadata cần `available_at_turn`, `sender_account`, `source`. Metadata tương lai bị loại; annotation không đi vào mô hình.

Giới hạn: batch 64, 256 lượt/hội thoại, 8.000 ký tự/tin và 120.000 ký tự/hội thoại. Vi phạm trả `ValueError`. Encoder chỉ mã hóa tối đa 256 token/tin; chưa có cơ chế chia đoạn cho tin rất dài. `label` là nhãn AI; `evidence_label` là đánh giá của bộ trích xuất riêng. Điểm mô hình chưa phải xác suất lừa đảo được kiểm định thực tế.

Alias `models/turnguard_b_v0_3.joblib` được giữ để code tích hợp cũ vẫn tìm thấy file. Phiên bản thật trong bundle/manifest là `0.4.0-b`.

## Nơi đọc kết quả

- `reports/model_b/TurnGuard_B_Ket_qua_va_ban_giao.docx`, `report.html`: báo cáo cho nhóm.
- `evaluation.json`, `results.csv`, `protocol.json`: chỉ số, phân chia family và cấu hình/hash.
- `qualification.json`: mọi ca QA, kỳ vọng, kết quả và lỗi còn lại.
- `seed_stability.json`, `ablations.json`, `same_data_control.json`: seed, phép bỏ nhánh và đối chứng cùng dữ liệu.
- `robustness.json`: chỉ số từng lớp/nhóm, khoảng mô tả và bất biến.
- `latency.json`: nạp bundle, dự đoán đầu, cache response, feature-warm và tin mới, độ dài 8/16/32/128. Benchmark chạy tuần tự trong các tiến trình riêng.
- `tests.log`, `tests.xml`, `test_run.json`, `run.json`: kiểm thử, mã nguồn được kiểm tra và lịch sử lần chạy.
- `selection_errors.jsonl`, `errors_and_disagreements.jsonl`: lỗi và bất đồng giữ nguyên để phân tích.

Không so điểm trên selection/policy với test cũ như cùng một phép đánh giá. Cả QA và dữ liệu B đã tham gia phát triển. Muốn kết luận tổng quát, vẫn cần test riêng do A gán nhãn/giữ kín và đánh giá bundle đã chốt. Điểm tốt trên synthetic chưa chứng minh khả năng ngăn thất thoát tiền ngoài thực tế.
