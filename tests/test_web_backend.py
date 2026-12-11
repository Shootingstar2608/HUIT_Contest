"""API/revision/storage/queue contracts, plus deterministic model failures."""
import json,time,threading
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from turnguard.evidence import analyze
from web.backend.main import create_app
from web.backend.database import Database
from web.backend.jobs import Jobs,QueueFull

class FakeModel:
    def __init__(self,entered=None,release=None):self.entered=entered;self.release=release;self.seen=[]
    def status(self):return {'model_version':'test','architecture':'fixture'}
    def predict_many(self,samples):
        self.seen.extend(samples)
        if self.entered:self.entered.set();assert self.release.wait(5)
        return [{**analyze(s),'probabilities':{'INSUFFICIENT':.1,'VERIFY':.1,'HIGH_RISK':.8},'model_version':'test','model_sha256':'fixture','threshold':.5,'evidence_label':analyze(s)['label'],'explanation_scope':'fixture'} for s in samples]


def ready(client):
    for _ in range(100):
        status=client.get('/api/model/status').json()
        if status['state']!='loading':return status
        time.sleep(.01)
    raise AssertionError('Model never initialized')

@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path/'db.sqlite3',FakeModel)) as c:
        assert ready(c)['state']=='ready';yield c


def create(client,text='Chào bạn'):
    r=client.post('/api/conversations',json={'title':'Phiên thử','messages':[{'speaker':'other','text':text}]});assert r.status_code==201,r.text;return r.json()


def done(client,aid):
    for _ in range(200):
        job=client.get('/api/analyses/'+aid).json()
        if job['status'] not in ('queued','running'):return job
        time.sleep(.01)
    raise AssertionError('Job never completed')


def test_crud_analysis_export_and_persistence(tmp_path):
    path=tmp_path/'persist.sqlite3'
    with TestClient(create_app(path,FakeModel)) as c:
        ready(c);item=create(c,'Gửi mã OTP cho tôi.');cid=item['id']
        aid=c.post(f'/api/conversations/{cid}/analyses',json={'expected_revision':1}).json()['id']
        job=done(c,aid);assert job['status']=='succeeded';assert job['result']['current']['label']=='HIGH_RISK'
        exported=c.get(f'/api/conversations/{cid}/export').json()
        preview=c.post('/api/import/preview',json={'text':json.dumps(exported)});assert preview.status_code==200
        assert preview.json()['messages'][0]['text']=='Gửi mã OTP cho tôi.'
        renamed=c.patch(f'/api/conversations/{cid}',json={'title':'Tên mới','expected_revision':1}).json()
        assert renamed['revision']==1 and renamed['analyses'][0]['status']=='succeeded'
    with TestClient(create_app(path,FakeModel)) as c:
        assert c.get('/api/conversations/'+cid).json()['title']=='Tên mới'
        assert c.get('/api/analyses/'+aid).json()['result']==job['result']
        assert c.delete('/api/conversations/'+cid).status_code==204
        assert c.get('/api/analyses/'+aid).status_code==404
        with c.app.state.db.connect() as db:
            for table in ('messages','facts','analyses'):assert db.execute(f'SELECT count(*) FROM {table}').fetchone()[0]==0


def test_revision_conflict_and_stale_result_during_inference(tmp_path):
    entered=threading.Event();release=threading.Event()
    with TestClient(create_app(tmp_path/'db',lambda:FakeModel(entered,release))) as c:
        ready(c);item=create(c);cid=item['id']
        aid=c.post(f'/api/conversations/{cid}/analyses',json={'expected_revision':1}).json()['id']
        try:
            assert entered.wait(2)
            changed=c.patch(f'/api/conversations/{cid}/messages/1',json={'expected_revision':1,'speaker':'user','text':'Tôi sửa tin'});assert changed.status_code==200
            assert changed.json()['revision']==2
            conflict=c.post(f'/api/conversations/{cid}/messages',json={'expected_revision':1,'speaker':'other','text':'outdated'});assert conflict.status_code==409
        finally:release.set()
        for _ in range(100):
            job=c.get('/api/analyses/'+aid).json()
            if job['result']:break
            time.sleep(.01)
        assert job['status']=='superseded'
        latest=c.get('/api/conversations/'+cid).json();assert latest['messages'][0]['text']=='Tôi sửa tin'
        assert job['snapshot']['messages'][0]['text']=='Chào bạn'


def test_metadata_availability_and_delete_reindex(client):
    c=create(client);cid=c['id']
    c=client.post(f'/api/conversations/{cid}/messages',json={'expected_revision':1,'speaker':'other','text':'Nhờ gửi tiền'}).json()
    c=client.post(f'/api/conversations/{cid}/facts',json={'expected_revision':2,'available_at_turn':2,'sender_account':'1111222233','source':'user_input'}).json()
    assert c['revision']==3
    bad=client.post(f'/api/conversations/{cid}/facts',json={'expected_revision':3,'available_at_turn':3,'sender_account':'12345678','source':'user_input'});assert bad.status_code==422
    aid=client.post(f'/api/conversations/{cid}/analyses',json={'expected_revision':3}).json()['id'];assert done(client,aid)['status']=='succeeded'
    seen=client.app.state.jobs.model.seen
    assert seen[0]['transaction_events']==[] and seen[1]['transaction_events'][0]['available_at_turn']==2
    c=client.delete(f'/api/conversations/{cid}/messages/1?expected_revision=3').json()
    assert c['messages'][0]['turn_id']==1 and c['transaction_events'][0]['available_at_turn']==1
    c=client.delete(f'/api/conversations/{cid}/messages/1?expected_revision=4').json()
    assert c['messages']==[] and c['transaction_events']==[]
    assert client.post(f'/api/conversations/{cid}/analyses',json={'expected_revision':5}).status_code==422


@pytest.mark.parametrize('text',['không có vai người nói','Ngân hàng: hello','{"messages":[{"speaker":"bank","text":"a"}]}','{bad json'])
def test_import_invalid_roles_or_json(client,text):assert client.post('/api/import/preview',json={'text':text}).status_code==422


def test_import_multiline_preview_role_edit_and_annotations_stripped(client):
    payload='Đối phương: Tôi chuyển nhầm tiền.\n  Bạn xem giúp nhé.\nTôi: Tôi sẽ kiểm tra.'
    preview=client.post('/api/import/preview',json={'text':payload});assert preview.status_code==200
    p=preview.json();assert len(p['messages'])==2 and '\n' in p['messages'][0]['text']
    p['messages'][0]['speaker']='user';assert client.post('/api/conversations',json=p).status_code==201
    text=json.dumps({'history':[{'turn_id':1,'speaker':'other','text':'a','prefix_label':'HIGH_RISK'}],'outcome':'scam'})
    p=client.post('/api/import/preview',json={'text':text}).json();assert 'prefix_label' not in p['messages'][0]


def test_queue_bounds_dedup_and_model_retry(tmp_path):
    entered=threading.Event();release=threading.Event();db=Database(tmp_path/'q.db')
    from web.backend.contracts import ConversationInput
    item=db.create(ConversationInput(messages=[{'speaker':'other','text':'a'}]));second=db.create(ConversationInput(messages=[{'speaker':'other','text':'b'}]))
    jobs=Jobs(db,lambda:FakeModel(entered,release),capacity=1)
    for _ in range(100):
        if jobs.status()['state']=='ready':break
        time.sleep(.01)
    try:
        job=jobs.submit(item['id'],1);assert entered.wait(1)
        with pytest.raises(QueueFull):jobs.submit(second['id'],1)
    finally:release.set();jobs.shutdown()
    assert db.analysis(job['id'])['status']=='succeeded'
    def fail():raise RuntimeError('missing weights')
    with TestClient(create_app(tmp_path/'f.db',fail)) as c:
        assert ready(c)['state']=='failed';item=create(c)
        assert c.post(f"/api/conversations/{item['id']}/analyses",json={'expected_revision':1}).status_code==503
        c.app.state.jobs.factory=FakeModel
        assert c.post('/api/model/retry').status_code==200
        assert ready(c)['state']=='ready'


def test_job_dedup_and_restart_recovers_interrupted_state(client,tmp_path):
    db=client.app.state.db;item=create(client)
    a,new=db.enqueue(item['id'],1);b,new2=db.enqueue(item['id'],1)
    assert new and not new2 and a['id']==b['id']
    Database(db.path)
    assert db.analysis(a['id'])['status']=='failed'


def test_local_origin_guard_and_validation(client):
    assert client.post('/api/conversations',json={},headers={'Origin':'https://unrelated.example'}).status_code==403
    assert client.get('/api/health',headers={'Host':'unrelated.example'}).status_code==400
    assert client.post('/api/conversations',json={'messages':[{'speaker':'other','text':''}]}).status_code==422
    assert client.get('/api/conversations/missing').status_code==404


def test_single_process_lease_prevents_resetting_another_workers_jobs(tmp_path):
    from web.backend.database import InstanceLock
    path=tmp_path/'lease.db'
    with InstanceLock(path):
        with pytest.raises(RuntimeError,match='tiến trình'): 
            with InstanceLock(path):pass
    with InstanceLock(path):pass
