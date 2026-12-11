"""Smoke the actual frozen encoder/model, beyond mocked feature unit tests."""
from concurrent.futures import ThreadPoolExecutor
import copy,json
import numpy as np
from turnguard.model_b_service import ModelBService
from turnguard.schema import ROOT


def test_real_bundle_supports_batch_revision_and_concurrent_clients():
    service=ModelBService(cache_size=4)
    def sample(text,role='other'):
        return {'history':[dict(turn_id=1,speaker=role,text=text)],'transaction_events':[]}
    x=[sample('Bạn gửi mã OTP cho tôi.'),sample('Bạn đừng gửi mã OTP cho tôi.'),sample('Tôi được người lạ yêu cầu đọc OTP.','user')]
    batch=service.predict_many(x)
    for single,result in zip(map(service.predict,x),batch):
        assert single['label']==result['label']
        assert np.allclose(list(single['probabilities'].values()),list(result['probabilities'].values()),atol=1e-6)
    with ThreadPoolExecutor(max_workers=3) as executor:
        assert list(executor.map(service.predict,x*2))==batch*2
    # Annotation, unknown keys and future facts must not enter prediction.
    altered=copy.deepcopy(x[0]);altered['outcome']='benign';altered['history'][0]['prefix_label']='VERIFY'
    altered['transaction_events']=[dict(available_at_turn=2,sender_account='1111222233',source='future')]
    assert service.predict(altered)==batch[0]
    # Editing the same turn creates different observed input and cache entry.
    changed=copy.deepcopy(x[0]);changed['history'][0]['text']=x[1]['history'][0]['text']
    assert service.predict(changed)==batch[1]
    status=service.status();assert status['cache_entries']<=4
    assert status['model_version'].startswith('0.4')
