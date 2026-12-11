# Hợp đồng API local v0.5

Tiền tố `/api`; JSON UTF-8. Giới hạn/ràng buộc đầu vào được xuất trong OpenAPI. Role chỉ `user`/`other`; thứ tự tin bắt đầu từ 1. Không đưa annotation/outcome vào suy luận.

| Phương thức/đường dẫn | Nội dung |
| --- | --- |
| GET /health | Process còn hoạt động, model_state |
| GET /model/status | loading/ready/failed, phiên bản và hash mô hình |
| POST /model/retry | Thử lại khởi tạo nếu model thất bại |
| GET /conversations | Danh sách phiên, số tin, revision, thời gian |
| POST /conversations | `{title, messages:[{speaker,text}], transaction_events:[]}`; trả 201 |
| GET /conversations/{id} | Nội dung hiện tại, facts, lịch sử AnalysisRun |
| PATCH /conversations/{id} | `{title, expected_revision}`; đổi tên không đổi revision nội dung |
| PUT /conversations/{id} | Thay toàn bộ nội dung theo ConversationInput + expected_revision |
| POST /conversations/{id}/messages | `{speaker,text,expected_revision}` |
| PATCH /conversations/{id}/messages/{turn} | Sửa vai/nội dung; cùng body như thêm tin |
| DELETE /conversations/{id}/messages/{turn}?expected_revision=N | Xóa tin/fact gắn trực tiếp, đánh số lại các lượt sau |
| POST /conversations/{id}/facts | `{available_at_turn,sender_account,source,expected_revision}` |
| DELETE /conversations/{id}/facts/{fact_id}?expected_revision=N | Xóa thông tin được chọn |
| POST /conversations/{id}/analyses | `{expected_revision}`; trả 202 với analysis_id trong trường id |
| GET /analyses/{analysis_id} | Trạng thái, snapshot đầu vào, kết quả hoặc lỗi |
| GET /conversations/{id}/export | JSON turnguard.workspace.v1, có attachment header |
| DELETE /conversations/{id} | Xóa cascade; trả 204 |
| POST /import/preview | `{text}` văn bản hoặc JSON; trả bản đã parse để người dùng sửa vai |

Conversation trả `{id,title,revision,created_at,updated_at,messages,transaction_events,analyses}`. Mỗi tin có turn_id và ID của bản lưu hiện tại. Evidence và UI dùng turn_id trong đúng snapshot/revision, không ghép bằng ID của lần sửa khác.

AnalysisRun trả `{id,conversation_id,input_revision,status,snapshot,result,error,created_at,finished_at}`. Result chứa `current` (nhãn/xác suất/tín hiệu/đối chiếu tài khoản), `timeline` (đánh giá từng prefix), `first_alert_turn`, `model_version`, `model_sha256`, `threshold_version`, `input_revision`, `elapsed_ms`.

Nhãn AI là current.label; nhãn bộ trích xuất là current.evidence_label. Chúng có thể khác nhau. Snapshot chỉ là đầu vào của lần phân tích; kết quả cũ có thể được giữ ở trạng thái superseded nhưng không trở thành kết quả hiện hành.

Update nội dung và vô hiệu hóa kết quả cũ nằm trong một transaction. Hoàn thành job kiểm tra lại revision ngay khi ghi kết quả. Hai request cùng revision không thể ghi đè nhau; request lỗi được trả 409 và frontend cần tải lại. Tác vụ trùng đang queued/running của cùng phiên/revision được gộp.

Mã lỗi: 404 không tìm thấy; 409 revision cũ; 422 nội dung/role/metadata không hợp lệ; 429 queue đầy; 503 mô hình chưa sẵn sàng. Không giả kết quả luật khi model lỗi. Ngoài local cùng nguồn, request mutation có Origin khác bị từ chối. Chưa có authentication cho public/multi-user.
