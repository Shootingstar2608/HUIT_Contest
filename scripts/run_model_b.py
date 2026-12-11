"""Reproduce B only: never regenerate A data or replace C's default model.

Run from project root: .venv/bin/python scripts/run_model_b.py
A previous run is archived before any candidate/report is overwritten.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def run():
    dest=ROOT/'reports/model_b';stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    baseline=ROOT/'models/turnguard.joblib';baseline_sha=sha(baseline)
    inputs={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'data/splits/train.jsonl',ROOT/'data/splits/validation.jsonl']}
    archive=ROOT/'reports/model_b_archive'/stamp;archive.mkdir(parents=True)
    if dest.exists():shutil.copytree(dest,archive/'reports')
    for p in (ROOT/'models').glob('turnguard_b*'):
        if p.is_file():shutil.copy2(p,archive/p.name)
    dest.mkdir(exist_ok=True)
    env={**os.environ,'OPENBLAS_NUM_THREADS':'4','OMP_NUM_THREADS':'4','TOKENIZERS_PARALLELISM':'false'}
    steps=[]
    for module in ('model_b_experiment','model_b_qualification','model_b_robustness','model_b_benchmark'):
        print('Running',module,flush=True)
        with (dest/(module+'.log')).open('w') as log:
            process=subprocess.run([sys.executable,'-m','turnguard.'+module],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        steps.append({'module':module,'returncode':process.returncode})
        if process.returncode:raise RuntimeError('Failed '+module+'; inspect '+str(dest/(module+'.log')))
    source_paths=list((ROOT/'turnguard').glob('*.py'))+list((ROOT/'tests').glob('*.py'))+[ROOT/'scripts/run_model_b.py']
    hashes={str(p.relative_to(ROOT)):sha(p) for p in source_paths}
    with (dest/'tests.log').open('w') as log:
        process=subprocess.run([sys.executable,'-m','pytest','-q','--junitxml='+str(dest/'tests.xml')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    (dest/'test_run.json').write_text(json.dumps({'returncode':process.returncode,'source_sha256':hashes,'created_at':datetime.now(timezone.utc).isoformat()},indent=2))
    if process.returncode:raise RuntimeError('Tests failed; inspect reports/model_b/tests.log')
    subprocess.run([sys.executable,'-m','turnguard.model_b_reporting'],cwd=ROOT,env=env,check=True)
    assert sha(baseline)==baseline_sha,'Default model changed'
    assert all(sha(ROOT/p)==expected for p,expected in inputs.items()),'A data changed'
    (dest/'run.json').write_text(json.dumps({'completed_at':datetime.now(timezone.utc).isoformat(),'archive':str(archive.relative_to(ROOT)),'steps':steps,'baseline_sha256':baseline_sha,'input_sha256':inputs,'test_files_evaluated':[]},indent=2))
    print('B completed; default model and A inputs unchanged. Archive:',archive,flush=True)

if __name__=='__main__':
    # A failed verification must not replace the previously handed-off alias.
    previous={p:p.read_bytes() if p.exists() else None for p in (ROOT/'models/turnguard_b_v0_3.joblib',ROOT/'models/turnguard_b_manifest.json')}
    try:run()
    except BaseException:
        for path,content in previous.items():
            if content is None:
                if path.exists():path.unlink()
            else:
                temp=path.with_suffix(path.suffix+'.rollback');temp.write_bytes(content);os.replace(temp,path)
        raise
