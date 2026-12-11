# TurnGuard

**Cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt.**

Nguyên mẫu AI + Data Analytics cho HUIT Data Science Challenge 2026. Chạy cục bộ, không cần API, Cloud hoặc GPU. Phiên bản này chứng minh ý tưởng bằng dữ liệu synthetic có kiểm soát; không phải hệ thống đã kiểm định trên giao dịch thật.

## Web mới A/C v0.5 — chạy ở cổng 8000

```bash
.venv/bin/python run_web.py
```

Mở **http://127.0.0.1:8000**. React + TypeScript, FastAPI và SQLite đã tích hợp **mô hình B 0.4.0-b thật**. Có nhập/dán và xem trước vai, lưu/mở lại, sửa tin, bổ sung tài khoản theo lượt, diễn tiến, snapshot kết quả cũ và xuất/nhập JSON. Nếu chưa có build: `cd web/frontend`, `npm ci`, `npm run build`, rồi trở lại root và chạy lệnh trên. Streamlit bên dưới là bản dự phòng v0.2.

- [Hướng dẫn web C](docs/TurnGuard_C_Web_Huong_dan.md), [API](docs/TurnGuard_C_API.md).
- [Hướng dẫn dữ liệu/gán nhãn A](docs/TurnGuard_A_Huong_dan_gan_nhan.md).
- Bộ A mới có **300 hội thoại synthetic** (120/80/100) theo family, nhãn dự thảo và phiếu gán nhãn trống. Chưa có hai reviewer thật hoặc dữ liệu ngoài thực tế.
- [Kết quả holdout A](reports/person_a/report.html), [báo cáo Word](reports/person_a/TurnGuard_A_Du_lieu_va_danh_gia.docx). Không dùng lỗi holdout này để sửa mô hình rồi vẫn gọi là test giữ riêng.
- Tái lập A: `python -m turnguard.person_a_data`, `python -m turnguard.person_a_evaluation`, `python -m turnguard.person_a_report`. Generator từ chối ghi đè nếu đã có dữ liệu, `--force` sao lưu bộ cũ trước khi tạo lại.
- Kiểm thử: `python -m pytest -q`; build frontend có kiểm tra TypeScript. Script Chrome và đo HTTP trong `scripts/web_browser_check.py`, `scripts/web_load_check.py`.

Bản web hiện dành cho **một người dùng local**. Nghiệm thu với người dùng thật và máy vật lý thứ hai còn cần nhóm thực hiện; không tính kiểm thử tự động thay cho hai bước này.

## Streamlit dự phòng — cổng 8501

Môi trường `.venv` và mô hình đã được chuẩn bị trong workspace này:

```bash
cd /home/peter/HUIT_Contest
bash run_demo.sh
```

Mở **http://localhost:8501**. Dừng bằng `Ctrl+C`.

Nếu cài trên máy khác, dùng Python 3.10 trở lên:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-tested.txt
python scripts/prepare_encoder.py
python run_pipeline.py
python -m streamlit run app.py
```

`requirements-tested.txt` ghim phiên bản của các gói chính đã dùng; không phải khóa toàn bộ dependency bắc cầu. `requirements.txt` chứa khoảng phiên bản khi cần cài trên môi trường khác.

## Đã thực hiện

- 2.302 hội thoại synthetic, 12 tình huống gốc và các đối chứng hội thoại ngắn, 139 family ID.
- 12.674 mẫu theo lượt; train/validation/test chia theo family ID trước khi tạo prefix.
- Nhãn sự kiện được tạo độc lập với hàm trích xuất văn bản, nhưng dùng chung ontology thiết kế.
- Bộ theo dõi bằng chứng: hành vi, tài khoản, nguồn cung cấp, thời điểm xuất hiện, thông tin còn thiếu.
- So sánh từ khóa, TF-IDF + Logistic Regression trên tin mới nhất, lịch sử, và lịch sử kết hợp bằng chứng.
- TurnGuard v0.2 ghép TF-IDF, E5 đa ngôn ngữ giữ nguyên trọng số và 14 đặc trưng bằng chứng. Logistic Regression học quyết định cả ba mức; không có luật ép hoặc chặn HIGH_RISK.
- `legacy_gate` chỉ dùng đối chiếu cơ chế cũ. Trọng số E5 lưu trong `models/semantic_encoder`; suy luận chạy local, không gọi API.
- Đánh giá cả nhãn theo lượt và cảnh báo đầu tiên ở mức hội thoại; đo báo nhầm, bỏ sót, cảnh báo trước bằng chứng và độ trễ.
- 22 ca chẩn đoán synthetic viết riêng: phủ định, vai người nói, số bị che, đính chính, diễn đạt mới. Đây là kiểm thử kỹ thuật đã được xem khi phát triển, không phải test mù.
- Demo phát lại, hội thoại tự nhập, diễn tiến và tải JSON. Ghi chú synthetic, bảng thực nghiệm và báo cáo nghiên cứu chỉ nằm trong project local.
- Báo cáo Word/HTML và hình được sinh tự động từ số liệu thực nghiệm.

## Mở tài liệu

- Kế hoạch và trạng thái: [PLAN.md](PLAN.md).
- Thiết kế dữ liệu, nhãn và giới hạn: [docs/DATA_AND_METHOD.md](docs/DATA_AND_METHOD.md).
- Kịch bản trình bày: [docs/DEMO_AND_PITCH.md](docs/DEMO_AND_PITCH.md).
- Báo cáo đọc bằng trình duyệt: [reports/report.html](reports/report.html).
- Báo cáo Word: [reports/TurnGuard_Bao_cao.docx](reports/TurnGuard_Bao_cao.docx).
- Số liệu chính: [reports/results.csv](reports/results.csv), [reports/evaluation.json](reports/evaluation.json).
- Chẩn đoán riêng: [reports/behavioral.json](reports/behavioral.json).

## Tái lập từng bước

```bash
.venv/bin/python -m turnguard.synthetic
.venv/bin/python -m turnguard.experiment
.venv/bin/python -m turnguard.challenge
.venv/bin/python -m turnguard.reporting
.venv/bin/python -m pytest -q
```

Hoặc chạy `.venv/bin/python run_pipeline.py` để sinh lại dữ liệu, huấn luyện và xuất báo cáo. Việc này ghi đè các kết quả sinh tự động trong `data/synthetic`, `data/splits`, `models` và `reports`; không sửa hai tài liệu gốc của cuộc thi. Lần chạy lại có thể chênh lệch rất nhỏ do phiên bản thư viện hoặc tính toán số thực.

Chỉ nạp file mô hình `joblib` do chính project tạo; không nạp file pickle/joblib từ nguồn không tin cậy.

## Cách đọc kết quả

`reports/evaluation.json` là nguồn số liệu để sinh báo cáo local. Demo không hiển thị bảng số liệu nghiên cứu. Macro-F1 bằng 1 trên mẫu kiểm soát chỉ cho biết hệ thống tái hiện được ontology và ngôn ngữ do nhóm thiết kế. Các tập chia sẻ thư viện mẫu câu, nên không suy ra hiệu quả ngoài miền hoặc giảm thiệt hại tài chính. Đọc cùng kết quả các ca chẩn đoán và phần giới hạn trong báo cáo.

Các nhãn:

| Nhãn | Ý nghĩa |
| --- | --- |
| `INSUFFICIENT` | Chưa có bằng chứng đủ mạnh trong bộ tín hiệu hiện có; không khẳng định an toàn |
| `VERIFY` | Có thông tin cần đối chiếu hoặc hành vi cần xác minh |
| `HIGH_RISK` | Có yêu cầu nhạy cảm hoặc tổ hợp bằng chứng thỏa điều kiện cảnh báo của nguyên mẫu |

Thông tin người dùng cung cấp được ghi đúng nguồn đó; hệ thống không gọi API ngân hàng để xác thực.

## Phần việc người B — bản phát triển v0.4

Đã hoàn thiện hybrid với 58 đặc trưng thời gian/bằng chứng và GRU với trạng thái yêu cầu đang hiệu lực. Đã chạy 16 cấu hình hybrid, ba seed GRU, ba phương án trung bình xác suất, bốn phép bỏ nhánh và đối chứng v0.2 huấn luyện trên cùng dữ liệu. Encoder E5 giữ nguyên.

Bundle bàn giao hiện là **causal_gru**, phiên bản `0.4.0-b`, vượt **27/27 ca QA phát triển**. Trên phần policy synthetic: Macro-F1 **0.9766**, báo nhầm **3/76**, bỏ sót **1/60**. Các số này thuộc dữ liệu phát triển đã tham gia chọn chính sách; chưa phải test độc lập và không bảo đảm hiệu quả ngoài thực tế.

Mỗi partition giữ nguyên family; dữ liệu B được sinh riêng, không ghi đè dữ liệu A. Thí nghiệm không đọc test giữ riêng. Toàn bộ QA, lỗi, calibration, bootstrap theo family và tốc độ 8/16/32/128 lượt được lưu trong `reports/model_b/`.

B bàn giao `ModelBService` có batch/dedup, cache giới hạn, warmup/status, kiểm tra đầu vào/hash/xác suất và bảo vệ dữ liệu tương lai. Nhãn AI không bị luật ghi đè. Mô hình mặc định `models/turnguard.joblib` và web vẫn dùng v0.2 để đối chiếu; C tích hợp B qua service. Alias bundle giữ tên `models/turnguard_b_v0_3.joblib` để tương thích đường dẫn cũ; phiên bản thật nằm trong bundle/manifest.

- [Hướng dẫn B và hợp đồng tích hợp C](docs/TurnGuard_B_Huong_dan_ban_giao.md).
- [Báo cáo HTML](reports/model_b/report.html) và [Word](reports/model_b/TurnGuard_B_Ket_qua_va_ban_giao.docx).
- [Kết quả](reports/model_b/results.csv), [QA](reports/model_b/qualification.json), [độ bền/chẩn đoán](reports/model_b/robustness.json), [tốc độ](reports/model_b/latency.json).
- [Manifest mô hình](models/turnguard_b_manifest.json), [JUnit](reports/model_b/tests.xml), [protocol](reports/model_b/protocol.json).

Tái lập B từ thư mục project:

```bash
.venv/bin/python scripts/run_model_b.py
```

Lệnh sao lưu B cũ rồi chạy huấn luyện → QA và điều kiện policy → chẩn đoán → benchmark tuần tự → toàn bộ test → báo cáo. Nếu thất bại, bundle/manifest bàn giao cũ được khôi phục. Không dùng pipeline sinh lại dữ liệu A để tái lập riêng B.

## Tham khảo

- [Targeting the Needle, Ignoring the Haystack](https://aclanthology.org/2026.findings-acl.1025/): tách nhận diện bằng chứng và quyết định.
- [ICFD-31k](https://ijcai.org/proceedings/2026/786): cấu trúc dữ liệu theo diễn tiến; không dùng hoặc dịch corpus của họ trong phiên bản này.
- [eRisk 2022](https://ceur-ws.org/Vol-3180/paper-66.pdf): đánh giá cảnh báo đầu tiên và độ trễ; project chưa triển khai ERDE/F_latency gốc.



## Thư viện demo và trình chiếu (web 0.6)

- `http://127.0.0.1:8000/#demo`: 1.801 hội thoại synthetic train/ca chẩn đoán đã biết, phát từng lượt bằng mô hình thật, tải JSON/ZIP.
- `http://127.0.0.1:8000/#presentation`: 10 slide giới thiệu, ghi chú, toàn màn hình, in PDF.
- [Hướng dẫn chi tiết](docs/TurnGuard_Demo_Huong_dan.md). Thư viện không lấy từ các tập test; không dùng kết quả demo để tuyên bố hiệu quả ngoài thực tế.


## Thích nghi ngôn ngữ 0.4.1-language

Đã bổ sung chuẩn hóa có giới hạn và huấn luyện GRU thích nghi với diễn đạt lại, lỗi gõ, viết tắt. Câu gốc và trích dẫn vẫn được giữ nguyên. [Báo cáo, kết quả và lỗi còn lại](docs/TurnGuard_Ngon_ngu_va_Gioi_han.md). Kết quả audit là synthetic do một trợ lý soạn; không phải bằng chứng hiệu quả tổng quát ngoài thực tế.
