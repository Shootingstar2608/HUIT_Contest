# Kế hoạch TurnGuard — bắt đầu 06/12/2026

## Mục tiêu phiên bản chứng minh ý tưởng

Một quy trình chạy được từ dữ liệu tổng hợp đến mô hình, đánh giá và demo; kết quả có thể tái lập và dùng để giải thích ý tưởng trước hội đồng. Trọng tâm là theo dõi bằng chứng qua từng lượt và quyết định cảnh báo có căn cứ.

## Giai đoạn A — đã triển khai trong workspace

- [x] Chốt ba mức bằng chứng, contract dữ liệu và quy tắc không dùng tương lai.
- [x] Viết bộ sinh 1.440 hội thoại synthetic từ 12 loại tình huống.
- [x] Chia 60 family ID thành train/validation/test và tạo 10.680 prefix.
- [x] Viết bộ trích xuất bằng chứng, đối chiếu tài khoản và lưu nguồn/thời điểm.
- [x] Huấn luyện ba mô hình AI chạy CPU và đo baseline từ khóa.
- [x] Kết hợp AI với bộ kiểm tra bằng chứng thành TurnGuard.
- [x] Đánh giá số liệu ở mức lượt và hội thoại; thêm chính sách cảnh báo liên tiếp.
- [x] Viết 22 ca chẩn đoán riêng, giữ lại các diễn đạt chưa hỗ trợ để thấy giới hạn.
- [x] Xây giao diện Streamlit chạy cục bộ.
- [x] Xây quy trình sinh báo cáo Word/HTML và hình từ kết quả.
- [x] Viết kiểm tra contract, phủ định, vai người nói, số bị che, đính chính và cảnh báo đầu tiên.

Kết quả thực thi được ghi ở `reports/evaluation.json`, `reports/behavioral.json`; không tự nhận đã kiểm thử người dùng hoặc dữ liệu thật.

## Giai đoạn B — nhóm hoàn thiện trước vòng loại

| Thời điểm | Công việc | Đầu ra |
| --- | --- | --- |
| 06–07/12 | Chạy demo; đọc các tình huống và sửa cách mô tả đề tài theo giọng của nhóm | Nhóm hiểu được luồng và nhãn |
| Trước hạn 08/12 theo thư ngỏ | Điền thông tin đội, giảng viên, tên đề tài và nộp hồ sơ | Hồ sơ đăng ký của nhóm |
| 08–10/12 | Nhờ hai thành viên viết thêm 20–40 hội thoại có cách nói khác; kiểm tra nhãn độc lập | Bộ ca bổ sung và bản hướng dẫn nhãn sửa lại |
| 10–11/12 | Làm slide, chọn ba tình huống demo và quay video dự phòng | Bài trình bày 5–7 phút |
| 12/12 | Trình bày nguyên mẫu và giới hạn dữ liệu synthetic | Vòng loại |

## Giai đoạn C — sau vòng loại đến 08/01/2027

1. Thu nhận phản biện của giám khảo và chốt câu hỏi nghiên cứu hẹp.
2. Mở rộng tình huống do người khác viết, khác thư viện hiện tại.
3. Đánh giá nhãn bởi hai người, báo cáo đồng thuận; tách dữ liệu phát triển khỏi tập kiểm thử mới.
4. Phân tích lỗi về phủ định, lời dẫn, vai người nói, thông tin sửa lại và tài khoản bị che.
5. Chỉ thêm mô hình ngôn ngữ sâu khi dữ liệu và thời gian phù hợp.
6. Cập nhật báo cáo bằng lần chạy đo thật, bổ sung khảo sát mức dễ hiểu của cảnh báo nếu tổ chức được.

## Quy tắc báo cáo

- Nêu đúng là dữ liệu synthetic; nhãn hiện tại là nhãn do nhóm thiết kế, chưa xác nhận chuyên gia.
- Mô tả những gì phần mềm đã chạy được và những số liệu thực nghiệm có file gốc.
- Không biến điểm trên thư viện mẫu thành hiệu quả giảm mất tiền hoặc độ chính xác ngoài thực tế.
- Kết quả âm tính và ca chưa hỗ trợ vẫn được giữ trong báo cáo chẩn đoán.


## Bản v0.2 — hoàn thiện trong ngày 06/12

- [x] Thêm encoder E5 chạy local và bộ phân loại học ba mức, bỏ gate khỏi TurnGuard mặc định.
- [x] Mở rộng thành 2.302 hội thoại và 12.674 prefix, thêm cặp phủ định/vai người nói/ngữ cảnh.
- [x] Tách kết quả mẫu gốc và hội thoại ngắn; xuất lại báo cáo từ số liệu.
- [x] Chuyển ghi chú synthetic và bảng nghiên cứu vào tài liệu local; demo tập trung vào sản phẩm.
- [x] Kiểm tra hợp đồng mô hình không bị luật ghi đè.

Thời hạn làm việc ưu tiên theo thông báo trực tiếp của người dùng: tối 06/12, thay cho lịch dự kiến ở phần B. Các mục dài hạn vẫn là hướng phát triển.

- [x] Chrome/Playwright: phát lại, đính chính, nhập OTP/phủ định, metadata tài khoản, tải JSON, giao diện mobile; kết quả `reports/browser/checks.json`.
- [x] 25 kiểm tra tự động pass, gồm kiểm tra biểu mẫu giao dịch và cơ chế AI không bị luật ghi đè.
