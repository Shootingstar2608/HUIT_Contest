"""Create a reproducible local source/build bundle; models are opt-in."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[1]

def run(include_models=False):
    dest=ROOT/'dist';dest.mkdir(exist_ok=True);output=dest/('TurnGuard_Web_v0_6_1_with_models.zip' if include_models else 'TurnGuard_Web_v0_6_1.zip')
    paths=[]
    for folder in ('turnguard','web/backend','web/frontend/src','web/frontend/dist','docs'):
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.docx',))
    paths.extend(ROOT/p for p in ('run_web.py','requirements.txt','requirements-tested.txt','pyproject.toml','README.md','web/frontend/package.json','web/frontend/package-lock.json','web/frontend/tsconfig.json','web/frontend/vite.config.ts','web/frontend/index.html','web/__init__.py'))
    paths.extend(p for p in (ROOT/'scripts').glob('*.py') if p.name in ('prepare_encoder.py','web_browser_check.py','web_load_check.py','package_web.py','build_demo_catalog.py','web_demo_browser_check.py','release_language_model.py','web_language_browser_check.py'))
    if include_models:
        paths.extend(p for p in (ROOT/'models/semantic_encoder').rglob('*') if p.is_file())
        paths.extend(ROOT/'models'/name for name in ('encoder_manifest.json','turnguard_b_v0_3.joblib','turnguard_b_manifest.json'))
    manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        for name in manifest:z.write(ROOT/name,name)
        z.writestr('PACKAGE_MANIFEST.json',json.dumps({'files':manifest,'includes_models':include_models,'scope':'Local single-user build; no user data/database/secrets included'},indent=2))
    print(output);return output

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--include-models',action='store_true');a=p.parse_args();run(a.include_models)
