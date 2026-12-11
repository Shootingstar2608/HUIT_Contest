"""Bounded, thread-safe local inference contract for the web developer.

Only load trusted project-produced joblib files. Evidence never overrides AI.
"""
from __future__ import annotations
from collections import OrderedDict
from collections.abc import Mapping
from copy import deepcopy
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
from threading import RLock
import joblib
import numpy as np
from .model_b_features import observable, observed_key, cached_analysis
from .models import labels_from_proba
from .schema import ROOT, LABELS

MAX_TURNS=256
MAX_MESSAGE_CHARS=8000
MAX_TOTAL_CHARS=120000
MAX_BATCH=64
SUPPORTED_SCHEMAS=('temporal-v1-401-context38','temporal-v2-401-context58')


def validate_observation(sample):
    if not isinstance(sample, Mapping):raise ValueError('Đầu vào phải là object hội thoại')
    history=sample.get('history')
    if not isinstance(history,list) or not 1<=len(history)<=MAX_TURNS:
        raise ValueError(f'Cần từ 1 đến {MAX_TURNS} tin nhắn')
    total=0
    for i,m in enumerate(history,1):
        if not isinstance(m,Mapping) or type(m.get('turn_id')) is not int or m['turn_id']!=i or m.get('speaker') not in ('user','other'):
            raise ValueError('Lượt phải là số nguyên liên tiếp từ 1; speaker là user hoặc other')
        text=m.get('text')
        if not isinstance(text,str) or not text.strip() or len(text)>MAX_MESSAGE_CHARS:
            raise ValueError(f'Nội dung phải là chuỗi không rỗng, tối đa {MAX_MESSAGE_CHARS} ký tự')
        total+=len(text)
    if total>MAX_TOTAL_CHARS:raise ValueError('Tổng nội dung vượt giới hạn ký tự')
    events=sample.get('transaction_events',[])
    if not isinstance(events,list) or len(events)>MAX_TURNS:raise ValueError('Danh sách metadata không hợp lệ')
    for e in events:
        if not isinstance(e,Mapping) or type(e.get('available_at_turn')) is not int or e['available_at_turn']<1:
            raise ValueError('Thời điểm metadata phải là lượt nguyên dương')
        if any(not isinstance(e.get(k),str) or not e[k].strip() or len(e[k])>128 for k in ('sender_account','source')):
            raise ValueError('Metadata cần sender_account và source không rỗng, tối đa 128 ký tự')
    return observable(sample)


class ModelBService:
    def __init__(self,path=None,*,expected_sha256=None,cache_size=128):
        self.path=Path(path or ROOT/'models/turnguard_b_v0_3.joblib')
        content=self.path.read_bytes();self.model_sha256=hashlib.sha256(content).hexdigest()
        if expected_sha256 is not None and self.model_sha256!=expected_sha256:raise ValueError('SHA256 mô hình không khớp bản bàn giao')
        self.bundle=joblib.load(BytesIO(content))
        self.normalization_version=self.bundle.get('input_normalization')
        if self.normalization_version is not None:
            from .language import VERSION
            if self.normalization_version!=VERSION:raise ValueError('Phiên bản chuẩn hóa không được hỗ trợ')
        self.model=self.bundle['models']['turnguard'];self.threshold=self.bundle['thresholds']['turnguard']
        local_encoder=json.loads((ROOT/'models/encoder_manifest.json').read_text())
        if self.bundle.get('encoder')!=local_encoder:raise ValueError('Encoder hiện tại khác encoder của mô hình; cần dùng đúng trọng số')
        if self.bundle.get('feature_schema') not in SUPPORTED_SCHEMAS:raise ValueError('Phiên bản đặc trưng không được hỗ trợ')
        classes=list(self.model.classes_)
        if len(classes)!=3 or set(classes)!=set(LABELS) or isinstance(self.threshold,bool) or not isinstance(self.threshold,(int,float)) or not math.isfinite(self.threshold) or not 0<=self.threshold<=1.01:
            raise ValueError('Nhãn hoặc ngưỡng của bundle không hợp lệ')
        if type(cache_size) is not int or not 0<=cache_size<=1024:raise ValueError('cache_size phải từ 0 đến 1024')
        self.cache_size=cache_size;self._cache=OrderedDict();self._lock=RLock()
        self._hits=0;self._misses=0

    def clear_cache(self):
        with self._lock:self._cache.clear();self._hits=self._misses=0

    def status(self):
        with self._lock:
            return {'model_version':self.bundle['version'],'architecture':self.bundle['architecture'],'model_sha256':self.model_sha256,'feature_schema':self.bundle['feature_schema'],'input_normalization':self.normalization_version,'threshold':self.threshold,'cache_entries':len(self._cache),'cache_capacity':self.cache_size,'cache_hits':self._hits,'cache_misses':self._misses,'limits':{'max_turns':MAX_TURNS,'max_batch':MAX_BATCH,'max_message_chars':MAX_MESSAGE_CHARS,'max_total_chars':MAX_TOTAL_CHARS}}

    def warmup(self):
        self.predict({'history':[{'turn_id':1,'speaker':'other','text':'Xin chào.'}]})
        return self.status()

    def predict_many(self,samples):
        if not isinstance(samples,list) or len(samples)>MAX_BATCH:raise ValueError(f'Batch phải là list tối đa {MAX_BATCH} hội thoại')
        safe=[validate_observation(s) for s in samples]
        if not safe:return []
        keys=[observed_key(s) for s in safe]
        with self._lock:
            missing={k:s for k,s in zip(keys,safe) if k not in self._cache}
            resolved={k:self._cache[k] for k in keys if k in self._cache}
            self._hits+=len(keys)-len(missing);self._misses+=len(missing)
            if missing:
                proba=np.asarray(self.model.predict_proba(list(missing.values())),dtype=float)
                if proba.shape!=(len(missing),3) or not np.isfinite(proba).all() or (proba<0).any() or (proba>1).any() or not np.allclose(proba.sum(axis=1),1,atol=1e-5):raise RuntimeError('Mô hình trả xác suất không hợp lệ')
                classes=list(self.model.classes_);labels=labels_from_proba(classes,proba,self.threshold)
                for (key,sample),label,scores in zip(missing.items(),labels,proba):
                    evidence=deepcopy(cached_analysis(key))
                    changes=None
                    if self.normalization_version:
                        from .language import grounded_analysis,audit_changes
                        evidence=grounded_analysis(sample)
                        changes=audit_changes(sample)
                    result={**evidence,'label':label,'evidence_label':evidence['label'],'probabilities':{name:float(scores[classes.index(name)]) for name in LABELS},'method':'turnguard','decision_source':'learned_model','model_version':self.bundle['version'],'architecture':self.bundle['architecture'],'model_sha256':self.model_sha256,'threshold':self.threshold,'explanation_scope':'Bằng chứng được trích xuất riêng; không phải giải thích nhân quả đầy đủ của AI.'}
                    if changes is not None:result['normalization']={'version':self.normalization_version,'changes':changes}
                    resolved[key]=result
            # Update LRU in request order, including cache hits; returned copies
            # cannot corrupt cached probabilities, evidence or other sessions.
            for key in keys:
                if self.cache_size:
                    self._cache[key]=resolved[key];self._cache.move_to_end(key)
                    while len(self._cache)>self.cache_size:self._cache.popitem(last=False)
            return [deepcopy(resolved[k]) for k in keys]

    def predict(self,sample):return self.predict_many([sample])[0]
