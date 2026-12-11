"""Evaluate frozen candidates once on provisional A holdout, without fitting."""
from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
import argparse,hashlib,json,csv
import numpy as np
from sklearn.metrics import f1_score,classification_report
from .schema import ROOT,read_jsonl,LABELS,validate,write_jsonl
from .experiment import flatten
from .model_b_service import ModelBService
from .model_b_experiment import metrics,probability_metrics
from .model_b_robustness import family_bootstrap,wilson


def run(reviewed_corpus=None,output=None):
    data=ROOT/'data/person_a';dest=Path(output or ROOT/'reports/person_a');dest.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((data/'manifest.json').read_text())
    splits={s:read_jsonl(data/f'{s}.jsonl') for s in ('train','validation','test')}
    if reviewed_corpus:
        reviewed=read_jsonl(Path(reviewed_corpus))
        if any(c.get('annotation_status')!='dual_reviewed_with_adjudication' for c in reviewed if c['split'] in ('validation','test')):raise ValueError('Corpus chưa được review và phân xử đầy đủ')
        splits={s:[c for c in reviewed if c['split']==s] for s in ('train','validation','test')}
    validate(sum(splits.values(),[]))
    families={s:{r['family_id'] for r in rows} for s,rows in splits.items()}
    assert not families['train']&families['test'] and not families['validation']&families['test']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(ROOT/'models/turnguard_b_v0_3.joblib')==manifest['model_frozen_sha256'],'Model changed after corpus freeze'
    x,y,meta,w=flatten(splits['test']);models={};errors=[]
    for name in ('baseline_retuned','context_hybrid','causal_gru'):
        path=ROOT/f'models/turnguard_b_{name}.joblib';service=ModelBService(path,cache_size=0);output=[]
        for start in range(0,len(x),64):output.extend(service.predict_many(x[start:start+64]))
        pred=[r['label'] for r in output];stats=metrics(y,meta,pred)
        groups={}
        for group in sorted({m['scenario'] for m in meta}):
            idx=[i for i,m in enumerate(meta) if m['scenario']==group]
            groups[group]={'prefixes':len(idx),'accuracy':float(np.mean([y[i]==pred[i] for i in idx])),'macro_f1':float(f1_score([y[i] for i in idx],[pred[i] for i in idx],labels=list(LABELS),average='macro',zero_division=0))}
        models[name]={'model_sha256':service.model_sha256,'version':service.bundle['version'],'threshold':service.threshold,'metrics':stats,'probability_metrics':probability_metrics(np.asarray([[r['probabilities'][k] for k in LABELS] for r in output]),list(LABELS),y,w),'per_class':classification_report(y,pred,labels=list(LABELS),zero_division=0,output_dict=True),'groups':groups,'family_bootstrap':family_bootstrap(y,pred,meta),'benign_fpr_wilson_95':wilson(stats['benign_false_alarms'],stats['benign_conversations'])}
        for s,truth,m,p in zip(x,y,meta,pred):
            if truth!=p:errors.append(dict(model=name,**m,prediction=p,sample=s))
    report={'created_at':datetime.now(timezone.utc).isoformat(),'scope':'Provisional single-author synthetic holdout. Same assistant designed data/code; no independent human labels; no population effectiveness claims. No tuning or retraining in this evaluation.','annotation_status':'dual_reviewed_with_adjudication' if reviewed_corpus else 'pending_two_human_reviewers','data_manifest':manifest,'evaluated_corpus_sha256':sha(Path(reviewed_corpus)) if reviewed_corpus else sha(data/'test.jsonl'),'test_conversations':len(splits['test']),'test_prefixes':len(x),'unknown_outcomes':sum(c['outcome']=='unknown' for c in splits['test']),'family_split_audit':{s:len(v) for s,v in families.items()},'models':models}
    if reviewed_corpus:report['scope']='Dual-reviewed prefix labels on assistant-authored synthetic holdout. Scenario outcomes remain author-provided. No independently sourced real-world evaluation or model retuning.'
    (dest/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));write_jsonl(dest/'errors.jsonl',errors)
    rows=[dict(model=name,macro_f1=r['metrics']['prefix_macro_f1'],false_alarms=r['metrics']['benign_false_alarms'],benign=r['metrics']['benign_conversations'],missed=r['metrics']['missed_scam'],scam=r['metrics']['scam_conversations'],premature=r['metrics']['premature_scam_alerts'],threshold=r['threshold']) for name,r in models.items()]
    with (dest/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    from html import escape
    table='<table><tr>'+''.join('<th>'+escape(k)+'</th>' for k in rows[0])+'</tr>'+''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row.values())+'</tr>' for row in rows)+'</table>'
    (dest/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>TurnGuard A</title><style>body{font:16px/1.7 system-ui;max-width:1100px;margin:40px auto}table{border-collapse:collapse}td,th{padding:12px;border:1px solid #ddd}</style><h1>Đánh giá bộ A — nhãn dự thảo</h1><p>'+escape(report['scope'])+'</p>'+table+'<p>Cần hai người gán nhãn và phân xử trước khi xem đây là đánh giá nhãn đã xác nhận.</p>',encoding='utf-8')
    assert sha(ROOT/'models/turnguard_b_v0_3.joblib')==manifest['model_frozen_sha256']
    print(json.dumps(rows,ensure_ascii=False,indent=2));return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reviewed-corpus',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.reviewed_corpus and not a.output:p.error('Dùng --output riêng để giữ báo cáo nhãn dự thảo')
    run(a.reviewed_corpus,a.output)
