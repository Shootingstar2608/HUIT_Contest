"""Blinded labeling packets, genuine two-reviewer imports and adjudication."""
import argparse,csv,json,hashlib
from pathlib import Path
from sklearn.metrics import cohen_kappa_score
from .schema import LABELS,read_jsonl

FIELDS=['conversation_id','turn','speaker','text','reviewer_id','label','evidence_turn_ids','rationale']


def export_packets(rows,dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    entries=[dict(conversation_id=c['conversation_id'],turn=m['turn_id'],speaker=m['speaker'],text=m['text'],reviewer_id='',label='',evidence_turn_ids='',rationale='') for c in rows for m in c['messages'] if c['split'] in ('validation','test')]
    for name in ('reviewer_1.csv','reviewer_2.csv'):
        with (dest/name).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(entries)
    # The full prefix and observable account facts accompany each task. Gold
    # drafts, scenario names, outcomes and model predictions are not exported.
    observations=[]
    from .schema import prefix
    for c in rows:
        if c['split'] in ('validation','test'):
            for m in c['messages']:observations.append(dict(conversation_id=c['conversation_id'],turn=m['turn_id'],observation=prefix(c,m['turn_id'])))
    (dest/'contexts.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in observations))
    (dest/'status.json').write_text(json.dumps({'status':'pending','reviewers_completed':0,'note':'Blank packets are not independent annotations. Fill by two different people, then import.'},indent=2))


def load_labels(path,expected):
    result={};identities=set()
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            try:key=(row['conversation_id'],int(row['turn']))
            except (ValueError,KeyError) as e:raise ValueError('Mã hội thoại/lượt không hợp lệ') from e
            if key not in expected or key in result:raise ValueError('Thiếu/trùng/không rõ task trong phiếu nhãn')
            if row['text']!=expected[key]['text'] or row['speaker']!=expected[key]['speaker']:raise ValueError('Nội dung phiếu đã bị đổi')
            label=row['label'].strip();reviewer=row['reviewer_id'].strip()
            if label not in (*LABELS,'UNRESOLVED') or not reviewer or not row['rationale'].strip():raise ValueError('Cần reviewer_id, nhãn hợp lệ và lý do cho mọi lượt')
            ids=[int(x.strip()) for x in row['evidence_turn_ids'].split(',') if x.strip()]
            if any(t<1 or t>key[1] for t in ids):raise ValueError('Bằng chứng tham chiếu lượt tương lai')
            if label in ('VERIFY','HIGH_RISK') and not ids:raise ValueError('Nhãn cần xác minh/rủi ro phải ghi lượt bằng chứng')
            identities.add(reviewer);result[key]={**row,'label':label,'evidence_turn_ids':ids}
    if set(result)!=set(expected) or len(identities)!=1:raise ValueError('Mỗi phiếu phải hoàn chỉnh và chỉ có một reviewer')
    return result,next(iter(identities))


def compare(packet_dir,first,second,output):
    packet_dir=Path(packet_dir);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    expected={}
    for item in read_jsonl(packet_dir/'contexts.jsonl'):
        expected[(item['conversation_id'],item['turn'])]=item['observation']['history'][-1]
    a,ida=load_labels(first,expected);b,idb=load_labels(second,expected)
    if ida==idb:raise ValueError('Cần hai người gán nhãn khác nhau')
    keys=sorted(expected);resolved=[k for k in keys if a[k]['label']!='UNRESOLVED' and b[k]['label']!='UNRESOLVED']
    disagreements=[]
    for k in keys:
        if a[k]['label']!=b[k]['label'] or 'UNRESOLVED' in (a[k]['label'],b[k]['label']) or a[k]['evidence_turn_ids']!=b[k]['evidence_turn_ids']:
            disagreements.append({'conversation_id':k[0],'turn':k[1],'reviewer_1_label':a[k]['label'],'reviewer_2_label':b[k]['label'],'reviewer_1_evidence':a[k]['evidence_turn_ids'],'reviewer_2_evidence':b[k]['evidence_turn_ids'],'adjudicated_label':'','evidence_turn_ids':[],'adjudicator_id':'','reason':''})
    kappa=float(cohen_kappa_score([a[k]['label'] for k in resolved],[b[k]['label'] for k in resolved],labels=list(LABELS))) if resolved and len({a[k]['label'] for k in resolved}|{b[k]['label'] for k in resolved})>1 else None
    report={'status':'adjudication_pending' if disagreements else 'review_agreement_complete','reviewer_ids':[ida,idb],'tasks':len(keys),'resolved_pairs':len(resolved),'label_agreement':sum(a[k]['label']==b[k]['label'] for k in resolved)/len(resolved) if resolved else None,'cohen_kappa':kappa,'disagreement_count':len(disagreements),'source_sha256':{str(p):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (first,second)},'scope':'Human review of assistant-authored synthetic data; not independently sourced real-world evaluation'}
    (output/'agreement.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    (output/'disagreements.json').write_text(json.dumps(disagreements,ensure_ascii=False,indent=2))
    # Preserve every submitted annotation; no automatic majority/adjudication.
    (output/'submitted_labels.json').write_text(json.dumps({'reviewer_1':list(a.values()),'reviewer_2':list(b.values())},ensure_ascii=False,indent=2))
    return report

def finalize(corpus_path,review_output,adjudication_path,output_path):
    import copy
    review_output=Path(review_output)
    report=json.loads((review_output/'agreement.json').read_text())
    submitted=json.loads((review_output/'submitted_labels.json').read_text())
    index=lambda rows:{(r['conversation_id'],int(r['turn'])):r for r in rows}
    a=index(submitted['reviewer_1']);b=index(submitted['reviewer_2'])
    disagreements=json.loads((review_output/'disagreements.json').read_text())
    adjudications=index(json.loads(Path(adjudication_path).read_text()))
    expected={(r['conversation_id'],r['turn']) for r in disagreements}
    if set(adjudications)!=expected:raise ValueError('Phải phân xử đầy đủ và đúng các lượt bất đồng')
    labels={}
    for key in a:
        if key in expected:
            r=adjudications[key];label=r.get('adjudicated_label');evidence=r.get('evidence_turn_ids');person=r.get('adjudicator_id','').strip();reason=r.get('reason','').strip()
            if label not in LABELS or not person or not reason or not isinstance(evidence,list):raise ValueError('Phân xử cần nhãn, người quyết định, lượt bằng chứng và lý do')
        else:
            label=a[key]['label'];evidence=a[key]['evidence_turn_ids'];reason=a[key]['rationale']+' / '+b[key]['rationale']
        if any(type(t) is not int or not 1<=t<=key[1] for t in evidence) or (label in ('VERIFY','HIGH_RISK') and not evidence):raise ValueError('Bằng chứng phân xử không hợp lệ')
        labels[key]=(label,evidence,reason)
    rows=copy.deepcopy(read_jsonl(Path(corpus_path)))
    actual={(c['conversation_id'],m['turn_id']) for c in rows if c['split'] in ('validation','test') for m in c['messages']}
    if actual!=set(labels):raise ValueError('Corpus không khớp các task đã review')
    for c in rows:
        if c['split'] not in ('validation','test'):continue
        for m in c['messages']:
            label,evidence,reason=labels[(c['conversation_id'],m['turn_id'])]
            m.update(prefix_label=label,evidence_turn_ids=evidence,label_rationale=reason,annotation_status='dual_reviewed_with_adjudication')
        c['annotation_status']='dual_reviewed_with_adjudication'
        c['first_high_evidence_turn']=next((m['turn_id'] for m in c['messages'] if m['prefix_label']=='HIGH_RISK'),None)
        c['outcome_source']='Original authored scenario, not independently verified real-world outcome'
    from .schema import write_jsonl,validate
    validate(rows);write_jsonl(Path(output_path),rows)
    report.update(status='review_complete',reviewed_output=str(output_path),scope='Dual-reviewed prefix labels on assistant-authored synthetic scenarios; not independently sourced real-world evaluation')
    (review_output/'review_complete.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--packets',type=Path,required=True);p.add_argument('--reviewer-1',type=Path,required=True);p.add_argument('--reviewer-2',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--corpus',type=Path);p.add_argument('--adjudication',type=Path);p.add_argument('--reviewed-output',type=Path);args=p.parse_args()
    print(json.dumps(compare(args.packets,args.reviewer_1,args.reviewer_2,args.output),ensure_ascii=False,indent=2))
    if args.corpus:
        if not args.adjudication or not args.reviewed_output:p.error('Finalization needs --adjudication and --reviewed-output')
        print(json.dumps(finalize(args.corpus,args.output,args.adjudication,args.reviewed_output),ensure_ascii=False,indent=2))
