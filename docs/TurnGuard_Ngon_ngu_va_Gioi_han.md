# Thích nghi ngôn ngữ — 0.4.1-language

## Đã triển khai

- Chuẩn hóa NFC, một số lỗi gõ/viết tắt trong miền nghiệp vụ và dạng `O.T.P`/`S.T.K`; bảo toàn số tài khoản, URL/email, vai người nói, thông tin khả dụng theo lượt và câu nguyên văn.
- Không khôi phục dấu tiếng Việt tùy ý, không dùng sửa chính tả gần đúng trên mọi từ. Không tự đổi `mk` thành “mật khẩu”, hoặc `100 k` thành câu phủ định.
- Khởi tạo GRU thích nghi từ một thành viên GRU của bundle cũ; giữ encoder E5 cố định, huấn luyện trên train cũ và dữ liệu biến thể mới. Các ca QA ngắn và 36 ví dụ đã báo lỗi được đưa vào huấn luyện hồi quy.
- So sánh các trọng số trộn hữu hạn trên selection. Cấu hình được chọn có trọng số GRU thích nghi **1,0**, tức quyết định hiện tại dùng GRU thích nghi; không có đóng góp điểm từ GRU gốc. Container vẫn giữ mô hình gốc để hỗ trợ các cấu hình trộn trong pipeline.
- Nhiệt độ được chọn **1,0**, ngưỡng rủi ro **0,325**, từ calibration và điều kiện hồi quy đã biết. Không điều chỉnh sau khi mở audit mới.
- Dịch vụ trả thông tin các lượt đã chuẩn hóa. Web cho xem câu gốc và đầu vào chuẩn hóa; bằng chứng trích dẫn vẫn nguyên văn. Chuẩn hóa không ép hoặc ghi đè nhãn dự đoán.

## Dữ liệu và quy trình

Dữ liệu ngôn ngữ: 756 ví dụ train, 252 selection, 252 calibration và 252 audit mới. Audit có **18 họ cách diễn đạt**, mỗi họ gồm các biến thể liên quan; 252 ví dụ không phải 252 quan sát độc lập. Tách họ giữa các phần và kiểm tra không có mẫu trùng sau chuẩn hóa. Các bộ test cũ và holdout người A không được đọc trong lần nâng cấp này.

Các kiểu biến đổi: câu gốc, bỏ dấu, viết tắt, lỗi gõ, chèn ký tự, viết hoa/khoảng trắng và gộp lượt yêu cầu hoàn tiền với lời ngăn xác minh. Nhãn do một trợ lý soạn theo ontology hiện có, chưa được người đánh giá độc lập xác nhận.

Bản thử đầu không đủ điều kiện: macro-F1 audit 0,828 nhưng giảm recall trên bộ phát triển cũ và hỏng một kiểm tra đã biết. Bản đó được lưu riêng, không phục vụ web. Audit lần đầu trở thành dữ liệu chẩn đoán; lần hai dùng các câu audit mới, giữ riêng trước khi cố định ứng viên. Không mô tả quá trình này là đánh giá mù độc lập hoặc nghiên cứu với người dùng.

## Kết quả trên audit synthetic mới của lần hai

| Chỉ số | Mô hình cũ | Ứng viên mới |
|---|---:|---:|
| Macro-F1 ba lớp | 0,646 | 0,879 |
| Khớp nhãn dự thảo | 169/252 | 228/252 |
| Báo rủi ro cao nhầm trong 112 ca nhãn “chưa đủ” | 31 | 3 |
| Bỏ sót mức rủi ro cao trong 98 ca | 15 | 8 |

“Bỏ sót” ở đây gồm cả dự đoán VERIFY thay cho HIGH_RISK, không chỉ dự đoán INSUFFICIENT. Nhãn INSUFFICIENT không xác nhận một hội thoại an toàn ngoài thực tế.

| Kiểu biến đổi | Macro-F1 cũ | Macro-F1 mới |
|---|---:|---:|
| Câu gốc | 0,701 | 0,958 |
| Viết tắt | 0,667 | 0,912 |
| Lỗi gõ | 0,683 | 0,958 |
| Chèn ký tự | 0,627 | 0,958 |
| Gộp lượt | 0,651 | 0,958 |
| Viết hoa / khoảng trắng | 0,669 | 0,733 |
| Không dấu | 0,425 | 0,653 |

Bộ policy phát triển cũ: macro-F1 0,977 → 0,989; báo động sai 3/76 → 0/76; recall hội thoại 0,983 → 1,000; không phát sinh cảnh báo sớm. Đây là bộ phát triển đã biết, không phải đánh giá độc lập mới.

27/27 kiểm tra QA cũ vẫn qua. 36 ví dụ từng báo lỗi đạt 35/36 sau nâng cấp, nhưng **chúng đã là dữ liệu huấn luyện hồi quy**, không phải kết quả trên câu chưa thấy.

## Lỗi và giới hạn còn lại

- Vẫn còn 8/98 ca audit chưa được dự đoán HIGH_RISK và 3/112 ca nhãn INSUFFICIENT bị báo HIGH_RISK.
- Câu hoàn toàn không dấu và viết hoa nhiều vẫn yếu hơn các nhóm khác.
- Ví dụ hồi quy còn sai: `Dung gui OTP cho m nha, giu kin ma do.` vẫn bị báo HIGH_RISK dù ý định nhãn dự thảo là nhắc giữ kín mã.
- Không đảm bảo mọi cách diễn đạt lại, teencode, emoji xen chữ, ký tự đồng hình, ngôn ngữ pha trộn hay phương ngữ đều được xử lý đúng.
- Bộ chuẩn hóa chỉ sửa những dạng đã liệt kê, có thể gặp sự mơ hồ. Người xem cần kiểm tra phần đầu vào đã chuẩn hóa.
- Điểm số chưa được hiệu chỉnh trên dữ liệu thực tế. Chưa được kết luận “chống jailbreak”, an toàn triển khai ngân hàng, hoặc hiệu quả tổng quát từ các kết quả synthetic này.

## Kiểm tra và tái lập

- `python -m pytest -q`: gồm hợp đồng API, mô hình thật, bảo toàn phủ định/số tài khoản/URL/câu trích dẫn, tách dữ liệu và các ca hồi quy.
- `python -m turnguard.language_experiment`: cần checkout đầy đủ có train, validation, mô hình nền và báo cáo 36 ví dụ gốc. Lệnh từ chối ghi đè một lần chạy đã cố định; dùng bản sao thư mục/run mới cho thực nghiệm mới.
- Mã: `turnguard/language.py`, `language_data.py`, `language_training.py`, `language_experiment.py`.
- Báo cáo: `reports/language_v2/evaluation.json`, `protocol.json`, `candidate_frozen.json`, `known_36_after.json`, `tests.xml` và các thư mục kiểm tra Chrome.
- Ứng viên giữ riêng: `models/turnguard_language_v2_candidate.joblib`. Mô hình phục vụ được nạp qua alias cũ để giữ tương thích; SHA256 trong manifest xác định đúng phiên bản.
- `python scripts/release_language_model.py`: chỉ đưa ứng viên vào alias khi hash nguồn, hash mô hình và các điều kiện chất lượng hợp lệ. Có bản sao alias/manifest cũ trong `models/language_archive/` để hoàn tác.

Bước tiếp theo để củng cố kết luận: thu thập thêm các cách diễn đạt do người khác viết, gán nhãn độc lập theo cùng hướng dẫn, đánh giá riêng không dấu/teencode/phủ định và giữ một tập kiểm tra mới chưa dùng để sửa mô hình.
