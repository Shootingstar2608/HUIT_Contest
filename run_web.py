"""Start the local production web. Frontend build is served by FastAPI."""
import argparse,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--port',type=int,default=8000);parser.add_argument('--database',type=Path);args=parser.parse_args()
    if not (ROOT/'web/frontend/dist/index.html').is_file():parser.error('Chưa có frontend build: cd web/frontend && npm ci && npm run build')
    if not 1024<=args.port<=65535:parser.error('Port phải từ 1024 đến 65535')
    if args.database:os.environ['TURNGUARD_DB']=str(args.database.resolve())
    print(f'TurnGuard: http://127.0.0.1:{args.port}\nDữ liệu lưu cục bộ. Giữ terminal này để chạy web.',flush=True)
    import uvicorn
    uvicorn.run('web.backend.main:app',host='127.0.0.1',port=args.port,workers=1)

if __name__=='__main__':main()
