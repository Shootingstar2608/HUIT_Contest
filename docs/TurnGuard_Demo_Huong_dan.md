# Demo hội thoại và giới thiệu hệ thống

Mở web bằng `.venv/bin/python run_web.py`, sau đó vào `http://127.0.0.1:8000/#demo` hoặc `http://127.0.0.1:8000/#presentation`.

## Thư viện demo

Bản hiện tại có 1.801 hội thoại không trùng nội dung, thuộc 64 nhóm danh mục (53 loại tình huống train và các nhóm chẩn đoán). Nguồn gồm train gốc, train người A, train phát triển B và các ca kiểm tra/chẩn đoán đã biết. Đây đều là synthetic, không phải hội thoại thực tế đã được xác minh. Không lấy từ các tập test, validation, selection, calibration hoặc policy.

- Tìm theo tên, mã kịch bản, mã nguồn, nguồn hoặc nhóm; lọc theo nhóm. Danh sách hiển thị dần 60 kịch bản để tránh render toàn bộ cùng lúc.
- **Tiếp / Trước / thanh tua:** chọn chính xác phần hội thoại đang quan sát.
- **Tự phát:** lần lượt thêm tin, chờ suy luận xong, rồi chờ khoảng thời gian đã chọn. Tốc độ không bao gồm thời gian chạy mô hình.
- Kết quả tại lượt t chỉ dùng tin 1…t và metadata có `available_at_turn <= t`. Không gửi nhãn dự thảo hoặc kết quả mong đợi vào mô hình. Các lượt chưa phát không có nhãn trên timeline.
- AI dùng cùng bundle B đang triển khai và cùng hàng đợi có giới hạn với workspace. Không phát kết quả dựng sẵn; không sửa hoặc huấn luyện lại mô hình khi demo.
- **Phân tích phần đã phát:** tạo phiên mới chỉ chứa prefix và metadata đã có; có thể sửa rồi phân tích lại.
- **Mở toàn bộ để chỉnh sửa:** tạo phiên mới chứa toàn bộ kịch bản.
- Chỉ xem/phát demo không ghi vào lịch sử. Tạo phiên workspace là thao tác riêng có chủ đích.
- **JSON:** tải một file có thể nhập trực tiếp bằng chức năng Nhập hội thoại.
- **Tải toàn bộ JSON:** tải ZIP gồm từng `demo-*.json` riêng và danh mục. Giải nén, chọn một file hội thoại để upload; không upload CATALOG.json hoặc cả ZIP vào hộp nhập một hội thoại.

Bản ZIP có sẵn tại `dist/TurnGuard_Demo_Conversations.zip`. Dữ liệu hiển thị được đóng gói trong `web/backend/demo_catalog.json`; script tái tạo: `.venv/bin/python scripts/build_demo_catalog.py` (cần các file train trong checkout đầy đủ). Script không đọc tập test và không ghi đè dữ liệu train.

## Gợi ý trình diễn

1. Mở tab giới thiệu, trình bày bài toán và nguyên lý xử lý theo lượt.
2. Trong thư viện, chọn **Phối hợp qua ngân hàng** hoặc **Nhắc lại khuyến cáo bảo mật**, phát để cho thấy không kết luận vội.
3. Chọn **Yêu cầu cung cấp OTP** hoặc tình huống **Khác tài khoản và ngăn xác minh**. Dừng trước và sau lượt xuất hiện dấu hiệu.
4. Nêu rõ ba mức đánh giá và sự khác nhau giữa dự đoán AI với tín hiệu trích xuất riêng.
5. Mở phần đã phát trong workspace, sửa một tin, phân tích lại và xuất JSON.

Kết quả minh họa không thay thế đánh giá độc lập. Không suy rộng độ chính xác trên tập train thành hiệu quả ngoài thực tế.

## Tab giới thiệu

10 slide: tổng quan, bài toán, đầu vào theo thời gian, E5 + causal GRU, ba mức đầu ra, tín hiệu trích xuất, kiến trúc web, dữ liệu và đánh giá, kịch bản demo, hướng phát triển.

Có thanh chọn slide, phím ←/→, Home/End, ghi chú cho người nói, trình chiếu toàn màn hình và In / lưu PDF đủ 10 trang. Esc thoát trình chiếu. Tab này là bộ slide tích hợp trong ứng dụng, không kết nối tài khoản Canva và chưa có trình biên tập kéo thả.

Nội dung slide nằm ở `web/frontend/src/showcase.tsx`. Khi cần sửa thông tin: sửa nội dung rồi chạy `npm run build` trong `web/frontend`. PDF dự phòng: `dist/TurnGuard_Gioi_thieu.pdf`.

## API bổ sung

- `GET /api/demo/catalog`: danh sách metadata, không kèm toàn bộ tin nhắn.
- `GET /api/demo/{id}`: chi tiết và số lượt.
- `GET /api/demo/{id}/download`: JSON có thể nhập vào workspace.
- `GET /api/demo/download`: ZIP toàn bộ kịch bản.
- `POST /api/demo/{id}/replay`, body `{"turn": 3}`: đầu ra mô hình và timeline tới đúng lượt 3. Không lưu phiên người dùng; từ chối lượt ngoài phạm vi, trả 503 khi mô hình chưa sẵn sàng, 429 khi hết chỗ trong hàng đợi.

Dữ liệu synthetic minh họa phải được giữ riêng khỏi các tập đánh giá độc lập mới trong tương lai.
