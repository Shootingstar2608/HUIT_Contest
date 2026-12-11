# TurnGuard Web — phần C, phiên bản 0.5

## Chạy bản web mới

Từ thư mục project:

```bash
.venv/bin/python run_web.py
```

Mở **http://127.0.0.1:8000**. Web mới dùng mô hình B có phiên bản thật `0.4.0-b`; đọc đúng hash từ manifest và warmup một lần. Streamlit `app.py` vẫn là bản cũ để đối chiếu/dự phòng, không phải web React này.

Nếu chưa có frontend build:

```bash
cd web/frontend
npm ci
npm run build
cd ../..
.venv/bin/python run_web.py
```

Nếu thiếu thư viện Python, cài `requirements-tested.txt` trong môi trường của project. Trọng số phải lấy từ bộ bàn giao hiện tại: `models/turnguard_b_v0_3.joblib`, `models/turnguard_b_manifest.json`, `models/encoder_manifest.json`, toàn bộ `models/semantic_encoder/`. Tên file v0_3 là alias tương thích; phiên bản bundle thật là 0.4.0-b. Không nạp joblib từ nguồn không tin cậy.

Bản P0 dành cho một người dùng trên máy local, bind 127.0.0.1 và một worker. Chưa có đăng nhập/quyền sở hữu nhiều người dùng; không dùng bản này làm dịch vụ public. Mỗi database có khóa tiến trình để bản web thứ hai không khôi phục nhầm các tác vụ của bản đang chạy.

## Quy trình sử dụng đã triển khai

1. **Hội thoại mới:** tạo phiên rồi đổi tên nếu cần. Mỗi tin chọn “Bạn” hoặc “Đối phương”, nhập nguyên văn và bấm Thêm tin. Ctrl/Command + Enter cũng thêm được. Vai khác nhau ảnh hưởng phân tích; kiểm tra kỹ.
2. **Nhập nhiều lượt:** dán văn bản có tiền tố `Tôi:`/`Đối phương:` hoặc chọn file TXT/JSON. Có bản xem trước để sửa vai/nội dung trước khi tạo phiên. Không tự đoán vai cho dòng không rõ. Dòng thụt đầu dòng nối vào tin trước đó. Nhập luôn tạo một phiên mới.
3. **Phân tích:** bấm Phân tích hội thoại. Tác vụ có queued/running/succeeded/failed/superseded; giao diện hiển thị đang xử lý hoặc lỗi có thể thử lại. Backend gọi ModelBService thật, không giả kết quả.
4. **Diễn tiến:** xem đánh giá từng prefix. Bấm một lượt/tín hiệu để chuyển đến đúng tin nhắn. Tín hiệu của bộ trích xuất được ghi riêng; không dùng nhãn luật để ghi đè nhãn AI.
5. **Bổ sung thông tin:** nhập tài khoản gửi và lượt bắt đầu có thông tin. Nguồn được ghi là user_input; dữ liệu chưa được ngân hàng xác minh. Phân tích lại để dùng thông tin mới.
6. **Sửa/xóa tin:** thay đổi nội dung tạo revision mới, kết quả cũ được đánh dấu. Nếu tác vụ cũ hoàn thành sau khi sửa, nó không ghi đè kết quả bản mới. Có thể mở lại snapshot chính xác của lần phân tích trước.
7. **Lưu/mở lại:** SQLite lưu phiên/tin/metadata/kết quả. Tải lại hoặc khởi động lại dịch vụ vẫn mở được dữ liệu. Bản nháp chưa gửi được giữ trong trình duyệt, theo từng phiên, kể cả khi API lỗi.
8. **Xuất/nhập:** Xuất JSON chứa revision, nội dung, metadata và các lần phân tích. File xuất có thể nhập lại để tạo phiên mới. Nhập không tự tin các nhãn/kết quả cũ hoặc tự thêm dữ liệu vào train.
9. **Xóa:** xóa phiên có xác nhận và xóa các bản ghi liên quan. Xóa một tin cũng xóa fact gắn trực tiếp lượt đó; fact ở các lượt sau được đánh số lại cùng tin tương ứng. Có thể xuất JSON trước để giữ bản sao.

Lịch sử có tìm kiếm theo tên, giao diện có desktop/mobile và trạng thái trống/lỗi/đang nạp. Cài đặt hiển thị phiên bản AI, trạng thái mô hình và nút thử lại nếu khởi tạo thất bại. Không biến xác suất synthetic thành độ tin cậy tài chính ngoài thực tế.

## API và lưu trữ

- Hợp đồng API: `docs/TurnGuard_C_API.md`; OpenAPI tại `/openapi.json`, trang tương tác tại `/docs`.
- Backend: `web/backend/`; frontend: `web/frontend/`; suy luận: `turnguard/model_b_service.py`.
- Database mặc định: `.runtime/turnguard.sqlite3`; chọn khác bằng `python run_web.py --database /duong-dan/khac.sqlite3`.
- Schema được khởi tạo tự động, kiểm tra `PRAGMA user_version=1`. Dữ liệu dùng foreign key và transaction; update yêu cầu expected_revision để tránh mất cập nhật.
- Hàng đợi chạy một tác vụ mỗi lần, tối đa tám chỗ đang xử lý/chờ. Tác vụ không kết thúc trước lần tắt bất thường được đánh dấu failed khi khởi động lại, người dùng có thể thử lại.
- Giới hạn model: 256 tin, 8.000 ký tự/tin, 120.000 ký tự/hội thoại. Encoder chỉ đọc tối đa 256 token/tin; tin rất dài vẫn là giới hạn biểu diễn hiện tại.

Sao lưu database đang chạy bằng SQLite backup API, không chỉ copy file .sqlite3 khi còn WAL:

```bash
.venv/bin/python scripts/manage_web_db.py backup \
  --output /duong-dan/backup-turnguard.sqlite3
```

Khôi phục: dừng web, dùng file backup ở đường dẫn database mới rồi khởi động `run_web.py --database ...`. Không ghi đè database đang được dùng.

## Phát triển và kiểm thử

```bash
# Backend phục vụ API trên 8000
.venv/bin/python -m uvicorn web.backend.main:app --host 127.0.0.1 --port 8000
# Terminal khác: frontend dev, proxy /api sang backend
cd web/frontend
npm run dev
```

Kiểm thử Python: `.venv/bin/python -m pytest -q`. Các test API dùng mô hình fixture để chủ động tạo race/lỗi; test artifact B và kiểm thử Chrome dùng mô hình thật. Test race xác nhận sửa tin trong khi đang suy luận không ghi đè bản mới. Kiểm thử SQLite xác nhận lưu qua restart và xóa cascade.

Kiểm thử browser trên một database riêng để không trộn phiên thử nghiệm với dữ liệu sử dụng. Script chỉ tạo/chỉnh/xóa các phiên nó tạo trong luồng; không xóa toàn bộ lịch sử có sẵn.

```bash
.venv/bin/python run_web.py --port 8766 --database /tmp/turnguard-browser.sqlite3
.venv/bin/python -m playwright install ffmpeg
.venv/bin/python scripts/web_browser_check.py --url http://127.0.0.1:8766 \
  --chrome /duong-dan/chrome --output reports/web/browser
.venv/bin/python scripts/web_load_check.py --url http://127.0.0.1:8766
```

Video WebM và ảnh desktop/mobile được ghi từ luồng chạy thật. Phép đo HTTP là một client local trên đầu vào lặp sau warmup, gồm enqueue/polling. Nó không thay bài đo nhiều người dùng đồng thời. Các log chứa dữ liệu synthetic của kịch bản thử, không phải nghiên cứu người dùng.

## Đóng gói và kiểm tra máy khác

```bash
.venv/bin/python scripts/package_web.py
# Gói lớn hơn, kèm encoder và bundle đã chốt:
.venv/bin/python scripts/package_web.py --include-models
```

ZIP có source, frontend build, hướng dẫn, manifest hash và tùy chọn trọng số; không kèm database, bản nháp, secrets hoặc dữ liệu người dùng. Trên máy khác: giải nén → tạo môi trường Python → cài requirements-tested → bảo đảm có model/encoder → chạy run_web.py. Kiểm tra `/api/health`, nhập một phiên, phân tích, tải lại và xuất JSON.

Đã có kiểm thử tự động trên máy hiện tại. **Chưa có xác nhận trên máy vật lý thứ hai**, cũng chưa tổ chức thử với năm người ngoài nhóm. Ghi kết quả thật vào `docs/TurnGuard_C_User_Study.csv`; không điền kết quả giả. Đây là các bước nghiệm thu cần người/máy khác, không thể thay bằng Playwright trên cùng máy.
