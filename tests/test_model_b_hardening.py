"""Runtime contracts and causal input checks for the B handoff."""
import copy,json
from concurrent.futures import ThreadPoolExecutor
import joblib
import numpy as np
import pytest
from turnguard import model_b_features as features
from turnguard.model_b_active import active_flags
from turnguard.model_b_data import build_development
from turnguard.model_b_models import ContextHybridClassifier,prepare_context_features
from turnguard.model_b_service import ModelBService,validate_observation
from turnguard.schema import ROOT


def sample(text='Bạn gửi mã OTP cho tôi.',role='other'):
    return {'history':[dict(turn_id=1,speaker=role,text=text)],'transaction_events':[]}

@pytest.mark.parametrize('value',[None,[],{}, {'history':None},{'history':'abc'}, {'history':[None]}, {'history':[dict(turn_id=True,speaker='other',text='a')]}, {'history':[dict(turn_id=1.,speaker='other',text='a')]}, {'history':[dict(turn_id=2,speaker='other',text='a')]},sample(' '*3),sample('a'*8001),{'history':sample()['history'],'transaction_events':None}, {'history':sample()['history'],'transaction_events':[dict(available_at_turn=True,sender_account='12345678',source='user')]}, {'history':sample()['history'],'transaction_events':[dict(available_at_turn=1,sender_account='12345678',source='')]}])
def test_invalid_input_returns_value_error(value):
    with pytest.raises(ValueError):validate_observation(value)


def test_active_refusal_tracks_both_orders_and_withdrawn_requests():
    for messages,want in [(['Đừng gọi ngân hàng.','Bạn cứ gọi ngân hàng, tôi đồng ý.'],False),(['Bạn cứ gọi ngân hàng, tôi đồng ý.','Đừng gọi ngân hàng.'],True)]:
        s={'history':[dict(turn_id=i,speaker='other',text=t) for i,t in enumerate(messages,1)]}
        assert active_flags(s)[0]['avoid_verification']==want
    s=sample();s['history'].append(dict(turn_id=2,speaker='other',text='Đừng gửi mã OTP cho tôi.'))
    active,withdrawn=active_flags(s)
    assert not active['request_otp'] and withdrawn['request_otp']
    # User reporting cannot erase another speaker's request.
    s['history'][-1]['speaker']='user'
    assert active_flags(s)[0]['request_otp']


def test_authored_development_partitions_do_not_overlap():
    parts=build_development();sets=[{r['family_id'] for r in rows} for rows in parts.values()]
    assert all(not a&b for i,a in enumerate(sets) for b in sets[i+1:])
    assert parts==build_development()
    assert all(r['split']!='test' for rows in parts.values() for r in rows)


@pytest.fixture
def service(tmp_path,monkeypatch):
    import hashlib
    def embeds(texts):
        return {t:np.random.default_rng(int.from_bytes(hashlib.sha256(t.encode()).digest()[:8],'little')).normal(size=384).astype('float32') for t in texts}
    monkeypatch.setattr(features,'ensure_embeddings',embeds);features.clear_feature_caches()
    x=[sample('Chào bạn'),sample('Bạn gọi ngân hàng nhé.'),sample()];y=['INSUFFICIENT','VERIFY','HIGH_RISK']
    ext,parts=prepare_context_features(x,{})
    model=ContextHybridClassifier().fit_prepared(ext,parts['train'],y,np.ones(3))
    bundle=dict(models={'turnguard':model},thresholds={'turnguard':.5},encoder=json.loads((ROOT/'models/encoder_manifest.json').read_text()),feature_schema='temporal-v2-401-context58',version='test',architecture='context_hybrid')
    path=tmp_path/'test.joblib';joblib.dump(bundle,path)
    yield ModelBService(path,cache_size=2)
    features.clear_feature_caches()


def test_caches_are_bounded_and_returned_results_are_isolated(service):
    r=service.predict(sample());r['probabilities']['HIGH_RISK']=-5;r['signals'].clear()
    clean=service.predict(sample());assert clean['probabilities']['HIGH_RISK']>=0 and clean['signals']
    for text in ('alpha','beta','gamma'):service.predict(sample(text))
    assert service.status()['cache_entries']==2
    service.clear_cache();assert service.status()['cache_entries']==0


def test_batch_dedup_concurrency_and_permutation_are_equivalent(service):
    x=[sample(),sample('Chào bạn'),sample()]
    expected=[service.predict(s) for s in x];service.clear_cache()
    assert service.predict_many(x)==expected
    assert service.status()['cache_misses']==2
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(service.predict,x*3))==expected*3
    assert service.predict_many(list(reversed(x)))==list(reversed(expected))


def test_future_metadata_and_annotations_do_not_change_prediction(service):
    s=sample();r=service.predict(s);s['label']='VERIFY';s['history'][0]['prefix_label']='VERIFY'
    s['transaction_events']=[dict(available_at_turn=2,sender_account='12345678',source='user_input')]
    assert service.predict(s)==r
    assert service.status()['cache_entries']==1


def test_bundle_hash_and_model_probability_contracts(service,monkeypatch):
    with pytest.raises(ValueError,match='SHA256'):ModelBService(service.path,expected_sha256='bad')
    assert ModelBService(service.path,expected_sha256=service.model_sha256).model_sha256==service.model_sha256
    for p in [np.array([[np.nan,0,1]]),np.array([[.1,.1,.1]]),np.array([[-1,1,1]]),np.zeros((2,3))]:
        service.clear_cache();monkeypatch.setattr(service.model,'predict_proba',lambda x,p=p:p)
        with pytest.raises(RuntimeError,match='xác suất'):service.predict(sample())


def test_batch_size_limits_and_empty_batch(service):
    assert service.predict_many([])==[]
    for value in (None,{},[sample()]*65):
        with pytest.raises(ValueError):service.predict_many(value)


def test_family_bootstrap_and_small_sample_intervals():
    from turnguard.model_b_robustness import wilson,family_bootstrap
    lo,hi=wilson(0,10)
    assert lo==pytest.approx(0) and hi>.25
    assert wilson(0,0) is None
    m=[dict(family_id='a'),dict(family_id='a'),dict(family_id='b')]
    y=['INSUFFICIENT','VERIFY','HIGH_RISK']
    assert family_bootstrap(y,y,m,20)==family_bootstrap(y,y,m,20)
    assert family_bootstrap(y,y,m,20)['family_count']==2


def test_ensemble_class_order_and_roundtrip(tmp_path):
    from turnguard.model_b_models import GRUProbabilityEnsemble
    from sklearn.dummy import DummyClassifier
    a=DummyClassifier(strategy='prior').fit(np.zeros((3,1)),['HIGH_RISK','VERIFY','INSUFFICIENT'])
    b=DummyClassifier(strategy='prior').fit(np.zeros((4,1)),['HIGH_RISK','VERIFY','VERIFY','INSUFFICIENT'])
    ensemble=GRUProbabilityEnsemble([a,b])
    p=ensemble.predict_proba(np.zeros((2,1)))
    assert p.shape==(2,3) and np.allclose(p.sum(axis=1),1)
    assert p[0,1]>p[0,0]
    path=tmp_path/'ensemble.joblib';joblib.dump(ensemble,path)
    assert np.allclose(joblib.load(path).predict_proba(np.zeros((2,1))),p)



def test_release_requires_policy_constraints_as_well_as_qa():
    from turnguard.model_b_qualification import select_candidate
    def stats(score,fpr=0.):
        return dict(benign_false_alarm_rate=fpr,conversation_recall=1.,balanced_subset_macro_f1=score,prefix_macro_f1=score,premature_scam_alerts=0)
    selection={'baseline':stats(.8),'context':stats(.99)}
    qa={name:{'blocking_passed':True} for name in selection}
    assert select_candidate(selection,qa,{'baseline':stats(.8),'context':stats(.99,.1)})=='baseline'
    assert select_candidate(selection,qa,{name:stats(.9,.1) for name in selection}) is None
