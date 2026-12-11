"""Promote only the frozen qualified language artifact, with an atomic rollback copy.

No training or threshold fitting happens here. A failed gate leaves the old alias.
"""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,os,shutil
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run():
    report=ROOT/'reports/language_v2';r=json.loads((report/'evaluation.json').read_text());p=json.loads((report/'protocol.json').read_text());f=json.loads((report/'candidate_frozen.json').read_text())
    if not r['eligible_for_release'] or not all(r['release_gates'].values()):raise RuntimeError('Release gates failed; current model retained')
    import xml.etree.ElementTree as ET
    tests=ET.parse(report/'tests.xml').getroot()
    suites=list(tests.iter('testsuite'))
    if sum(int(s.get('tests','0')) for s in suites)<99 or any(int(s.get('failures','0'))+int(s.get('errors','0')) for s in suites):raise RuntimeError('Required Python checks missing or failed')
    for folder,count in (('browser-regression',14),('browser-demo',13),('browser-language',4)):
        check=json.loads((report/folder/'result.json').read_text())
        if check['passed']!=count or check['browser_errors']:raise RuntimeError('Browser checks missing or failed: '+folder)
    a=r['audit'];assert a['candidate']['high_risk_misses']<=a['baseline']['high_risk_misses'],'Audit miss regression'
    candidate=ROOT/'models/turnguard_language_v2_candidate.joblib';alias=ROOT/'models/turnguard_b_v0_3.joblib';manifest=ROOT/'models/turnguard_b_manifest.json'
    if sha(candidate)!=f['sha256']:raise RuntimeError('Frozen candidate hash mismatch')
    for name,digest in p['source_hashes'].items():
        if sha(ROOT/'turnguard'/name)!=digest:raise RuntimeError('Training source changed: '+name)
    if sha(alias)==sha(candidate):print('Already released',f['sha256']);return
    if sha(alias)!=p['old_model_sha256']:raise RuntimeError('Current model changed since training; refusing overwrite')
    backup=ROOT/'models/language_archive'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');backup.mkdir(parents=True)
    shutil.copy2(alias,backup/alias.name);shutil.copy2(manifest,backup/manifest.name)
    metadata={'version':'0.4.1-language','architecture':'causal_gru_language_blend','feature_schema':'temporal-v2-401-context58','input_normalization':'vi-conservative-v1','encoder':json.loads((ROOT/'models/encoder_manifest.json').read_text()),'bundle':{'path':'models/turnguard_b_v0_3.joblib','sha256':f['sha256'],'status':'Qualified synthetic language adaptation; independent human/real-data evaluation pending','default_model_modified':False},'threshold':f['threshold'],'temperature':f['temperature'],'language_adaptation':f['selected'],'previous_model_sha256':p['old_model_sha256'],'rollback_directory':str(backup.relative_to(ROOT)),'test_files_opened':[],'qualification':{'known_qa_passed':r['qa']['passed'],'known_qa_total':r['qa']['total'],'release_gates':r['release_gates'],'audit_risk_misses_no_increase':True},'scope':r['scope'],'evaluation':'reports/language_v2/evaluation.json','warning':'Known QA and the 36 previously reported examples are now training regressions; do not report them as unseen evaluation.'}
    pending=alias.with_suffix('.pending.joblib');shutil.copy2(candidate,pending);os.replace(pending,alias)
    temporary=manifest.with_suffix('.pending.json');temporary.write_text(json.dumps(metadata,ensure_ascii=False,indent=2));os.replace(temporary,manifest)
    (report/'release.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2));print(json.dumps(metadata,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
