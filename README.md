# TurnGuard

**Cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt.**

Nguyên mẫu AI + Data Analytics cho HUIT Data Science Challenge 2026. Chạy cục bộ, không cần API, Cloud hoặc GPU. Phiên bản này chứng minh ý tưởng bằng dữ liệu synthetic có kiểm soát; không phải hệ thống đã kiểm định trên giao dịch thật.

## Chạy demo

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

## Tham khảo

- [Targeting the Needle, Ignoring the Haystack](https://aclanthology.org/2026.findings-acl.1025/): tách nhận diện bằng chứng và quyết định.
- [ICFD-31k](https://ijcai.org/proceedings/2026/786): cấu trúc dữ liệu theo diễn tiến; không dùng hoặc dịch corpus của họ trong phiên bản này.
- [eRisk 2022](https://ceur-ws.org/Vol-3180/paper-66.pdf): đánh giá cảnh báo đầu tiên và độ trễ; project chưa triển khai ERDE/F_latency gốc.

