import json,time
from io import BytesIO
from zipfile import ZipFile
from fastapi.testclient import TestClient
from web.backend.main import create_app
from web.backend.demo import catalog
from test_web_backend import FakeModel,ready

def test_catalog_exports_and_imports(tmp_path):
    with TestClient(create_app(tmp_path/'db',FakeModel)) as c:
        rows=c.get('/api/demo/catalog').json();assert len(rows)>1600
        assert len(set(r['id'] for r in rows))==len(rows)
        for row in rows:
            assert 'conversation' not in row
            assert 'test' not in row['source'].lower()
        z=ZipFile(BytesIO(c.get('/api/demo/download').content))
        assert len([n for n in z.namelist() if n.startswith('demo-')])==len(rows)
        for name in z.namelist():
            if name.startswith('demo-'):
                from web.backend.contracts import parse_transcript
                payload=parse_transcript(z.read(name).decode());assert len(payload.messages)>0
        first=rows[0]['id'];assert c.get('/api/demo/'+first).json()['turns']==rows[0]['turns']
        data=c.get('/api/demo/'+first+'/download').json()
        assert c.post('/api/import/preview',json={'text':json.dumps(data)}).status_code==200
        assert c.get('/api/demo/missing').status_code==404
        assert c.get('/api/conversations').json()==[]

def test_prefix_only_and_no_mutation(tmp_path):
    fake=FakeModel()
    with TestClient(create_app(tmp_path/'db',lambda:fake)) as c:
        ready(c)
        row=next(r for r in catalog().values() if r['conversation']['transaction_events'] and r['conversation']['transaction_events'][0]['available_at_turn']>1)
        identifier=row['id'];n=len(row['conversation']['messages'])
        for t in (1,n,2):
            fake.seen.clear()
            r=c.post('/api/demo/'+identifier+'/replay',json={'turn':t});assert r.status_code==200,r.text
            assert r.json()['turn']==t and len(r.json()['timeline'])==t
            for i,s in enumerate(fake.seen,1):
                assert len(s['history'])==i
                assert all(e['available_at_turn']<=i for e in s['transaction_events'])
                assert all(set(m)=={'speaker','text','turn_id'} for m in s['history'])
        for t in (0,n+1,True,'1'):
            assert c.post('/api/demo/'+identifier+'/replay',json={'turn':t}).status_code==422
        assert c.get('/api/conversations').json()==[]

def test_not_ready_and_foreign_origin(tmp_path):
    import threading
    release=threading.Event()
    def factory():release.wait(3);return FakeModel()
    try:
        with TestClient(create_app(tmp_path/'db',factory)) as c:
            identifier=next(iter(catalog()))
            assert c.post('/api/demo/'+identifier+'/replay',json={'turn':1}).status_code==503
            assert c.post('/api/demo/'+identifier+'/replay',json={'turn':1},headers={'Origin':'https://example.com'}).status_code==403
            release.set()
    finally:release.set()


def test_long_replay_respects_model_batch_limit(tmp_path):
    class BoundedModel(FakeModel):
        def predict_many(self,samples):
            assert len(samples)<=64
            return super().predict_many(samples)
    with TestClient(create_app(tmp_path/'db',BoundedModel)) as c:
        ready(c)
        row=next(r for r in catalog().values() if len(r['conversation']['messages'])>64)
        turns=len(row['conversation']['messages'])
        response=c.post('/api/demo/'+row['id']+'/replay',json={'turn':turns})
        assert response.status_code==200,response.text
        assert len(response.json()['timeline'])==turns
