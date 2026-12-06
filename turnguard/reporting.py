"""Generate scientific figures and a report from measured results only."""
from __future__ import annotations

import html
import base64
import importlib.metadata
import json
import os

from .schema import ROOT

os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def generate_figures(report: dict) -> list:
    dest = ROOT / "reports/figures"
    dest.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 180})
    rows = report["results"]
    names = [r["model"] for r in rows]
    x = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(x - .18, [r["prefix_macro_f1"] for r in rows], width=.36, color="#0f766e", label="Macro-F1 theo lượt")
    ax.bar(x + .18, [r["conversation_f1"] for r in rows], width=.36, color="#3b82f6", label="F1 hội thoại")
    ax.set(xticks=x, xticklabels=names, ylim=(0, 1.13), ylabel="Điểm", title="So sánh mô hình trên tập kiểm thử synthetic")
    ax.legend(loc="upper left", frameon=False)
    for i, r in enumerate(rows):
        ax.text(i - .18, r["prefix_macro_f1"] + .015, f"{r['prefix_macro_f1']:.3f}", ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(dest / "model_comparison.png")
    fig.savefig(dest / "model_comparison.svg")
    plt.close(fig)
    cm = np.array(report["confusion_matrices"]["turnguard"])
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.imshow(cm, cmap="Blues")
    labels = ["Chưa đủ", "Cần xác minh", "Rủi ro cao"]
    ax.set(xticks=range(3), yticks=range(3), xticklabels=labels, yticklabels=labels, xlabel="Nhãn dự đoán", ylabel="Nhãn sự kiện tổng hợp", title="TurnGuard · Ma trận nhầm lẫn theo lượt")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black")
    fig.tight_layout()
    fig.savefig(dest / "confusion_matrix.png")
    plt.close(fig)
    behavioral = json.loads((ROOT / "reports/behavioral.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    br = behavioral["results"]
    ax.bar([r["model"] for r in br], [r["passed"] / r["total"] for r in br], color="#0f766e")
    ax.set(ylim=(0, 1.15), ylabel="Tỷ lệ đúng nhãn thiết kế", title="22 ca chẩn đoán synthetic viết riêng · kiểm thử kỹ thuật")
    for i, r in enumerate(br):
        ax.text(i, r["passed"] / r["total"] + .02, f"{r['passed']}/{r['total']}", ha="center")
    fig.tight_layout()
    fig.savefig(dest / "behavioral_diagnostics.png")
    plt.close(fig)
    return [dest / "model_comparison.png", dest / "confusion_matrix.png", dest / "behavioral_diagnostics.png"]


def report_sections(report: dict, behavioral: dict) -> list[tuple[str, str]]:
    counts = report["counts"]
    result = next(r for r in report["results"] if r["model"] == "turnguard")
    challenge = next(r for r in behavioral["results"] if r["model"] == "turnguard")
    return [
        ("Tóm tắt", "TurnGuard là nguyên mẫu AI hỗ trợ nhận diện dấu hiệu rủi ro trong hội thoại tiếng Việt liên quan đến chuyển nhầm tiền. Hệ thống phân tích từng lượt, theo dõi các yêu cầu nhạy cảm và quan hệ giữa tài khoản gửi với tài khoản được yêu cầu nhận lại, đồng thời chỉ ra nguồn và thời điểm của bằng chứng. Phiên bản này chứng minh ý tưởng bằng dữ liệu tổng hợp có kiểm soát, chạy cục bộ và tái lập được."),
        ("1. Bài toán và giả thuyết", "Câu hỏi: bổ sung tín hiệu hành vi và quan hệ thông tin có giúp đánh giá bằng chứng theo lượt tốt hơn mô hình chỉ đọc văn bản không? Ba nhãn là INSUFFICIENT, VERIFY và HIGH_RISK. INSUFFICIENT chỉ thể hiện chưa đủ bằng chứng trong bộ tín hiệu hiện có. Hệ thống không xác minh danh tính, số dư hoặc giao dịch với ngân hàng."),
        ("2. Dữ liệu và nhãn", f"Bộ dữ liệu gồm {sum(v['conversations'] for v in counts.values()):,} hội thoại và {sum(v['prefixes'] for v in counts.values()):,} mẫu theo lượt, được sinh từ mẫu câu viết tay với seed 20261206. Có 12 loại tình huống, gồm cả chuyển nhầm bình thường, sốt ruột, lời khuyên bảo mật, thiếu thông tin và đính chính tài khoản. Nhãn được suy từ sự kiện do nhóm thiết kế, không phải gán nhãn độc lập bởi chuyên gia. Toàn bộ số tài khoản và URL là giả lập; các tên miền dùng .example."),
        ("3. Quy trình chia tập", f"Train: {counts['train']['conversations']} hội thoại; validation: {counts['validation']['conversations']}; test: {counts['test']['conversations']}. Tổng cộng {sum(c['families'] for c in counts.values())} family ID không giao nhau. Bộ 12 tình huống ban đầu chia sẻ thư viện câu; phần hội thoại ngắn có thư viện cách diễn đạt riêng cho mỗi tập. Mỗi prefix chỉ chứa phần thông tin đã xuất hiện, không chứa nhãn, sự kiện thiết kế hoặc outcome. Đây là đánh giá nội bộ: các ca chẩn đoán và kết quả từng lần chạy được xem để sửa lỗi trong phát triển, không phải đánh giá mù độc lập."),
        ("4. Phương pháp", "TurnGuard v0.2 ghép ba nhánh đặc trưng: TF-IDF ký tự 3–5 trên lịch sử; embedding từ multilingual-E5-small chạy CPU, giữ nguyên trọng số; và 14 đặc trưng tín hiệu/tài khoản. Mỗi tin được mã hóa thành 384 số; ghép tin mới nhất của người liên hệ, trung bình các tin của người liên hệ và trung bình các tin của người nhận thành 1.152 số. Nhánh TF-IDF có tối đa 18.000 đặc trưng. Các hệ số tỷ lệ nhánh 1/3/2 là cấu hình thủ công; Logistic Regression học trọng số từng đặc trưng từ train. AI quyết định cả ba mức qua ngưỡng chọn trên validation. Bộ luật không ép hoặc chặn HIGH_RISK trong TurnGuard mới. legacy_gate giữ cơ chế luật của bản cũ để đối chiếu. Trích đoạn bằng chứng được tạo riêng, không phải diễn giải nhân quả đầy đủ của mô hình AI."),
        ("5. Thiết lập đánh giá", "Ngưỡng cảnh báo được chọn trên validation theo Macro-F1 với điều kiện tỷ lệ báo nhầm quan sát được không quá 10%. Đây không phải bảo đảm rủi ro triển khai. Kết quả test báo cáo Macro-F1 theo lượt, F1 hội thoại, số hội thoại bình thường từng bị cảnh báo, bỏ sót và cảnh báo trước bằng chứng. Độ trễ tính bằng lượt sau mốc đủ bằng chứng và chỉ trên ca phát hiện có căn cứ. So sánh bổ sung chính sách cảnh báo ngay với yêu cầu hai lượt liên tiếp. Không gọi các chỉ số này là ERDE hoặc F_latency gốc của eRisk."),
        ("6. Kết quả đã đo", f"TurnGuard đạt Macro-F1 theo lượt {result['prefix_macro_f1']:.4f}, F1 hội thoại {result['conversation_f1']:.4f}; có {result['benign_false_alarms']}/{result['benign_conversations']} hội thoại bình thường bị cảnh báo cao; bỏ sót {result['missed_scam']}/{result['scam_conversations']} hội thoại rủi ro trong tập synthetic. Độ trễ trung vị sau bằng chứng: {result['median_delay_after_evidence']} lượt, trên {result['delay_denominator']} ca. Trên 22 ca chẩn đoán viết riêng, TurnGuard đúng {challenge['passed']}/{challenge['total']} ca, Macro-F1 {challenge['macro_f1']:.4f}. Các ca chẩn đoán đã được xem trong quá trình kiểm tra kỹ thuật, không phải tập test mù."),
        ("7. Phân tích ý nghĩa", "Kết quả cao trên mẫu kiểm soát cho thấy quy trình có thể hiện thực hóa bộ hành vi và quy tắc đã thiết kế. Nó chưa chứng minh khả năng hiểu hội thoại tự nhiên hoặc phát hiện lừa đảo ngoài thực tế. Nhãn sự kiện và bộ trích xuất dùng chung ontology, còn ngôn ngữ được sinh từ thư viện mẫu nên nhiệm vụ tương đối dễ. Kết quả ở các ca diễn đạt mới cung cấp phép kiểm tra bổ sung và bộc lộ giới hạn cần cải thiện. Không suy ra tỷ lệ ngăn mất tiền từ những số liệu này."),
        ("8. Sản phẩm đã thực hiện", "Đã có bộ sinh dữ liệu tái lập, bốn cấu hình phân loại AI, bộ trích xuất tín hiệu có nguồn, quy trình đánh giá và Streamlit chạy local. Demo tập trung vào phát lại, hội thoại tự nhập, diễn tiến cảnh báo và tải phân tích JSON. Các ghi chú synthetic, bảng thực nghiệm và báo cáo nghiên cứu được giữ trong project local, không hiển thị trong demo. Báo cáo Word/HTML và hình được sinh từ file số liệu thực nghiệm."),
        ("9. Hướng phát triển", "Ưu tiên bổ sung dữ liệu do người ngoài nhóm viết và gán nhãn độc lập; kiểm tra trên cách diễn đạt mới, hiệu chỉnh điểm tự tin và thử nghiệm mức dễ hiểu của cảnh báo. Mô hình hiện dùng gộp embedding, chưa mô hình hóa đầy đủ thứ tự hội thoại bằng mạng chuyên biệt. Có thể nghiên cứu attention theo lượt và fine-tune encoder khi đủ dữ liệu. Cloud và tích hợp ngân hàng chưa thuộc phạm vi bản thi này."),
        ("10. Tài liệu tham khảo", "Targeting the Needle, Ignoring the Haystack (Findings of ACL 2026): https://aclanthology.org/2026.findings-acl.1025/\nICFD-31k (IJCAI 2026): https://ijcai.org/proceedings/2026/786\nOverview of eRisk at CLEF 2022: https://ceur-ws.org/Vol-3180/paper-66.pdf\nĐây là các nguồn định hướng; mã và dữ liệu trong project này do triển khai riêng, không tái lập nguyên kết quả của các paper."),
        ("11. Mô hình ngữ nghĩa", f"Nguồn: https://huggingface.co/intfloat/multilingual-e5-small\nRevision: {report['encoder']['revision']}. Mô hình được tải một lần và lưu local. Đầu vào mỗi tin có tiền tố query:, tối đa 256 token; embedding được chuẩn hóa. Không fine-tune encoder, không gọi API suy luận. Cache embedding không dùng nhãn test để học đặc trưng."),
        ("Phụ lục tái lập", f"Dữ liệu SHA-256: {report['data_sha256']}\nPython {report['runtime']['python']}; scikit-learn {report['runtime']['sklearn']}. Kết quả chi tiết: evaluation.json, test_predictions.jsonl, behavioral.json và results.csv. evaluation.json chứa cả test_subsets để tách mẫu gốc và hội thoại ngắn. Số liệu được đọc từ file thực nghiệm, không điền tay. Lần chạy semantic đầu được lưu ở first_semantic_run.json; không so trực tiếp điểm tổng giữa các lần có tập dữ liệu khác nhau."),
    ]


def main() -> None:
    dest = ROOT / "reports"
    report = json.loads((dest / "evaluation.json").read_text(encoding="utf-8"))
    behavioral = json.loads((dest / "behavioral.json").read_text(encoding="utf-8"))
    figures = generate_figures(report)
    sections = report_sections(report, behavioral)
    table = pd.DataFrame(report["results"])[["display_name", "prefix_macro_f1", "conversation_f1", "benign_false_alarm_rate", "missed_scam", "median_delay_after_evidence"]]
    table.columns = ["Phương pháp", "Macro-F1 lượt", "F1 hội thoại", "Báo nhầm", "Bỏ sót", "Trễ (lượt)"]
    body = "".join(f"<section><h2>{html.escape(title)}</h2><p>{html.escape(text).replace(chr(10), '<br>')}</p></section>" for title, text in sections)
    images = "".join(f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" alt="{p.stem}">' for p in figures)
    document = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TurnGuard · Báo cáo nguyên mẫu</title>
<style>body{{font:17px/1.7 system-ui,sans-serif;background:#f1f5f9;color:#172638;margin:0}}main{{max-width:1000px;margin:auto;padding:48px 24px;background:white}}h1{{font-size:44px;line-height:1.1;color:#0f766e}}h2{{font-size:23px;margin-top:32px}}.tag{{color:#0f766e;font-weight:700}}.scope{{background:#e6f6f3;border-left:4px solid #0f766e;padding:16px}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{border-bottom:1px solid #cbd5e1;padding:10px;text-align:left}}img{{width:100%;height:auto;margin:24px 0}}@media print{{body{{background:white}}main{{padding:0}}h2{{break-after:avoid}}img{{break-inside:avoid}}}}</style>
<main><div class="tag">HUIT DATA SCIENCE CHALLENGE 2026</div><h1>TurnGuard</h1><p>Cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt</p><p class="scope">Báo cáo chứng minh ý tưởng · Dữ liệu tổng hợp có kiểm soát · Số liệu từ lần chạy thực nghiệm</p>{body}<h2>Bảng kết quả</h2>{table.to_html(index=False, float_format=lambda x: f'{x:.4f}', border=0)}{images}</main></html>"""
    (dest / "report.html").write_text(document, encoding="utf-8")
    from docx import Document
    from docx.shared import Inches, Pt
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    doc.add_heading("TurnGuard", 0)
    doc.add_paragraph("Cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt")
    doc.add_paragraph("HUIT Data Science Challenge 2026 · Báo cáo nguyên mẫu trên dữ liệu tổng hợp")
    for title, text in sections:
        doc.add_heading(title, level=1)
        for paragraph in text.split("\n"):
            doc.add_paragraph(paragraph)
    doc.add_heading("Bảng kết quả thực nghiệm", level=1)
    t = doc.add_table(rows=1, cols=len(table.columns))
    t.style = "Light Shading Accent 1"
    for cell, label in zip(t.rows[0].cells, table.columns):
        cell.text = label
    for _, row in table.iterrows():
        for cell, value in zip(t.add_row().cells, row):
            cell.text = f"{value:.4f}" if isinstance(value, float) else str(value)
    for figure in figures:
        doc.add_picture(str(figure), width=Inches(6))
    doc.save(dest / "TurnGuard_Bao_cao.docx")
    versions = {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "scikit-learn", "joblib", "matplotlib", "streamlit", "python-docx", "uvicorn", "pytest", "sentence-transformers", "transformers", "torch", "huggingface-hub", "playwright")}
    (ROOT / "requirements-tested.txt").write_text("\n".join(f"{p}=={v}" for p, v in versions.items()) + "\n", encoding="utf-8")
    print("Created reports/report.html, reports/TurnGuard_Bao_cao.docx, figures, requirements-tested.txt")


if __name__ == "__main__":
    main()
