"""Frozen-policy development diagnostics, family bootstrap and invariants.

No threshold fitting, no reading test. Intervals on selected development data
are descriptive; they are not estimates of independent generalization.
"""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
import json
import numpy as np
from sklearn.metrics import f1_score,classification_report
from .experiment import flatten
from .model_b_data import build_development
from .model_b_experiment import partition_validation,metrics,digest,save_json
from .model_b_service import ModelBService
from .schema import ROOT,LABELS,read_jsonl


def wilson(events,total):
    if not total:return None
    z=1.959963984540054;p=events/total;d=1+z*z/total
    center=(p+z*z/(2*total))/d;radius=z*np.sqrt(p*(1-p)/total+z*z/(4*total*total))/d
    return [max(0.,float(center-radius)),min(1.,float(center+radius))]


def family_bootstrap(truth,pred,metadata,repetitions=500,seed=2026):
    groups=defaultdict(list)
    for i,m in enumerate(metadata):groups[m['family_id']].append(i)
    family_ids=sorted(groups);rng=np.random.default_rng(seed);scores=[]
    truth=np.asarray(truth);pred=np.asarray(pred)
    for _ in range(repetitions):
        idx=np.concatenate([groups[k] for k in rng.choice(family_ids,len(family_ids),replace=True)])
        scores.append(f1_score(truth[idx],pred[idx],labels=list(LABELS),average='macro',zero_division=0))
    return {'macro_f1_percentile_95':list(map(float,np.percentile(scores,[2.5,97.5]))),'family_count':len(groups),'repetitions':repetitions,'seed':seed}


def run():
    dest=ROOT/'reports/model_b';report=json.loads((dest/'evaluation.json').read_text())
    original=partition_validation(read_jsonl(ROOT/'data/splits/validation.jsonl'));dev=build_development()
    rows=original['policy']+dev['policy'];x,y,meta,_=flatten(rows)
    results={}
    for name in ('baseline_retuned','context_hybrid','causal_gru'):
        service=ModelBService(ROOT/f'models/turnguard_b_{name}.joblib',cache_size=0)
        output=[]
        for start in range(0,len(x),64):output.extend(service.predict_many(x[start:start+64]))
        pred=[r['label'] for r in output];stats=metrics(y,meta,pred)
        groups={}
        for scenario in sorted({m['scenario'] for m in meta}):
            idx=[i for i,m in enumerate(meta) if m['scenario']==scenario]
            groups[scenario]={'prefixes':len(idx),'accuracy':float(np.mean([y[i]==pred[i] for i in idx]))}
        invariants=[]
        # Score every case in both single/batch modes and with annotations and
        # future metadata added. Changing unavailable fields must do nothing.
        probes=x[::max(1,len(x)//12)][:12]
        batch=service.predict_many(probes)
        singles=[service.predict(s) for s in probes]
        for i,(s,a,b) in enumerate(zip(probes,batch,singles)):
            changed=deepcopy(s);changed['outcome']='scam';changed['label']='HIGH_RISK'
            changed['history'][-1]['prefix_label']='HIGH_RISK'
            changed['transaction_events'].append({'available_at_turn':len(s['history'])+1,'sender_account':'9999888877','source':'future'})
            c=service.predict(changed)
            invariants.append({'probe':i,'single_batch_same_label':a['label']==b['label'],'single_batch_max_probability_difference':max(abs(a['probabilities'][k]-b['probabilities'][k]) for k in LABELS),'future_and_annotation_invariant':a['label']==c['label'] and np.allclose(list(a['probabilities'].values()),list(c['probabilities'].values()),atol=1e-6)})
        results[name]={'model_sha256':service.model_sha256,'policy':stats,'per_class':classification_report(y,pred,labels=list(LABELS),output_dict=True,zero_division=0),'groups':groups,'uncertainty':{**family_bootstrap(y,pred,meta),'benign_fpr_wilson_95':wilson(stats['benign_false_alarms'],stats['benign_conversations']),'recall_wilson_95':wilson(stats['detected_scam'],stats['scam_conversations']),'note':'Wilson assumes independent conversations although variants share families; family bootstrap is also given. Post-selection development intervals are descriptive.'},'invariants':invariants}
        if not all(r['single_batch_same_label'] and r['single_batch_max_probability_difference']<1e-5 and r['future_and_annotation_invariant'] for r in invariants):raise RuntimeError(f'Causal/batch invariant failed for {name}')
    result={'scope':'Frozen-policy development diagnosis only; no test opened; no independent generalization claims','models':results,'evaluation_sha256':digest(dest/'evaluation.json')}
    save_json(dest/'robustness.json',result)
    for name,row in results.items():print(name,'policy F1',row['policy']['prefix_macro_f1'],'family-bootstrap',row['uncertainty']['macro_f1_percentile_95'])
    return result


if __name__=='__main__':run()
