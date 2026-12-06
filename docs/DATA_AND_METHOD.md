# Dữ liệu và phương pháp TurnGuard v0.2

## Bài toán

Đánh giá bằng chứng trên phần hội thoại đã xuất hiện, không dự đoán chắc chắn danh tính hoặc hành vi phạm tội. Một lượt là một tin nhắn của một bên. Các nhãn `INSUFFICIENT`, `VERIFY`, `HIGH_RISK` mô tả mức cảnh báo trong ontology của nguyên mẫu.

## Nguồn và phạm vi

Toàn bộ corpus hiện tại được tạo bằng mã từ thư viện mẫu câu viết riêng. Không có dữ liệu ngân hàng, nạn nhân hoặc cuộc gọi thật. Không gọi LLM để tạo hay gán nhãn dữ liệu trong phiên bản này. `.example` là tên miền dùng cho minh họa, không trỏ đến dịch vụ hoàn tiền thực tế.

Bộ gốc có 60 family ID, mỗi họ có hai biến thể cho 12 loại tình huống: 1.440 hội thoại. Bản v0.2 bổ sung hội thoại ngắn, lời kể, cảnh báo trích dẫn, phủ định, URL thông tin và từ chối xác minh trong ngữ cảnh. Tổng cộng hiện có 2.302 hội thoại, 12.674 prefix và 139 family ID. Train/validation/test lần lượt có 1.548/360/394 hội thoại. Một họ là nhóm dùng chung lựa chọn bối cảnh; mọi loại tình huống và biến thể trong họ giữ cùng tập. Các họ vẫn chia sẻ thành phần ngôn ngữ. Vì vậy `family-disjoint` ở đây không có nghĩa là mọi mẫu câu, ý định hoặc cấu trúc đã được giữ riêng hoàn toàn.

Seed cố định: `20261206`. `data/synthetic/manifest.json` chứa số lượng, checksum và cấu hình. Thời điểm sinh được lưu theo UTC; mốc cuộc thi trong tài liệu dùng giờ Việt Nam.

## Schema

Mỗi hội thoại có:

- `conversation_id`, `family_id`, `split`, `source_type`.
- `messages`: `turn_id`, `speaker`, `text`, `prefix_label`, `evidence_turn_ids`, `authored_event`.
- `transaction_events`: tài khoản gửi, nguồn người dùng cung cấp và thời điểm được biết.
- `outcome`: nhãn kết quả tình huống giả lập.
- `first_high_evidence_turn`: mốc đủ bằng chứng cao theo sự kiện thiết kế.

Hàm `schema.prefix` chỉ xuất `history` và các `transaction_events` đến thời điểm hiện tại. Nó loại bỏ `outcome`, `authored_event`, nhãn, bằng chứng chuẩn, tên tình huống và metadata sinh mẫu.

## Gán nhãn sự kiện

Hàm sinh dữ liệu cập nhật trạng thái từ các sự kiện đã thiết kế. Nhãn cao khi có yêu cầu nhạy cảm (mã bí mật, cài ứng dụng/chia sẻ màn hình, trả phí trước) hoặc đồng thời có khác tài khoản và ngăn xác minh. Nhãn VERIFY cho khác tài khoản chưa đủ tổ hợp cao, ngăn xác minh, yêu cầu hoàn chưa có đủ dữ liệu hoặc tổ hợp tự xưng thẩm quyền và thúc ép. Các trường hợp khác là INSUFFICIENT.

Đây là quy ước cho tình huống kiểm soát, không phải quy tắc đủ để xác định lừa đảo trong mọi ngữ cảnh. Mã sinh nhãn không gọi hàm trích xuất văn bản, nhưng hai phần dùng chung ontology; cần công bố phụ thuộc này khi trình bày kết quả cao.

## Bộ trích xuất khi chạy

`evidence.analyze` chỉ đọc đầu vào quan sát được. Nó chuẩn hóa dấu để nhận diện một số cách viết không dấu, dùng biểu thức có ngữ cảnh và xử lý phủ định ngắn. Chỉ thông điệp của `other` tạo tín hiệu yêu cầu; lời kể của `user` không tự biến thành yêu cầu của đối phương. Câu được nhận diện là lời cảnh báo/lời dẫn được xử lý thận trọng theo bộ mẫu hiện tại.

Tài khoản phải có 8–18 chữ số đầy đủ. Số bị che hoặc chưa biết cho trạng thái `UNKNOWN`; không suy đoán từ một vài số cuối. Quan hệ SAME/DIFFERENT chỉ là đối chiếu dữ liệu được cung cấp, không phải xác minh với ngân hàng. Thông tin đính chính mới có thể thay thế tài khoản nhận trước đó; đồng ý xác minh mới có thể rút lại tín hiệu ngăn xác minh.

Các mẫu này có giới hạn: phủ định dài, mỉa mai, câu trích dẫn phức tạp, tên gọi gián tiếp cho OTP/phí, chữ viết tắt và số viết bằng chữ có thể chưa được hỗ trợ.

## Mô hình

- `keyword`: từ khóa trên tin nhắn của người liên hệ, không xử lý đầy đủ ngữ cảnh.
- `latest`: TF-IDF char_wb 3–5 + Logistic Regression trên tin nhắn mới nhất và metadata hiện có.
- `history`: cùng mô hình trên toàn bộ lịch sử đã xuất hiện và metadata hiện có.
- `hybrid`: kết hợp văn bản lịch sử và đặc trưng trích xuất tự động.
- `legacy_gate`: cơ chế cũ, luật ép hoặc chặn nhãn cao; chỉ giữ để đối chiếu.
- `turnguard`: ghép TF-IDF, embedding E5 và 14 đặc trưng bằng chứng. Logistic Regression học cả ba mức; không gọi `gate_labels` sau dự đoán.

E5-small là encoder tiền huấn luyện giữ nguyên trọng số, không phải LLM sinh câu trả lời và không phải mô hình đã fine-tune phát hiện lừa đảo. Mỗi tin được thêm tiền tố `query:`, thay chuỗi số bằng `[số]`, giới hạn 256 token và mã hóa thành 384 số. Ba khối được ghép: tin mới nhất của người liên hệ, trung bình các tin của người liên hệ và trung bình các tin của người nhận. Tổng là 1.152 đặc trưng ngữ nghĩa. Quan hệ bằng/khác tài khoản dùng phép đối chiếu chuỗi chính xác ở nhánh cấu trúc.

TF-IDF có 18.000 đặc trưng trong lần chạy hiện tại; cộng 1.152 và 14 thành 19.166 đầu vào cho classifier. Tỷ lệ nhánh 1/3/2 là cấu hình thủ công; trọng số từng đặc trưng của Logistic Regression được học trên train. E5 không được fine-tune. Ngưỡng HIGH_RISK được chọn trên validation, hiện là 0,55; nếu chưa qua ngưỡng thì chọn điểm lớn hơn giữa INSUFFICIENT và VERIFY. Đây là điểm phân loại chưa hiệu chỉnh, không phải xác suất bị lừa ngoài thực tế.

Bộ trích xuất tạo tín hiệu và trích đoạn hỗ trợ riêng. Có thể AI dự đoán cao khi bộ trích xuất chưa tìm được tín hiệu; không được dùng đoạn trích như lời giải thích nhân quả đầy đủ cho mô hình.

Revision encoder: `614241f622f53c4eeff9890bdc4f31cfecc418b3`, nguồn https://huggingface.co/intfloat/multilingual-e5-small. Tải một lần bằng `scripts/prepare_encoder.py`; demo chỉ nạp local.

Cả hai baseline văn bản và hybrid đều nhận cùng thông tin khả dụng. Các nhãn chuẩn không được dùng làm đặc trưng. Mỗi prefix nhận trọng số huấn luyện tỷ lệ nghịch độ dài hội thoại để hạn chế một cuộc dài lấn át các cuộc ngắn.

## Chọn ngưỡng và đánh giá

Chọn ngưỡng HIGH_RISK trên validation từ một lưới xác định trước, tối đa hóa Macro-F1 theo lượt với tỷ lệ cảnh báo nhầm quan sát ở mức hội thoại không quá 10%. Không gọi đây là bảo đảm thống kê hoặc bảo đảm ngoài thực tế.

Với test, ghi nhận cảnh báo cao đầu tiên của mỗi cuộc. Hội thoại bình thường từng bị cảnh báo được tính báo nhầm dù về sau hạ mức. Với tình huống scam giả lập, báo trước mốc đủ bằng chứng được thống kê riêng là premature; không tính vào độ trễ có căn cứ. Độ trễ chỉ tính trên ca cảnh báo có căn cứ, do đó phải đọc cùng số bỏ sót và mẫu số. Các chỉ số không đo số tiền được bảo vệ hoặc hiệu quả trong cuộc gọi thật.

`behavioral.json` là chẩn đoán kỹ thuật trên 22 ca viết riêng. Vì được xem và dùng khi phát triển, nó không phải benchmark độc lập hoặc test mù. Các diễn đạt chưa hỗ trợ vẫn được giữ để minh họa giới hạn.

## Định hướng nghiên cứu tiếp

Để đưa ra tuyên bố mạnh hơn, cần dữ liệu do người khác viết không dựa vào thư viện mẫu hiện tại, nhãn độc lập, kiểm thử ngoài miền và có thể thêm nguồn thật được phép sử dụng. Điểm tự tin của mô hình hiện chưa được hiệu chỉnh; không trình bày như xác suất một người là kẻ gian.


## Ghi chú dữ liệu và giới hạn — chỉ lưu local

- Thư viện 12 tình huống gốc chia sẻ thành phần ngôn ngữ giữa các tập. Phần bổ sung có ngân hàng câu riêng theo tập, nhưng vẫn cùng tác giả/ontology; chưa phải kiểm định độc lập.
- Đã xem kết quả các lần chạy và 22 ca chẩn đoán để sửa lỗi phát triển. Vì vậy 22/22 chẩn đoán không phải bằng chứng test mù. `first_semantic_run.json` giữ lượt chạy semantic đầu; lượt sau có dữ liệu mở rộng nên không so trực tiếp điểm tổng.
- Lần chạy hiện tại: Macro-F1 toàn bộ test 0,992378; F1 hội thoại 0,979592; 7/226 hội thoại bình thường bị cảnh báo cao; 0/168 ca rủi ro bị bỏ sót. Trên phần đối chứng ngắn riêng: Macro-F1 0,916314 và 7/82 báo nhầm, cần đọc cùng điểm tổng.
- `evaluation.json.test_subsets` tách rõ mẫu gốc và đối chứng ngắn. Nhãn được tác giả khai báo từ hành vi thiết kế; bộ trích xuất không sinh nhãn train.
- Embedding test được cache bằng encoder cố định, không dùng nhãn test để fit. TF-IDF và Logistic Regression chỉ fit trên train; ngưỡng chỉ chọn trên validation.
- Mô hình hiện gộp embedding, chưa học đầy đủ thứ tự hội thoại bằng mạng chuỗi; tin dài có thể bị cắt ở nhánh ngữ nghĩa. Toàn bộ prefix hiện được tính lại sau mỗi lượt, chưa phải bộ nhớ trạng thái neural hay hệ thống đọc cuộc gọi trực tiếp.
- Demo chỉ có luồng sản phẩm; ghi chú synthetic, bảng nghiên cứu, báo cáo và các giới hạn dữ liệu nằm trong project local theo yêu cầu.
