# TurnGuard – Frontend (React + Vite + TypeScript + Tailwind v4)

Chạy cùng backend từ thư mục gốc: `bash run_web.sh` (build + chạy :8000) hoặc `bash run_web.sh dev` (hot-reload :5173).

## Màn hình (hash route, tải lại vẫn đúng trang/phiên)

- `#/` Trang bắt đầu · `#/phan-tich[/<id>]` **Không gian phân tích** · `#/tinh-huong-mau` ví dụ phát lại ·
  `#/cach-hoat-dong` · `#/trang-thai` trạng thái backend/mô hình/lưu trữ.
- Không gian phân tích: danh sách phiên (tìm, đổi tên, xoá có xác nhận), dán hội thoại (văn bản `Tên: nội dung`
  hoặc JSON, xem trước + đổi vai), thêm/sửa/xoá/đổi vai từng tin, thông tin tài khoản gửi (nguồn: người dùng),
  phân tích nền có trạng thái, nhãn "kết quả cũ – cần cập nhật", bấm tín hiệu/biểu đồ để tới đúng tin, xuất JSON.

## Mã nguồn

- `src/api/client.ts` (gọi API, lỗi có mã), `src/api/workspace.ts` (phiên/tác vụ), `src/api/mock/` (dữ liệu giả).
- `src/types/` khớp `backend/app/schemas*.py`. `src/lib/` router + bộ tách hội thoại dán vào.
- `src/components/` dùng chung (RiskPanel, TraceChart, ChatBubble, ui/Dialog, ui/Toast), `components/workspace/`.
- Mặc định gọi `/api` cùng origin; `VITE_API_URL`, `VITE_USE_MOCK` trong `.env.local` (xem `.env.example`).

## Kiểm thử giao diện

`frontend/e2e/acceptance.py` (Playwright) chạy đúng tình huống nghiệm thu C1 khi web đang mở — hướng dẫn trong file.
