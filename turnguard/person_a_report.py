"""Measured A report: charts, Word and a machine-readable completion ledger."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches,Pt,Cm
from .schema import ROOT,LABELS


def run():
    dest=ROOT/'reports/person_a';report=json.loads((dest/'evaluation.json').read_text());models=report['models'];names=list(models)
    fig,axes=plt.subplots(1,3,figsize=(13,3.8))
    for ax,name in zip(axes,names):
        matrix=np.asarray(models[name]['metrics']['confusion_matrix']);im=ax.imshow(matrix,cmap='Blues',vmin=0)
        ax.set_xticks(range(3),['Chưa đủ','Xác minh','Rủi ro'],rotation=20);ax.set_yticks(range(3),['Chưa đủ','Xác minh','Rủi ro']);ax.set_title(name,fontsize=11);ax.set_xlabel('Dự đoán');ax.set_ylabel('Nhãn dự thảo')
        for i in range(3):
            for j in range(3):ax.text(j,i,str(matrix[i,j]),ha='center',va='center',color='white' if matrix[i,j]>matrix.max()/2 else '#1e3c50')
    fig.suptitle('Ma trận nhầm lẫn trên holdout synthetic A — nhãn một người soạn',fontsize=12);fig.tight_layout();fig.savefig(dest/'confusion.png',dpi=180);plt.close(fig)
    doc=Document();doc.styles['Normal'].font.name='Arial';doc.styles['Normal'].font.size=Pt(10)
    for section in doc.sections:section.top_margin=Cm(1.8);section.bottom_margin=Cm(1.8)
    doc.add_heading('TurnGuard — Dữ liệu và đánh giá phần A',0)
    doc.add_paragraph('Bản 0.5 · Nhãn dự thảo, chờ hai người rà soát · Không huấn luyện lại mô hình B bằng bộ holdout này.')
    doc.add_heading('1. Dữ liệu và nguồn gốc',1)
    doc.add_paragraph('300 hội thoại synthetic: 120 train/24 family, 80 validation/16 family, 100 holdout/20 family. Mỗi family có năm biến thể. Tình huống gồm diễn đạt gián tiếp, phủ định, lời kể, tài khoản thiếu/khác/trùng, đổi ý, đính chính và hội thoại dài. Dữ liệu do cùng một trợ lý phát triển project soạn; chưa có gán nhãn độc lập bởi con người.')
    doc.add_paragraph(f"Holdout có {report['test_prefixes']} prefix, {report['unknown_outcomes']} hội thoại outcome unknown. Outcome unknown bị loại khỏi mẫu số FPR/recall theo hội thoại. Nhãn prefix vẫn được đánh giá theo nhãn dự thảo của người soạn.")
    doc.add_heading('2. Phương pháp đánh giá',1)
    doc.add_paragraph('Đóng băng SHA256 bundle B trước khi ghi corpus A. Không fit lại mô hình, chọn ngưỡng hay calibration trong lần đánh giá. Đối chiếu baseline retuned, context hybrid và GRU trên cùng prefix và metadata theo thời điểm. Báo cáo Macro-F1, từng lớp/nhóm, cảnh báo đầu tiên, NLL/Brier/ECE và bootstrap theo family. Các ước lượng vẫn có giới hạn do số family ít và biến thể phụ thuộc.')
    table=doc.add_table(rows=1,cols=6);table.style='Light Shading Accent 1'
    for c,t in zip(table.rows[0].cells,['Mô hình','Macro-F1','Báo nhầm','Bỏ sót','Trước bằng chứng','Độ trễ TB']):c.text=t
    for name,row in models.items():
        m=row['metrics'];values=[name,f"{m['prefix_macro_f1']:.4f}",f"{m['benign_false_alarms']}/{m['benign_conversations']}",f"{m['missed_scam']}/{m['scam_conversations']}",str(m['premature_scam_alerts']),str(m['mean_delay_after_evidence'])]
        for c,t in zip(table.add_row().cells,values):c.text=t
    doc.add_heading('3. Kết quả và giới hạn',1)
    doc.add_picture(str(dest/'confusion.png'),width=Inches(6.1))
    for name,row in models.items():
        doc.add_paragraph(f"{name}: khoảng bootstrap family 95% Macro-F1 = {row['family_bootstrap']['macro_f1_percentile_95']}; Wilson FPR = {row['benign_fpr_wilson_95']}. Đây là khoảng mô tả trên synthetic, chưa phải hiệu quả quần thể.")
        worst=sorted(row['groups'].items(),key=lambda item:item[1]['accuracy'])[:5]
        doc.add_paragraph('Nhóm cần xem lại: '+ '; '.join(f"{g}: accuracy {m['accuracy']:.1%} trên {m['prefixes']} prefix" for g,m in worst)+'.')
    doc.add_paragraph('GRU giảm bỏ sót so với hai đối chứng trên bộ này nhưng vẫn có báo nhầm và cảnh báo sớm. Không có một mô hình thống trị mọi tiêu chí. Không dùng điểm holdout để đổi ứng viên/ngưỡng rồi tiếp tục gọi cùng bộ là test giữ riêng. Các lỗi chi tiết được giữ ở errors.jsonl.')
    doc.add_heading('4. Hướng dẫn nhãn và hai người rà soát',1)
    doc.add_paragraph('Hướng dẫn đầy đủ nằm ở docs/TurnGuard_A_Huong_dan_gan_nhan.md. Hai phiếu CSV được xuất trống cùng prefix quan sát, không kèm nhãn dự thảo hoặc dự đoán. Hai người điền nhãn/lý do/bằng chứng riêng; công cụ kiểm tra đủ task, reviewer khác nhau và bằng chứng không ở tương lai, sau đó xuất đồng thuận/kappa và bất đồng.')
    doc.add_paragraph('Không tạo số liệu đồng thuận hoặc danh tính người gán nhãn giả. Trạng thái thực tế hiện tại: pending_two_reviewers. Việc phân xử cần nhãn cuối, lượt bằng chứng, người quyết định và lý do; chỉ sau khi đầy đủ mới xuất corpus dual-reviewed. Kết cục kịch bản vẫn là thông tin do người soạn cung cấp, không phải xác minh thực tế.')
    doc.add_heading('5. Trạng thái bàn giao',1)
    for text in ['Đã có: 300 hội thoại theo family, provenance/hash, hướng dẫn nhãn, phiếu và công cụ review/phân xử, đánh giá ba mô hình đóng băng, biểu đồ/lỗi/báo cáo.','Cần người thật: hai người gán nhãn chéo và phân xử; dữ liệu do người viết độc lập giữ riêng cho đánh giá cuối. Chưa có khảo sát chuyên gia/người dùng thật.','Mô hình B và dữ liệu gốc được giữ nguyên. Bộ A mới không tự được thêm vào train hoặc vào nội dung demo của người dùng.']:doc.add_paragraph(text)
    doc.save(dest/'TurnGuard_A_Du_lieu_va_danh_gia.docx')
    (dest/'completion.json').write_text(json.dumps({'data_and_tools':'implemented_and_tested','human_dual_annotation':'pending','independently_authored_holdout':'pending','source':'single_assistant_authored_synthetic','model_refit':False},indent=2))
    print(dest/'TurnGuard_A_Du_lieu_va_danh_gia.docx')

if __name__=='__main__':run()
