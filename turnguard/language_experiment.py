"""Reproducible language adaptation with a frozen, one-shot synthetic audit.

Original test/A holdout are never read. Audit cannot select a model or threshold.
"""
from pathlib import Path
from datetime import datetime,timezone
import copy,hashlib,json,time
import joblib,numpy as np
from scipy.special import softmax
from sklearn.metrics import f1_score,confusion_matrix
from .schema import ROOT,LABELS,read_jsonl
from .experiment import flatten
from .model_b_data import build_development
from .model_b_experiment import partition_validation,choose_threshold,rank_metrics,metrics,save_json,digest
from .models import labels_from_proba
from .model_b_models import TemperatureClassifier,fit_temperature
from .model_b_qualification import cases as qualification
from .language import normalize_observation,NormalizedEstimator,ProbabilityBlend,VERSION
from .language_data import build
from .language_training import adapt_gru
from .semantic import ensure_embeddings,semantic_text,persist_cache

def simple(y,p):
    benign=[i for i,v in enumerate(y) if v=='INSUFFICIENT'];risk=[i for i,v in enumerate(y) if v=='HIGH_RISK']
    return {'count':len(y),'matched':sum(a==b for a,b in zip(y,p)),'macro_f1':float(f1_score(y,p,labels=list(LABELS),average='macro',zero_division=0)),'benign_false_alarms':sum(p[i]=='HIGH_RISK' for i in benign),'benign_count':len(benign),'high_risk_misses':sum(p[i]!='HIGH_RISK' for i in risk),'high_risk_count':len(risk),'confusion_matrix':confusion_matrix(y,p,labels=list(LABELS)).tolist()}

def probabilities(model,x):
    rows=[]
    for start in range(0,len(x),64):rows.extend(model.predict_proba(x[start:start+64]))
    return np.array(rows)

def run():
    dest=ROOT/'reports/language_v2';dest.mkdir(parents=True,exist_ok=True)
    if (dest/'candidate_frozen.json').exists():raise FileExistsError('A frozen run already exists. Use a new run directory; do not tune on opened audit.')
    begin=time.perf_counter();bundle=joblib.load(ROOT/'models/turnguard_b_v0_3.joblib');base=bundle['models']['turnguard'];threshold=bundle['thresholds']['turnguard']
    rows=build();new={k:[r for r in rows if r['partition']==k] for k in ('train','selection','calibration','audit')}
    validation=partition_validation(read_jsonl(ROOT/'data/splits/validation.jsonl'));bdev=build_development()
    original={k:flatten(validation[k]+bdev[k]) for k in validation}
    train=flatten(read_jsonl(ROOT/'data/splits/train.jsonl')+bdev['train'])
    family_sets={k:{r['family_id'] for r in part} for k,part in new.items()}
    assert all(not a&b for i,a in enumerate(family_sets.values()) for b in list(family_sets.values())[i+1:])
    from .model_b_features import observed_key
    canonical_sets={k:{observed_key(normalize_observation(r['sample'])) for r in part} for k,part in new.items()}
    overlaps={a+' / '+b:len(canonical_sets[a]&canonical_sets[b]) for i,a in enumerate(new) for b in list(new)[i+1:]}
    if any(overlaps.values()):raise ValueError('Canonical sample overlap between partitions: '+str(overlaps))
    protocol={'created_at':datetime.now(timezone.utc).isoformat(),'run':'language-v2; v1 audit retained as diagnostics and excluded from this audit', 'known_regression_training':'Known QA <=8 turns and 36 previously reported cases are training material, never independent evaluation', 'scope':'Single-author synthetic adaptation/development and family-held-out synthetic audit; not human independent labels or real-world robustness','old_model_sha256':digest(ROOT/'models/turnguard_b_v0_3.joblib'),'seed':20261211,'normalizer':VERSION,'new_counts':{k:len(v) for k,v in new.items()},'canonical_cross_partition_overlap':overlaps,'test_files_opened':[],'fit_policy':{'train':'old train + authored train only; E5 frozen; GRU warm-started','selection':'checkpoint + blend weight; known QA as release eligibility','calibration':'temperature and risk threshold','audit':'opened once only after artifact frozen; cannot affect candidate selection'},'release_gates':{'old_policy_macro_f1_max_drop':.01,'old_policy_fpr_no_increase':True,'old_policy_recall_no_drop':True,'known_qa_all_pass':True,'audit_macro_f1_min':.85,'audit_macro_f1_min_improvement':.05,'audit_benign_fpr_max':.05},'source_hashes':{n:digest(ROOT/'turnguard'/n) for n in ('language.py','language_data.py','language_training.py','language_experiment.py')}}
    save_json(dest/'protocol.json',protocol)
    for part in new:
        (dest/(part+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in new[part]))
    tx=list(train[0])+[r['sample'] for r in new['train']];ty=list(train[1])+[r['expected'] for r in new['train']]
    old_weights=train[3].copy()
    for i,m in enumerate(train[2]):
        if m['scenario'].startswith('bdev_'):old_weights[i]*=3.
    weights=np.concatenate([old_weights,np.full(len(new['train']),4.)])
    known=json.loads((ROOT/'reports/language/known_36_before.json').read_text())['rows']
    regressions=[{'sample':q['sample'],'expected':'VERIFY' if q['id'].startswith('withdraw_') else q['expected'][0]} for q in qualification() if len(q['sample']['history'])<=8]
    regressions.extend({'sample':r['sample'],'expected':r['expected']} for r in known)
    tx.extend(r['sample'] for r in regressions);ty.extend(r['expected'] for r in regressions);weights=np.concatenate([weights,np.full(len(regressions),10.)])
    sx=list(original['selection'][0])+[r['sample'] for r in new['selection']];sy=list(original['selection'][1])+[r['expected'] for r in new['selection']]
    split=len(original['selection'][0]);nst=len(new['selection'])
    # Warm all train/selection/calibration embeddings. Audit content is not encoded here.
    warm=tx+sx+list(original['calibration'][0])+[r['sample'] for r in new['calibration']]
    ensure_embeddings([semantic_text(m['text']) for s in warm for m in normalize_observation(s)['history']]);persist_cache()
    def score(proba,classes):
        pred=labels_from_proba(classes,proba,threshold)
        old=metrics(sy[:split],original['selection'][2],pred[:split]);lang=simple(sy[split:],pred[split:]);fpr=lang['benign_false_alarms']/max(1,lang['benign_count'])
        rank=(int(old['benign_false_alarm_rate']<=.05 and fpr<=.05),(.5*old['balanced_subset_macro_f1']+.5*lang['macro_f1']),-lang['high_risk_misses'],-old['premature_scam_alerts'])
        return rank,{'old_f1':old['prefix_macro_f1'],'old_fpr':old['benign_false_alarm_rate'],'language_f1':lang['macro_f1'],'language_fpr':fpr,'balanced_subset_macro_f1':rank[1]}
    underlying=base.estimator
    if hasattr(underlying,"estimators"):
        underlying=underlying.estimators[int(np.argmax(underlying.weights or [1]*len(underlying.estimators)))]
    adapted=adapt_gru(underlying,[normalize_observation(s) for s in tx],ty,weights,[normalize_observation(s) for s in sx],score)
    wrapped=NormalizedEstimator(adapted)
    # Fixed grid and known QA; no audit or old policy used for selection.
    qa=qualification();qx=[q['sample'] for q in qa]
    candidates=[];best=None
    for weight in (.25,.5,.75,1.):
        model=ProbabilityBlend(base,wrapped,weight);p=probabilities(model,sx);rank,stats=score(p,list(model.classes_));qp=labels_from_proba(list(model.classes_),probabilities(model,qx),threshold)
        passed=sum(pred in q['expected'] for q,pred in zip(qa,qp));row={'adapted_weight':weight,'qa_passed':passed,'qa_total':len(qa),'selection':stats};candidates.append(row)
        order=(int(passed==len(qa)),*rank)
        if best is None or order>best[0]:best=(order,model,row)
    model=best[1];selected=best[2]
    cx=list(original['calibration'][0])+[r['sample'] for r in new['calibration']];cy=list(original['calibration'][1])+[r['expected'] for r in new['calibration']]
    logits=model.decision_function(cx);cal=fit_temperature(logits,model.classes_,cy);calibrated=TemperatureClassifier(model,cal['temperature'])
    # Tune threshold only on calibration, balancing old and language examples.
    choices=[]
    for temperature in (1.,cal['temperature']):
      trial=TemperatureClassifier(model,temperature)
      qprob=probabilities(trial,qx)
      for t in sorted(set([threshold,*np.arange(.30,.801,.025)])):
        pred=labels_from_proba(list(model.classes_),softmax(logits/temperature,axis=1),float(t));n=len(original['calibration'][0]);old=metrics(cy[:n],original['calibration'][2],pred[:n]);lang=simple(cy[n:],pred[n:]);qa_pred=labels_from_proba(list(model.classes_),qprob,float(t));passed=sum(v in q['expected'] for q,v in zip(qa,qa_pred))
        rank=(int(passed==len(qa)),int(old['benign_false_alarm_rate']<=.05 and lang['benign_false_alarms']==0),.5*old['balanced_subset_macro_f1']+.5*lang['macro_f1'],-old['premature_scam_alerts'],-float(t))
        choices.append((rank,float(t),temperature))
    _,chosen,temperature=max(choices)
    cal['fitted_temperature']=cal['temperature'];cal['temperature']=temperature
    calibrated=TemperatureClassifier(model,temperature)
    updated={**bundle,'models':{'turnguard':calibrated},'thresholds':{'turnguard':chosen},'version':'0.4.1-language','architecture':'causal_gru_language_blend','input_normalization':VERSION,'protocol_sha256':digest(dest/'protocol.json'),'calibration':cal,'language_adaptation':selected,'test_evaluated':False}
    candidate_path=ROOT/'models/turnguard_language_v2_candidate.joblib';joblib.dump(updated,candidate_path,compress=3)
    freeze={'sha256':digest(candidate_path),'selected':selected,'candidates':candidates,'threshold':chosen,'temperature':cal['temperature'],'best_epoch':adapted.best_epoch_,'training_curve':adapted.training_curve_}
    save_json(dest/'candidate_frozen.json',freeze)
    # First audit inference below; no candidate/threshold changes are allowed afterwards.
    ax=[r['sample'] for r in new['audit']];ay=[r['expected'] for r in new['audit']]
    before=labels_from_proba(list(base.classes_),probabilities(base,ax),threshold);after=labels_from_proba(list(calibrated.classes_),probabilities(calibrated,ax),chosen)
    audit={'baseline':simple(ay,before),'candidate':simple(ay,after),'by_variant':{v:{'baseline':simple([r['expected'] for r in new['audit'] if r['variant']==v],[p for r,p in zip(new['audit'],before) if r['variant']==v]),'candidate':simple([r['expected'] for r in new['audit'] if r['variant']==v],[p for r,p in zip(new['audit'],after) if r['variant']==v])} for v in sorted({r['variant'] for r in new['audit']})},'rows':[{**r,'baseline':b,'candidate':a} for r,b,a in zip(new['audit'],before,after)]}
    px,py,pm,_=original['policy'];oldbefore=metrics(py,pm,labels_from_proba(list(base.classes_),probabilities(base,px),threshold));oldafter=metrics(py,pm,labels_from_proba(list(calibrated.classes_),probabilities(calibrated,px),chosen))
    qp=labels_from_proba(list(calibrated.classes_),probabilities(calibrated,qx),chosen);qapassed=sum(p in q['expected'] for p,q in zip(qp,qa))
    gates={'old_policy_macro_f1':oldafter['prefix_macro_f1']>=oldbefore['prefix_macro_f1']-.01,'old_policy_fpr':oldafter['benign_false_alarm_rate']<=oldbefore['benign_false_alarm_rate'],'old_policy_recall':oldafter['conversation_recall']>=oldbefore['conversation_recall'],'known_qa':qapassed==len(qa),'audit_macro_f1':audit['candidate']['macro_f1']>=.85,'audit_improvement':audit['candidate']['macro_f1']>=audit['baseline']['macro_f1']+.05,'audit_benign_fpr':audit['candidate']['benign_false_alarms']/max(1,audit['candidate']['benign_count'])<=.05}
    report={'scope':protocol['scope'],'freeze':freeze,'audit':audit,'old_policy':{'baseline':oldbefore,'candidate':oldafter},'qa':{'passed':qapassed,'total':len(qa),'failures':[q['id'] for q,p in zip(qa,qp) if p not in q['expected']]},'release_gates':gates,'eligible_for_release':all(gates.values()),'elapsed_seconds':time.perf_counter()-begin}
    save_json(dest/'evaluation.json',report);persist_cache()
    print(json.dumps({k:v for k,v in report.items() if k not in ('freeze','audit','old_policy')},ensure_ascii=False,indent=2),flush=True)
    print('AUDIT',audit['baseline'],audit['candidate'],flush=True)
if __name__=='__main__':run()
