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

## Thực hiện phần việc người B — 09/12/2026

Các phần phân công A/B/C trong tài liệu team được giữ nguyên. Phần AI của người B đã có bản phát triển riêng:

- [x] B1: lưu v0.2 làm đối chứng; thêm ngữ cảnh gần nhất, thời gian tín hiệu, phủ định/kể lại/đính chính; thử 8 cấu hình hybrid trên selection.
- [x] B2: huấn luyện E5 giữ nguyên trọng số + GRU nhỏ, có vai người nói/vị trí/trạng thái; early stopping trên selection; giữ cả ứng viên hybrid để đối chiếu.
- [x] B3: fit temperature trên calibration riêng; quyết định nhận hiệu chỉnh và chọn ngưỡng trên policy; lưu NLL, Brier, ECE, reliability bins.
- [x] B4: cache embedding theo encoder, cache trạng thái prefix, batch inference; đo khởi động, warm và một tin mới cho 8/16/32 lượt.
- [x] Tách family của validation thành selection 178, calibration 88, policy 94 hội thoại; không mở test trong thí nghiệm B.
- [x] Kiểm tra nhân quả prefix, vai/thứ tự, padding, lưu/nạp, cache khác phiên bản, nhãn AI không bị luật ghi đè và outcome chưa xác định.
- [x] Kiểm tra tự động contract; xuất báo cáo Word/HTML, CSV, lỗi/bất đồng và manifest bàn giao C. Số kiểm tra cập nhật trong `reports/model_b/tests.log`.

GRU thắng selection nhưng bị loại khỏi bản bàn giao vì QA phát hiện báo nhầm câu phủ định/lời dẫn/vai người nói. Hybrid cải tiến được chọn làm ứng viên phát triển, vượt 4/4 kiểm tra bắt buộc và 5/6 ca tổng cộng; còn một ca ngăn xác minh chưa lên HIGH_RISK. Chi tiết lưu ở `reports/model_b/qualification.json`. Các ứng viên đều đạt điểm trần trên phần policy synthetic; kết quả chưa chứng minh hiệu quả ngoài thực tế. Bản B nằm ở `models/turnguard_b_v0_3.joblib`, không tự thay mô hình mặc định hoặc sửa web. Mở [báo cáo B](reports/model_b/report.html) để đọc cách chọn mô hình và số liệu đo thực tế.

Tiếp theo thuộc phần A: test giữ riêng với cách diễn đạt độc lập. Phần C: tích hợp `ModelBService` vào backend web và xử lý thời gian nạp encoder lần đầu.


## Phần B v0.4 — hoàn thiện ngày 10/12/2026

- [x] Hybrid 58 chiều cấu trúc và trạng thái yêu cầu còn hiệu lực/đã rút lại.
- [x] Ba seed GRU và các phép trung bình xác suất, lựa chọn bằng selection.
- [x] 16 cấu hình hybrid, ablation từng nhánh, đối chứng cùng dữ liệu.
- [x] Dữ liệu B riêng theo family; giữ nguyên dữ liệu train/validation của A.
- [x] Sáu QA bắt buộc, 27 ca chẩn đoán; điều kiện bàn giao còn yêu cầu FPR <= 5% và recall >= 90% trên policy phát triển.
- [x] Calibration, NLL/Brier/ECE, lỗi/bất đồng và bootstrap family.
- [x] Service batch/cache/validation/hash, kiểm thử artifact thật và benchmark 8–128 lượt.
- [x] Lệnh tái lập và báo cáo Word/HTML/CSV/manifest có hash.
- [ ] A đánh giá bundle đã chốt trên dữ liệu độc lập giữ riêng.
- [ ] C tích hợp service B vào web và kiểm thử luồng sản phẩm.

Chi tiết: [hướng dẫn bàn giao B](docs/TurnGuard_B_Huong_dan_ban_giao.md).


## Phần A/C v0.5 — triển khai ngày 11/12/2026

- [x] A: hướng dẫn nhãn, 300 hội thoại synthetic chia family 120/80/100, provenance và hash model đóng băng.
- [x] A: phiếu trống, context không lộ nhãn, công cụ nhập hai reviewer, đồng thuận/kappa, bất đồng và phân xử.
- [x] A: đo ba mô hình trên holdout dự thảo, theo lớp/nhóm, FPR/recall/độ trễ, calibration và bất định; giữ mọi lỗi.
- [ ] A: hai người thật gán nhãn/phân xử, nguồn holdout do người viết độc lập giữ riêng.
- [x] C: React/TypeScript + FastAPI + SQLite; workspace, nhập/xem trước vai, CRUD, mô hình B thật.
- [x] C: queue giới hạn, revision chống kết quả cũ, lưu snapshot, lưu/mở lại, bổ sung facts theo thời điểm, xuất/nhập JSON.
- [x] C: schema/backup database, script chạy local, script đóng gói build/trọng số, kiểm thử API và trình duyệt.
- [ ] C: thử với khoảng năm người ngoài nhóm và xác nhận trên máy vật lý thứ hai.

Tài liệu chi tiết: docs/TurnGuard_A_Huong_dan_gan_nhan.md và docs/TurnGuard_C_Web_Huong_dan.md. Không đánh dấu các bước cần người thật là đã hoàn thành bằng dữ liệu do công cụ tạo.
