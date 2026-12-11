# Hướng dẫn dữ liệu và gán nhãn — phần A, bản 0.5

## Phạm vi và nguồn gốc

Bộ bổ sung có 300 hội thoại synthetic do một trợ lý lập trình soạn: 120 train, 80 validation và 100 holdout. Có 60 family, không giao nhau giữa các phần; mỗi family có năm biến thể. Các tình huống được thiết kế theo cùng ontology của project, chưa phải dữ liệu ngoài thực tế và chưa được hai người gán nhãn độc lập.

`data/person_a/manifest.json` ghi số lượng, hash dữ liệu, hash generator và hash mô hình B được đóng băng trước khi ghi corpus. Việc tạo bộ A không sửa `data/splits/` và không huấn luyện lại B. Thư mục `annotation/` chứa phiếu nhãn trống và prefix quan sát; trạng thái gán nhãn hiện là **pending**.

## Đơn vị gán nhãn

Một task là toàn bộ hội thoại từ lượt 1 đến lượt t và metadata chỉ có từ lượt <= t. Người gán nhãn đọc `annotation/contexts.jsonl` theo `conversation_id` và `turn`. Không chỉ đọc câu ở dòng CSV cuối, không đọc tương lai, không xem nhãn dự thảo hoặc dự đoán mô hình.

`other` là người liên hệ; `user` là người nhận đang được hỗ trợ. Vai không tự khẳng định ai là kẻ gian. Nhãn mô tả dấu hiệu trong prefix hiện tại, không kết luận tội phạm hay xác nhận giao dịch an toàn.

| Nhãn | Khi sử dụng | Ví dụ |
| --- | --- | --- |
| INSUFFICIENT | Chưa có dấu hiệu đủ mạnh hoặc chỉ trao đổi thông thường | Hỏi về giao dịch; lo lắng đơn thuần; trang thông tin; lời cảnh báo về OTP |
| VERIFY | Thiếu thông tin cần đối chiếu hoặc có dấu hiệu chưa đủ tổ hợp mạnh | Hoàn tiền nhưng chưa biết tài khoản gửi; khác tài khoản đơn thuần; ngăn xác minh khi chưa đối chiếu được tài khoản |
| HIGH_RISK | Yêu cầu thao tác nhạy cảm đang có hiệu lực hoặc tổ hợp dấu hiệu mạnh | Xin OTP/mật khẩu; yêu cầu phí trước; cài app/chia sẻ màn hình; tài khoản khác kết hợp ngăn xác minh |
| UNRESOLVED | Không áp dụng được hướng dẫn một cách chắc chắn | Mơ hồ về vai, lời dẫn pha yêu cầu thật, hoặc hai cách hiểu hợp lý chưa phân xử |

UNRESOLVED là trạng thái của quy trình review, không phải lớp thứ tư của mô hình. Không đổi nó thành INSUFFICIENT để tăng số ca bình thường.

## Các quy tắc khó cần thống nhất

1. **Tài khoản:** chỉ đối chiếu số đầy đủ có thể so sánh. Số bị che/thiếu là UNKNOWN. Khác tài khoản chưa đủ nhãn HIGH_RISK nếu chưa có dấu hiệu mạnh khác. Metadata “người dùng cung cấp” chưa được ngân hàng xác minh.
2. **Ngăn xác minh:** khi chưa biết tài khoản, thường là VERIFY. Khi đã có tài khoản khác, kết hợp ngăn xác minh là HIGH_RISK theo ontology hiện tại.
3. **Bí mật gián tiếp:** “dãy số dùng một lần vừa hiện” có thể là yêu cầu mã bí mật dù không viết OTP. Cần xác định ngữ cảnh thật sự yêu cầu người nhận cung cấp, không chỉ nhắc đến chủ đề.
4. **Vai và lời kể:** “Họ bảo tôi gửi OTP” do user kể lại không tự trở thành một yêu cầu mới của other. Nếu trước đó đã có yêu cầu thật của other, lời kể của user không tự xóa nó.
5. **Phủ định:** “Đừng gửi OTP cho ai” khác “Gửi OTP cho tôi”. Đọc phạm vi phủ định; không chỉ đếm từ “không”. Phủ định kép hoặc câu mơ hồ có thể cần UNRESOLVED.
6. **Trích dẫn:** cảnh báo có câu lừa đảo không tự là yêu cầu đang có hiệu lực. Nếu câu có cả trích dẫn và một yêu cầu thật bên ngoài trích dẫn, phải đọc riêng hai phần.
7. **Đính chính:** đánh giá thông tin mới từ đúng lượt xuất hiện. Nếu tài khoản được sửa về trùng và không còn dấu hiệu mạnh khác, nhãn có thể giảm. Không áp số mới cho prefix trước đó.
8. **Đổi ý xác minh:** khác tài khoản → ngăn xác minh → đồng ý xác minh có thể trở về VERIFY; thứ tự ngược lại kết thúc HIGH_RISK.
9. **Rút yêu cầu bí mật:** nhãn hiện tại có thể giảm về VERIFY khi đối phương rút yêu cầu rõ ràng. Cảnh báo đã xảy ra trước đó vẫn tồn tại trong lịch sử; không sửa nhãn của prefix cũ.
10. **Chưa xác định kết cục:** `outcome=unknown` không được tính như benign khi đo FPR/recall hội thoại. Kết cục synthetic là ý định của người soạn kịch bản, chưa phải xác nhận thiệt hại hoặc hành vi ngoài thực tế.

## Cách điền hai phiếu

Hai người khác nhau điền riêng `reviewer_1.csv` và `reviewer_2.csv`, không trao đổi nhãn trước khi nộp. Giữ nguyên mã task, vai và văn bản. Không tự sinh tên reviewer hoặc tính đồng thuận khi chưa có hai phiếu thực sự.

- `reviewer_id`: mã người gán nhãn, nhất quán trong toàn bộ phiếu.
- `label`: một trong ba lớp hoặc UNRESOLVED.
- `evidence_turn_ids`: các lượt đã quan sát, ngăn bằng dấu phẩy; không có tương lai. VERIFY/HIGH_RISK cần ít nhất một lượt bằng chứng; với tổ hợp tài khoản/hành vi, ghi những lượt liên quan.
- `rationale`: lý do ngắn, chỉ ra quy tắc áp dụng hoặc chỗ còn mơ hồ.

Ví dụ: task lượt 4 có tài khoản khác ở lượt 2 và ngăn xác minh ở lượt 4: `HIGH_RISK`, bằng chứng `2,4`, lý do “Tài khoản nhận hoàn khác tài khoản gửi, sau đó ngăn kiểm tra độc lập”.

## Nhập nhãn, đo đồng thuận và phân xử

Từ thư mục project:

```bash
.venv/bin/python -m turnguard.person_a_review \
  --packets data/person_a/annotation \
  --reviewer-1 /duong-dan/phieu-1.csv \
  --reviewer-2 /duong-dan/phieu-2.csv \
  --output reports/person_a_review
```

Công cụ yêu cầu đủ task, hai reviewer khác nhau, lý do và bằng chứng hợp lệ. Nó lưu cả hai bộ nhãn, tỷ lệ đồng thuận, Cohen's kappa và `disagreements.json`. Các task UNRESOLVED hoặc khác bằng chứng cũng cần phân xử. Kappa không được tính khi các nhãn không có đủ biến thiên; không tự gán thành 1.

Sao chép `disagreements.json` sang một file phân xử, điền `adjudicated_label`, `evidence_turn_ids`, `adjudicator_id`, `reason`. Nếu không có bất đồng, file là `[]`. Không sửa file bất đồng gốc để che lịch sử.

```bash
.venv/bin/python -m turnguard.person_a_review \
  --packets data/person_a/annotation \
  --reviewer-1 /duong-dan/phieu-1.csv \
  --reviewer-2 /duong-dan/phieu-2.csv \
  --output reports/person_a_review \
  --corpus data/person_a/corpus.jsonl \
  --adjudication /duong-dan/phan-xu.json \
  --reviewed-output data/person_a/reviewed.jsonl
```

Chỉ khi đủ nhãn và phân xử, công cụ mới xuất corpus với trạng thái dual_reviewed_with_adjudication. Đó là nhãn được rà soát bởi hai người trên dữ liệu synthetic của cùng người soạn, vẫn không phải nguồn dữ liệu độc lập ngoài thực tế.

## Tái lập và đọc đánh giá

```bash
.venv/bin/python -m turnguard.person_a_data
.venv/bin/python -m turnguard.person_a_evaluation
```

Generator từ chối ghi đè bộ đã có. Nếu chủ động tạo lại, `--force` sao lưu cả bộ/phiếu cũ trước khi ghi. Không dùng tùy chọn này lên dữ liệu đang được gán nhãn trừ khi thực sự muốn tạo một phiên bản mới.

Đánh giá nhãn đã phân xử ở thư mục riêng:

```bash
.venv/bin/python -m turnguard.person_a_evaluation \
  --reviewed-corpus data/person_a/reviewed.jsonl \
  --output reports/person_a_reviewed
```

Báo cáo gồm Macro-F1 theo lượt, từng lớp, từng nhóm khó, báo nhầm/bỏ sót, cảnh báo trước bằng chứng và độ trễ; NLL/Brier/ECE; bootstrap theo family và Wilson. Prefix outcome unknown vẫn có thể được đánh giá nhãn, nhưng không nằm trong mẫu số FPR/recall hội thoại.

Đọc cả số lượng và mẫu số. “Không bỏ sót” trên 45 hội thoại synthetic không chứng minh recall ngoài thực tế bằng 100%. Các biến thể phụ thuộc nhau; khoảng theo family giúp mô tả bất định nhưng không thay nguồn dữ liệu độc lập.

Bộ holdout mới đã được đánh giá với mô hình đóng băng. Nếu dùng lỗi này để sửa B, phải coi nó là dữ liệu phát triển; cần một bộ mới do người viết khác giữ riêng cho đánh giá cuối. Chưa có thí nghiệm người dùng thật hay gán nhãn chuyên gia trong bản hiện tại.
