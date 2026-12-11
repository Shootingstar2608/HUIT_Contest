"""Local, single-user FastAPI service and production React host."""
from contextlib import asynccontextmanager
from pathlib import Path
import os
from fastapi import FastAPI,HTTPException,Request,Query
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import ValidationError
from turnguard.schema import ROOT
from .contracts import ConversationInput,ReplaceInput,Rename,Revision,AddMessage,Message,AddFact,PasteInput,parse_transcript
from .database import Database,Missing,Conflict,InstanceLock
from .jobs import Jobs,ModelUnavailable,QueueFull


def create_app(db_path=None,model_factory=None,frontend=None):
    @asynccontextmanager
    async def lifespan(app):
        path=db_path or os.environ.get('TURNGUARD_DB',str(ROOT/'.runtime/turnguard.sqlite3'))
        with InstanceLock(path):
            app.state.db=Database(path)
            app.state.jobs=Jobs(app.state.db,model_factory)
            try:yield
            finally:app.state.jobs.shutdown()
    app=FastAPI(title='TurnGuard Local Workspace',version='0.6.0',lifespan=lifespan)
    from .demo import router as demo_router
    app.include_router(demo_router)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','[::1]','testserver'])

    @app.middleware('http')
    async def local_origin(request,call_next):
        origin=request.headers.get('origin')
        allowed={str(request.base_url).rstrip('/'),'http://127.0.0.1:5173','http://localhost:5173'}
        if request.method not in ('GET','HEAD','OPTIONS') and origin and origin not in allowed:
            return JSONResponse(status_code=403,content={'detail':'Nguồn yêu cầu không được phép'})
        response=await call_next(request)
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='same-origin'
        if request.url.path.startswith('/api/'):response.headers['Cache-Control']='no-store'
        return response

    for cls,code in ((Missing,404),(Conflict,409),(ModelUnavailable,503),(QueueFull,429)):
        def make_handler(status):
            async def handler(request,exc):return JSONResponse(status_code=status,content={'detail':str(exc)})
            return handler
        app.add_exception_handler(cls,make_handler(code))

    @app.exception_handler(ValueError)
    async def value_error(request,exc):return JSONResponse(status_code=422,content={'detail':str(exc)})

    @app.get('/api/health')
    def health():return {'status':'ok','mode':'local_single_user','model_state':app.state.jobs.status()['state']}

    @app.get('/api/model/status')
    def model_status():return app.state.jobs.status()

    @app.post('/api/model/retry')
    def retry():return app.state.jobs.retry()

    @app.get('/api/conversations')
    def list_conversations():return app.state.db.list()

    @app.post('/api/conversations',status_code=201)
    def create(payload:ConversationInput):return app.state.db.create(payload)

    @app.post('/api/import/preview')
    def preview(payload:PasteInput):return parse_transcript(payload.text).model_dump()

    @app.get('/api/conversations/{cid}')
    def get(cid:str):return app.state.db.get(cid)

    @app.patch('/api/conversations/{cid}')
    def rename(cid:str,payload:Rename):
        db=app.state.db
        with db.connect() as conn:
            conn.execute('BEGIN IMMEDIATE');current=db._get(conn,cid)
            if current['revision']!=payload.expected_revision:raise Conflict('Hội thoại đã thay đổi. Hãy tải lại.')
            from .database import now
            conn.execute('UPDATE conversations SET title=?,updated_at=? WHERE id=?',(payload.title,now(),cid))
        return db.get(cid)

    @app.put('/api/conversations/{cid}')
    def replace(cid:str,payload:ReplaceInput):
        def change(data):data.update(payload.model_dump(exclude={'expected_revision'}))
        return app.state.db.update(cid,payload.expected_revision,change)

    @app.post('/api/conversations/{cid}/messages')
    def append(cid:str,payload:AddMessage):
        return app.state.db.update(cid,payload.expected_revision,lambda d:d['messages'].append(payload.model_dump(exclude={'expected_revision'})))

    @app.patch('/api/conversations/{cid}/messages/{turn}')
    def edit(cid:str,turn:int,payload:AddMessage):
        def change(data):
            if not 1<=turn<=len(data['messages']):raise Missing('Không tìm thấy tin nhắn')
            data['messages'][turn-1]=payload.model_dump(exclude={'expected_revision'})
        return app.state.db.update(cid,payload.expected_revision,change)

    @app.delete('/api/conversations/{cid}/messages/{turn}')
    def delete_message(cid:str,turn:int,expected_revision:int=Query(ge=1)):
        def change(data):
            if not 1<=turn<=len(data['messages']):raise Missing('Không tìm thấy tin nhắn')
            data['messages'].pop(turn-1)
            data['transaction_events']=[{**f,'available_at_turn':f['available_at_turn']-int(f['available_at_turn']>turn)} for f in data['transaction_events'] if f['available_at_turn']!=turn]
        return app.state.db.update(cid,expected_revision,change)

    @app.post('/api/conversations/{cid}/facts')
    def fact(cid:str,payload:AddFact):
        return app.state.db.update(cid,payload.expected_revision,lambda d:d['transaction_events'].append(payload.model_dump(exclude={'expected_revision'})))

    @app.delete('/api/conversations/{cid}/facts/{fid}')
    def delete_fact(cid:str,fid:str,expected_revision:int=Query(ge=1)):
        current=app.state.db.get(cid)
        index=next((i for i,f in enumerate(current['transaction_events']) if f['id']==fid),None)
        if index is None:raise Missing('Không tìm thấy thông tin tài khoản')
        return app.state.db.update(cid,expected_revision,lambda d:d['transaction_events'].pop(index))

    @app.delete('/api/conversations/{cid}',status_code=204)
    def delete(cid:str):app.state.db.delete(cid)

    @app.post('/api/conversations/{cid}/analyses',status_code=202)
    def analyze(cid:str,payload:Revision):return app.state.jobs.submit(cid,payload.expected_revision)

    @app.get('/api/analyses/{aid}')
    def analysis(aid:str):return app.state.db.analysis(aid)

    @app.get('/api/conversations/{cid}/export')
    def export(cid:str):
        c=app.state.db.get(cid)
        result={'format':'turnguard.workspace.v1','conversation':{'title':c['title'],'revision':c['revision'],'messages':[{k:m[k] for k in ('turn_id','speaker','text')} for m in c['messages']],'transaction_events':[{k:f[k] for k in ('available_at_turn','sender_account','source')} for f in c['transaction_events']]},'analyses':c['analyses']}
        return JSONResponse(content=result,headers={'Content-Disposition':f'attachment; filename="turnguard-{cid[:8]}.json"'})

    build=Path(frontend or ROOT/'web/frontend/dist')
    if (build/'assets').is_dir():app.mount('/assets',StaticFiles(directory=build/'assets'),name='assets')
    @app.get('/')
    def index():
        if not (build/'index.html').is_file():raise HTTPException(503,'Chưa có frontend build. Xem hướng dẫn chạy web.')
        return FileResponse(build/'index.html')
    return app

app=create_app()
