# Kịch bản demo và trình bày

## Tên đăng ký

TurnGuard – Cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt.

## Mô tả ngắn

TurnGuard là nguyên mẫu AI phân tích hội thoại tiếng Việt theo từng lượt nhằm hỗ trợ nhận diện dấu hiệu rủi ro trong các tình huống chuyển nhầm tiền. Hệ thống kết hợp lịch sử trao đổi với thông tin giao dịch được cung cấp, theo dõi nguồn và thời điểm của bằng chứng, từ đó cập nhật cảnh báo và chỉ ra thông tin còn thiếu. Nhóm xây dựng dữ liệu tổng hợp, so sánh các phương pháp từ khóa và học máy, đánh giá cả chất lượng phân loại theo lượt, cảnh báo nhầm ở mức hội thoại và độ trễ sau bằng chứng. Bản demo chạy cục bộ cho phép phát lại tình huống, nhập hội thoại và xem căn cứ của đánh giá. Kết quả hiện tại là chứng minh ý tưởng trên môi trường tổng hợp có kiểm soát.

## Ba tình huống trình diễn

1. **Phối hợp qua ngân hàng:** mở từng lượt, giải thích vì sao câu “chuyển nhầm” tự nó chưa đủ để kết luận. Thông tin người dùng cung cấp vẫn chưa phải xác thực ngân hàng.
2. **Khác tài khoản và ngăn xác minh:** cho thấy hệ thống ghi tài khoản A/B, chuyển từ cần xác minh sang cảnh báo cao khi có thêm hành vi ngăn xác minh. Mở bảng bằng chứng và nguồn.
3. **Đính chính tài khoản nhận:** mở đến đoạn yêu cầu tài khoản khác, sau đó mở lời đính chính. Đánh giá hiện tại có thể giảm khi thông tin được làm rõ; lần phát cảnh báo đầu vẫn được giữ trong đánh giá nếu đã xảy ra.

Trước khi thuyết trình, chạy thử cả ba bằng phương pháp TurnGuard mặc định. Không hứa trước một phản ứng nếu chưa kiểm tra bản mô hình hiện tại.

## Dàn slide 5–7 phút

1. Tình huống đời sống và lý do đọc một tin nhắn có thể thiếu ngữ cảnh.
2. Câu hỏi nghiên cứu: lịch sử và bằng chứng có nguồn giúp cảnh báo đúng lúc thế nào?
3. Dữ liệu synthetic, nhãn theo sự kiện và cách chia tập.
4. Luồng ba nhánh đặc trưng, bộ phân loại học được và theo dõi bằng chứng có nguồn.
5. Demo ba tình huống.
6. Kết quả thực nghiệm lấy từ reports; trình bày cả chẩn đoán viết riêng và giới hạn.
7. Kế hoạch kiểm tra bằng dữ liệu đa dạng và nhãn độc lập.

## Câu hỏi phản biện thường gặp

**Dữ liệu có thật không?** Hiện tại 100% synthetic từ thư viện mẫu nhóm thiết kế, phục vụ chứng minh ý tưởng. Chưa gọi đây là kết quả triển khai trên ngân hàng.

**Tại sao điểm cao?** Môi trường được kiểm soát và nhãn/bộ trích xuất dùng chung ontology, các tập chia sẻ thành phần ngôn ngữ. Điểm cao thể hiện pipeline tái hiện được thiết kế; kết quả chẩn đoán bổ sung cho thấy còn giới hạn với diễn đạt mới.

**Phần AI ở đâu?** TurnGuard v0.2 có ba nhánh: TF-IDF, embedding multilingual-E5-small và đặc trưng bằng chứng. Encoder E5 giữ nguyên trọng số; Logistic Regression học kết hợp chúng để quyết định cả ba mức. Luật không ghi đè dự đoán của bản mới.

**Có chắc người liên hệ là kẻ gian không?** Không. Đầu ra là mức bằng chứng và thông tin cần xác minh, không xác minh danh tính hoặc kết luận pháp lý.

**Tính mới là gì?** Nhóm hiện thực hóa theo dõi bằng chứng có nguồn/thời điểm và quan hệ tài khoản trong kịch bản tiếng Việt, rồi đo tác động của chúng. Chưa tuyên bố thuật toán hoàn toàn mới; có tham khảo Targeting the Needle, ICFD-31k và eRisk.

**Vì sao không Cloud?** Bản chứng minh ý tưởng chạy trên CPU và máy cá nhân, phù hợp phạm vi hiện tại. Cloud không phải câu hỏi nghiên cứu.


## Bản demo hiện tại

Demo tập trung vào phát lại, nhập hội thoại và cách hệ thống hoạt động. Bảng kết quả, báo cáo và ghi chú synthetic lưu local. Khi trình bày phương pháp, có thể dùng câu: “TurnGuard kết hợp ngữ nghĩa lời nói, dấu hiệu ngôn ngữ và quan hệ thông tin để cập nhật cảnh báo theo từng lượt.”
