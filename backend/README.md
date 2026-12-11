# TurnGuard API (FastAPI)

Lớp web bọc package `turnguard/` ở thư mục gốc (không sửa `turnguard/`). Chạy cục bộ, lưu SQLite.
Khi `frontend/dist` đã build, API phục vụ luôn giao diện trên cùng cổng.

```bash
bash run_web.sh          # chạy web ở http://127.0.0.1:8000
bash run_web.sh dev      # Vite :5173 + API tự reload :8000
bash run_web.sh test     # kiểm thử backend
```

Tài liệu API tương tác: http://127.0.0.1:8000/docs

## Workspace (phiên lưu trữ, revision, tác vụ nền)

| Endpoint | Chức năng |
| --- | --- |
| `GET/POST /api/conversations` (`?q=`) | Liệt kê/tìm theo tên, tạo phiên (có thể kèm `messages`) |
| `GET/PATCH/DELETE /api/conversations/{id}` | Mở, đổi tên, xoá (xoá kèm tin, thông tin, kết quả) |
| `POST /api/conversations/{id}/messages` (`?position=`) | Thêm tin (chèn được vào giữa) |
| `POST /api/conversations/{id}/messages/bulk` | Dán nhiều lượt (`mode`: `replace`/`append`) |
| `PATCH/DELETE /api/conversations/{id}/messages/{mid}` | Sửa nội dung/vai, xoá (đánh số lại lượt) |
| `POST /api/conversations/{id}/facts`, `DELETE …/facts/{fid}` | Tài khoản gửi + lượt khả dụng, nguồn `user_input` |
| `POST /api/conversations/{id}/analyses` | Yêu cầu phân tích revision hiện tại → mã tác vụ (202) |
| `GET /api/analyses/{aid}`, `GET /api/analyses/{aid}/input` | Trạng thái + kết quả; ảnh chụp đầu vào đã dùng |
| `GET /api/conversations/{id}/export` | Xuất JSON (phiên, tin, thông tin, mọi lần phân tích + snapshot) |
| `GET /api/health`, `GET /api/model/status` | Dịch vụ, mô hình (mã phiên bản), encoder, hàng đợi, lưu trữ |

- **Revision**: mọi thay đổi tin/thông tin tăng `revision` trong cùng transaction. Kết quả gắn với revision,
  phương pháp và `model_version` (tên tệp mô hình + mã băm + ngưỡng, hoặc "luật").
- **Tác vụ**: `queued → running → succeeded | failed`; `superseded` nếu hội thoại đã sang revision mới
  (kết quả cũ không ghi đè kết quả mới). Bấm nhiều lần cho cùng revision trả lại đúng tác vụ đang chờ.
  Hàng đợi 1 worker, tối đa `TURNGUARD_MAX_QUEUE` (20) tác vụ chờ; khởi động lại thì tác vụ dở được đánh dấu lỗi.
- **Lỗi** trả `{"detail": {"code", "message", "field"}}`, ví dụ `invalid_input`, `invalid_account`,
  `empty_conversation`, `too_many_messages`, `invalid_method`, `model_unavailable`, `queue_full`, `not_found`.
- **Thiếu mô hình**: chỉ còn phương pháp luật; kết quả ghi rõ `decision_source: rules`, không mang tên TurnGuard.
- **Dữ liệu**: `webdata/turnguard.db` (đổi bằng `TURNGUARD_DATA_DIR`), đã có `.gitignore`; tạo/nâng schema tự động
  khi khởi động (`python -m app.db` trong `backend/` để chạy tay). Dữ liệu người dùng không tự đưa vào huấn luyện.

## Phân tích không lưu (trang Tình huống mẫu)

`GET /api/methods`, `GET /api/scenarios[/{id}]`, `POST /api/analyze`, `POST /api/analyze/trace`.
Kết quả gồm `label`, `reason`, `evidence`, `account_comparison`, `missing_information` + `missing_items`
(câu hỏi làm rõ theo mẫu cố định), `ledger_entries` (nguồn + lượt), `evidence_label`, `models_disagree`,
`decision_source`, `has_scores`, `probabilities`; trace có `first_high_turn`.

## Cấu trúc

- `app/main.py` khởi tạo, `app/config.py` cấu hình, `app/db.py` SQLite + migrate, `app/repository.py` truy cập dữ liệu,
  `app/jobs.py` hàng đợi nền, `app/errors.py` mã lỗi, `app/routers/` endpoint.
- `app/services/turnguard_adapter.py`: **điểm duy nhất gọi `turnguard`** (đổi định dạng vai/nhãn, nạp mô hình một lần).
  Khi nhóm mô hình bàn giao bản mới, chỉ cần cập nhật file này (và `models/`), không phải sửa phần web.
- `tests/`: kiểm thử API theo tình huống nghiệm thu (dùng SQLite tạm, không đụng `webdata/`).
