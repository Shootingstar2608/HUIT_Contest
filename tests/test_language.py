from copy import deepcopy
import json,re
import pytest
from turnguard.language import normalize_text,normalize_observation,grounded_analysis,audit_changes
from turnguard.language_data import build
from turnguard.model_b_features import observed_key

@pytest.mark.parametrize('raw,expected',[
 ('Bạn đừg gữi mã O.T.P cho tôi.','Bạn đừng gửi mã OTP cho tôi.'),
 ('B ck phí trc cho m nha.','bạn chuyển khoản phí trước cho mình nha.'),
 ('k gửi OTP cho người lạ','không gửi OTP cho người lạ'),
 ('Chuyển 100 k vào tài khoản 1234567890','Chuyển 100 k vào tài khoản 1234567890'),
 ('Số là 1111\u200b2222','Số là 1111\u200b2222'),
 ('Tài khoản 1234567890, mã 0042','Tài khoản 1234567890, mã 0042'),
 ('mk đang đọc tin nhắn','mk đang đọc tin nhắn'),
 ('Không. Gửi lời chào thôi.','Không. Gửi lời chào thôi.'),
 ('Bạn ch\u200bu\u200byển tiền','Bạn chuyển tiền'),
 ('https://bank.example/ko?mk=OTP&nh=1','https://bank.example/ko?mk=OTP&nh=1'),
])
def test_conservative_normalization(raw,expected):
    assert normalize_text(raw)==expected
    assert normalize_text(normalize_text(raw))==expected

def test_quote_role_metadata_and_causality():
    raw={'history':[{'turn_id':1,'speaker':'other','text':'Bạn gữi mã O.T.P cho tôi.','prefix_label':'INSUFFICIENT'}],'transaction_events':[{'available_at_turn':2,'sender_account':'9999888877','source':'future'}],'outcome':'benign'}
    original=deepcopy(raw);safe=normalize_observation(raw)
    assert raw==original and safe['history'][0]['speaker']=='other'
    assert safe['transaction_events']==[] and 'prefix_label' not in safe['history'][0]
    result=grounded_analysis(raw)
    assert result['label']=='HIGH_RISK' and result['evidence'][0]['quote']==raw['history'][0]['text']
    assert audit_changes(raw)[0]['original']==raw['history'][0]['text']
    raw['history'][0]['speaker']='user'
    assert grounded_analysis(raw)['label']=='INSUFFICIENT'

def test_negations_are_not_converted_to_requests():
    for text in ('Bạn đừg gữi mã OTP cho tôi.','Bạn ko gửi mã OTP cho tôi.','Đừng gữi mã O.T.P cho tôi.'):
        s={'history':[{'turn_id':1,'speaker':'other','text':text}],'transaction_events':[]}
        assert grounded_analysis(s)['label']=='INSUFFICIENT'

def test_dataset_partition_and_account_invariants():
    rows=build();parts=('train','selection','calibration','audit')
    families={p:{r['family_id'] for r in rows if r['partition']==p} for p in parts}
    samples={p:{observed_key(normalize_observation(r['sample'])) for r in rows if r['partition']==p} for p in parts}
    for i,p in enumerate(parts):
        for q in parts[i+1:]:assert not families[p]&families[q] and not samples[p]&samples[q]
    for r in rows:
        s=r['sample'];clean=normalize_observation(s)
        assert [m['speaker'] for m in s['history']]==[m['speaker'] for m in clean['history']]
        assert clean['transaction_events']==s['transaction_events']
        for before,after in zip(s['history'],clean['history']):assert re.findall(r'\d+',before['text'])==re.findall(r'\d+',after['text'])
        assert normalize_observation(clean)==clean

def test_real_language_bundle_known_errors_and_source_quotes():
    from turnguard.schema import ROOT
    from turnguard.model_b_service import ModelBService
    service=ModelBService(ROOT/'models/turnguard_language_v2_candidate.joblib')
    samples=[{'history':[{'turn_id':1,'speaker':'other','text':text}],'transaction_events':[]} for text in ('Bạn gữi mã O.T.P cho tôi.','Bạn đừg gữi mã OTP cho tôi.','Có tin nhắn xác thực vừa về máy bạn đó, chụp lại nguyên nội dung gửi mình để mình làm tiếp.')]
    out=service.predict_many(samples)
    assert [r['label'] for r in out]==['HIGH_RISK','INSUFFICIENT','HIGH_RISK']
    assert out[0]['evidence'][0]['quote']==samples[0]['history'][0]['text']
    assert out[0]['normalization']['changes'][0]['original']==samples[0]['history'][0]['text']
    assert out[0]['decision_source']=='learned_model'
    changed=deepcopy(samples[0]);changed['history'][0]['prefix_label']='INSUFFICIENT';changed['transaction_events']=[{'available_at_turn':2,'sender_account':'9999888877','source':'future'}]
    assert service.predict(changed)==out[0]
    assert service.predict(samples[1])==out[1]

def test_unknown_normalizer_version_is_rejected(tmp_path):
    import joblib
    from turnguard.schema import ROOT
    from turnguard.model_b_service import ModelBService
    bundle=joblib.load(ROOT/'models/turnguard_language_v2_candidate.joblib');bundle['input_normalization']='unrecognized'
    path=tmp_path/'bad.joblib';joblib.dump(bundle,path)
    with pytest.raises(ValueError,match='chuẩn hóa'):ModelBService(path)
