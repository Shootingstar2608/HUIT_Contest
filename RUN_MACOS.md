# Chạy TurnGuard trên macOS

## Lần đầu

```bash
cd /Users/trang/Downloads/HUIT_Contest-main
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/prepare_encoder.py   # tải mô hình, cần mạng
python run_pipeline.py              # sinh dữ liệu, huấn luyện, xuất báo cáo
bash run_demo.sh
```

Mở http://localhost:8501. Dừng bằng `Ctrl+C`.

## Những lần sau

```bash
cd /Users/trang/Downloads/HUIT_Contest-main
bash run_demo.sh
```

> Không dùng `requirements-tested.txt` trên macOS: file này ghim `torch==2.12.0+cpu`, dễ lỗi khi cài.
