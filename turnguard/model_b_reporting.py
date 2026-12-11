"""Build a measured B handoff, validating frozen artifacts and test evidence."""
from __future__ import annotations
import csv
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from docx import Document
from docx.shared import Cm,Pt
from .model_b_experiment import digest,save_json,partition_validation
from .model_b_data import build_development
from .model_b_features import STATE_NAMES,SIGNALS
from .model_b_service import ModelBService
from .experiment import flatten
from .schema import ROOT,read_jsonl,write_jsonl


def parameter_count(model):
    if hasattr(model,'estimators'):return sum(parameter_count(m) for m in model.estimators)
    if hasattr(model,'weights_'):return sum(a.size for a in model.weights_.values())
    if hasattr(model,'classifier_'):return model.classifier_.coef_.size+model.classifier_.intercept_.size
    return None


def run():
    dest=ROOT/'reports/model_b'
    load=lambda name:json.loads((dest/name).read_text())
    report=load('evaluation.json');qa=load('qualification.json');latency=load('latency.json');stability=load('seed_stability.json');robust=load('robustness.json');test_run=load('test_run.json')
    suite=ET.parse(dest/'tests.xml').getroot()
    tests=sum(int(x.get('tests',0)) for x in suite.iter('testsuite'))
    failures=sum(int(x.get('failures',0))+int(x.get('errors',0)) for x in suite.iter('testsuite'))
    if not tests or failures or test_run['returncode']!=0:raise RuntimeError('Full test suite must pass')
    name=report['release']['architecture'];service=ModelBService(expected_sha256=report['release']['sha256'])
    if service.bundle['architecture']!=name or not qa['models'][name]['blocking_passed']:raise RuntimeError('Release qualification mismatch')
    if digest(ROOT/'models/turnguard.joblib')!=report['protocol']['baseline_sha256']:raise RuntimeError('Default v0.2 unexpectedly changed')
    for filename,expected in test_run['source_sha256'].items():
        if digest(ROOT/filename)!=expected:raise RuntimeError('Source changed after tests: '+filename)
    timing=next(row for row in latency['results'] if row['architecture']==name)
    if timing['model_sha256']!=service.model_sha256 or robust['models'][name]['model_sha256']!=service.model_sha256:raise RuntimeError('Benchmark/diagnostics are stale')
    for filename,expected in report['protocol']['source_sha256'].items():
        if digest(ROOT/'turnguard'/filename)!=expected:raise RuntimeError('Training source changed: '+filename)
    rows=[]
    for architecture,item in report['models'].items():
        for part in ('selection','policy'):
            if part not in item:continue
            s=item[part]
            rows.append(dict(model=architecture,partition=part,prefix_macro_f1=s['prefix_macro_f1'],balanced_subset_macro_f1=s['balanced_subset_macro_f1'],short_macro_f1=s['subset_macro_f1'].get('short_phrase_holdout'),b_development_macro_f1=s['subset_macro_f1'].get('b_development_challenges'),benign_false_alarms=s['benign_false_alarms'],benign_conversations=s['benign_conversations'],missed_scam=s['missed_scam'],scam_conversations=s['scam_conversations'],premature_scam_alerts=s['premature_scam_alerts'],threshold=s.get('threshold',item.get('threshold'))))
    with (dest/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    original=partition_validation(read_jsonl(ROOT/'data/splits/validation.jsonl'))
    dev=build_development();x,y,meta,_=flatten(original['selection']+dev['selection']);errors=[]
    for architecture in ('baseline_retuned','context_hybrid','causal_gru'):
        candidate=ModelBService(ROOT/f'models/turnguard_b_{architecture}.joblib',cache_size=0)
        # Selection errors use the threshold selected on selection before
        # calibration, matching architecture_selection.json exactly.
        estimator=candidate.model.estimator
        from .models import labels_from_proba
        p=estimator.predict_proba(x);pred=labels_from_proba(list(estimator.classes_),p,report['models'][architecture]['selection']['threshold'])
        for sample,truth,m,label in zip(x,y,meta,pred):
            if label!=truth:errors.append(dict(model=architecture,partition='selection',**m,prediction=label,sample=sample))
    write_jsonl(dest/'selection_errors.jsonl',errors)
    manifest=dict(version=service.bundle['version'],architecture=name,feature_schema=service.bundle['feature_schema'],encoder=service.bundle['encoder'],bundle=report['release'],threshold=service.threshold,temperature=service.model.temperature,default_model_sha256=report['protocol']['baseline_sha256'],trainable_parameter_count=parameter_count(service.model.estimator),qualification=report['qualification'],blind_test_pending=True,tests={'passed':tests,'junit':'reports/model_b/tests.xml','source_manifest':'reports/model_b/test_run.json'},latency=timing,gru_variant=stability['selected_variant'],runtime_source_sha256={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'turnguard').glob('*.py')},integration={'module':'turnguard.model_b_service','class':'ModelBService','initialize_once_per_process':True,'methods':['predict(sample)','predict_many(samples)','warmup()','status()','clear_cache()'],'limits':service.status()['limits'],'verify_hash':'Pass expected_sha256 from this manifest; load trusted joblib only','schema_notes':['History turn IDs are integers starting from 1, roles user/other, nonempty text.','Transaction metadata requires a source and available_at_turn; future metadata is ignored.','Annotations are removed. Input revisions produce different cache keys.','The AI label is learned; evidence_label is separate and never overrides it.','Warm the encoder once; probabilities are development scores, not real-world fraud probability.','B release alias retains the v0_3 filename for existing C imports; actual bundle version is 0.4.0-b.']})
    save_json(ROOT/'models/turnguard_b_manifest.json',manifest)
    selected=report['models'][name];q=qa['models'][name];r=robust['models'][name]
    sections=[
      ('Kết quả bàn giao',[
        f"Mô hình: {name}, phiên bản {service.bundle['version']}, biến thể GRU {stability['selected_variant']}. Đạt {q['passed_cases']}/{q['total_cases']} ca QA, gồm 6 kiểm tra bắt buộc về OTP, phủ định, trích dẫn, vai và thứ tự xác minh.",
        'Giữ nguyên mô hình v0.2 làm đối chứng và ứng dụng Streamlit của C. B bàn giao lớp suy luận local, bundle và manifest. Không tự thay web hoặc mở tập test riêng của A.',
        'Tất cả số liệu là kết quả phát triển trên synthetic. Ca QA đã biết lỗi và các ví dụ B được thiết kế để sửa lỗi; không phải test mù hay bằng chứng tổng quát ngoài thực tế.',
        f"Policy có Macro-F1 {selected['policy']['prefix_macro_f1']:.4f}; báo nhầm {selected['policy']['benign_false_alarms']}/{selected['policy']['benign_conversations']}; bỏ sót {selected['policy']['missed_scam']}/{selected['policy']['scam_conversations']}; cảnh báo trước bằng chứng {selected['policy']['premature_scam_alerts']}. Các lỗi không bị ẩn khi điểm selection cao.",
      ]),
      ('B1 — Hybrid và trạng thái yêu cầu',[
        'Bốn nhánh: TF-IDF toàn lịch sử, TF-IDF ba lượt gần nhất, E5 theo vai/độ gần và bằng chứng thời gian. Bổ sung trạng thái yêu cầu còn hiệu lực/đã rút lại và tương tác từ chối xác minh với tài khoản khác; 58 chiều cấu trúc thay cho 38.',
        f"Đã so sánh {len(report['protocol']['candidate_grid'])} cấu hình C, trọng số semantic/evidence/recent; cấu hình được chọn: {report['selected_context_config']}.",
        'Trạng thái chỉ là đặc trưng cho mô hình học; không có luật ghi đè nhãn AI. Dữ liệu train B có trọng số hội thoại gấp 3 và được ghi rõ trong protocol.',
        'ablations.json bỏ từng nhánh và fit lại trên train; same_data_control.json fit lại kiến trúc v0.2 trên đúng dữ liệu và trọng số mới để phân biệt tác dụng dữ liệu với thay đổi kiến trúc.',
      ]),
      ('B2 — GRU theo diễn tiến và nhiều seed',[
        'Tin nhắn E5 384 chiều + vai 2 + vị trí 1 + trạng thái đang có hiệu lực 14 tạo frame 401 chiều. Chiếu 96, GRU 64, ghép trạng thái cuối, lớp 48 và ba logits. Encoder E5 giữ nguyên.',
        f"Đã chạy các seed {[s['seed'] for s in stability['runs']]}; chọn epoch bằng selection. So sánh seed đơn tốt nhất với ba tỷ lệ trung bình xác suất đã chốt trước; dùng trung bình nếu thứ hạng selection bằng hoặc tốt hơn. Biến thể cuối: {stability['selected_variant']}.",
        'Ba seed chỉ đo độ nhạy khởi tạo trên cùng một cách chia tập. Chưa có nhiều cách chia dữ liệu hay đánh giá trên dữ liệu thật.',
      ]),
      ('B3 — Calibration, ngưỡng và giới hạn đánh giá',[
        f"Số hội thoại theo tập: {report['protocol']['partition_counts']}. Phần train, selection, calibration, policy không trùng family. Thư viện B bổ sung: {report['protocol']['authored_development']['counts']}.",
        'Selection chọn kiến trúc/siêu tham số/early stopping; calibration fit nhiệt độ; policy quyết định nhận calibration và chọn ngưỡng. Validation cũ đã được dùng trước đó; các phần này đều là dữ liệu phát triển.',
        f"T cuối = {service.model.temperature:.4f}; ngưỡng = {service.threshold:.3f}; calibration được nhận: {selected['calibration']['accepted_on_policy']}. NLL, Brier và ECE có trong evaluation.json.",
        f"Khoảng bootstrap family 95% cho Macro-F1 policy: {r['uncertainty']['macro_f1_percentile_95']}; Wilson FPR: {r['uncertainty']['benign_fpr_wilson_95']}. Đây là khoảng mô tả trên dữ liệu đã tham gia chọn chính sách, không phải bảo đảm hiệu quả quần thể.",
        'Không sử dụng test của A để chọn mô hình. Khi có test giữ riêng mới, A cần đánh giá đúng hash đã đóng băng, không đưa lỗi test trở lại B rồi giữ tên test mù.',
      ]),
      ('B4 — Tốc độ, cache và hợp đồng tích hợp',[
        'Cache kết quả có giới hạn, trả bản sao riêng và khóa khi suy luận; khóa cache gắn toàn bộ đầu vào quan sát và phiên bản bundle. Batch gộp mẫu trùng, kiểm tra dạng xác suất và từ chối input lỗi rõ ràng.',
        'Có warmup/status/clear_cache và kiểm tra SHA256 tùy chọn lúc nạp bundle. Giới hạn 256 lượt, 8.000 ký tự mỗi tin, 120.000 ký tự mỗi hội thoại và batch 64. Encoder giới hạn 256 token mỗi tin; đây là hạn chế của biểu diễn, không bảo đảm hiểu toàn bộ tin dài.',
        f"Nạp bundle {timing['bundle_load_seconds']:.3f}s; lần đầu 8 lượt chưa có embedding {timing['first_uncached_8_turn_prediction_seconds']:.3f}s. Phép đo tách response-cache, feature-warm không dùng response-cache và một tin mới chưa có embedding; hội thoại 8/16/32/128 lượt.",
        'Phép đo là microbenchmark local CPU trong tiến trình riêng, không phải tải web nhiều người dùng. Kết quả response-cache không so trực tiếp với v0.3 chưa có cache này.',
      ]),
      ('Kiểm thử và các bước còn lại',[
        f"Toàn bộ bộ kiểm thử: {tests} test đạt. Bao gồm kiểm thử mô hình/encoder thật, đơn-batch, nhiều luồng, sửa tin, cache bounded, hash bundle, phủ định, vai, dữ liệu tương lai và serialization. JUnit và hash mã nguồn nằm cạnh báo cáo.",
        'robustness.json lưu kết quả từng lớp/nhóm, bootstrap theo family và kiểm tra bất biến. qualification.json giữ từng ca QA và xác suất, kể cả ca thất bại. errors_and_disagreements.jsonl và selection_errors.jsonl giữ lỗi và bất đồng với bằng chứng.',
        'Người C tích hợp ModelBService một lần mỗi tiến trình rồi warmup; hiển thị label của AI và evidence_label riêng. Người A vẫn cần test độc lập và gán nhãn chéo. Phần B không thể thay thế hai công việc này bằng synthetic hoặc unit test.',
      ]),
    ]
    headers=['Mô hình','Tập','Macro-F1','Báo nhầm','Bỏ sót','Trước bằng chứng']
    table=[[row['model'],row['partition'],f"{row['prefix_macro_f1']:.4f}",f"{row['benign_false_alarms']}/{row['benign_conversations']}",f"{row['missed_scam']}/{row['scam_conversations']}",str(row['premature_scam_alerts'])] for row in rows]
    qa_headers=['Ca QA','Nhóm','Nhãn mong đợi','Kết quả','Đạt']
    qa_rows=[[c['id'],c['group'],'/'.join(c['expected']),c['result']['label'],str(c['passed'])] for c in q['cases']]
    time_headers=['Số lượt','Cache median ms','Feature-warm median/p95 ms','Tin mới median/p95 ms']
    time_rows=[[str(t['observed_turns']),f"{t['warm_median_ms']:.3f}",f"{t['feature_warm_median_ms']:.2f}/{t['feature_warm_p95_ms']:.2f}",f"{t['new_message_median_ms']:.2f}/{t['new_message_p95_ms']:.2f}"] for t in timing['timings']]
    def html_table(h,rows):return '<table><tr>'+''.join('<th>'+escape(v)+'</th>' for v in h)+'</tr>'+''.join('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</table>'
    doc=Document();doc.styles['Normal'].font.name='Arial';doc.styles['Normal'].font.size=Pt(10)
    for sec in doc.sections:sec.top_margin=Cm(1.8);sec.bottom_margin=Cm(1.8)
    doc.add_heading('TurnGuard — Nâng cấp và kiểm thử phần B',0)
    html='<h1>TurnGuard — Nâng cấp và kiểm thử phần B</h1>'
    def add_table(h,rows):
        t=doc.add_table(rows=1,cols=len(h));t.style='Light Shading Accent 1'
        for c,v in zip(t.rows[0].cells,h):c.text=v
        for row in rows:
            for c,v in zip(t.add_row().cells,row):c.text=v
    add_table(headers,table);html+=html_table(headers,table)
    for title,paras in sections:
        doc.add_heading(title,1);html+='<h2>'+escape(title)+'</h2>'
        for para in paras:doc.add_paragraph(para);html+='<p>'+escape(para)+'</p>'
    doc.add_heading('Toàn bộ QA phát triển',1);add_table(qa_headers,qa_rows);html+='<h2>Toàn bộ QA phát triển</h2>'+html_table(qa_headers,qa_rows)
    doc.add_heading('Độ trễ CPU',1);add_table(time_headers,time_rows);html+='<h2>Độ trễ CPU</h2>'+html_table(time_headers,time_rows)
    code='from turnguard.model_b_service import ModelBService\nservice = ModelBService(expected_sha256="<hash trong manifest>")\nservice.warmup()\nresult = service.predict({"history": [{"turn_id": 1, "speaker": "other", "text": "Bạn gửi OTP cho tôi."}]})\nprint(result["label"], result["probabilities"])'
    doc.add_heading('Ví dụ tích hợp',1);doc.add_paragraph(code);html+='<h2>Ví dụ tích hợp</h2><pre>'+escape(code)+'</pre>'
    doc.save(dest/'TurnGuard_B_Ket_qua_va_ban_giao.docx')
    (dest/'report.html').write_text('<!doctype html><html lang="vi"><meta charset="utf-8"><title>TurnGuard B</title><style>body{font:16px/1.65 system-ui;max-width:1100px;margin:32px auto;padding:20px;color:#183042}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #ccd6de;padding:8px;text-align:left}th{background:#eef8fa}pre{white-space:pre-wrap;background:#f0f4f7;padding:16px}</style>'+html+'</html>',encoding='utf-8')
    print(f'B handoff written: {name}; QA {q["passed_cases"]}/{q["total_cases"]}; tests {tests}')


if __name__=='__main__':run()
