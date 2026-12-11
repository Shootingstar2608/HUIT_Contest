"""Versioned conservative text repair; never infers intent or a risk label.

Only model inputs change. Original messages remain the source of evidence quotes.
No arbitrary accent restoration or fuzzy edit-distance correction is attempted.
"""
from __future__ import annotations
from copy import deepcopy
import re,unicodedata
VERSION='vi-conservative-v1'
WORDS={'ko':'không','khongg':'không','khum':'không','hok':'không','đừg':'đừng','đưg':'đừng','gữi':'gửi','gưi':'gửi','ngừi':'người','chuyễn':'chuyển','chuyẽn':'chuyển','tài khoãn':'tài khoản','xát thực':'xác thực','xát thựt':'xác thực','xác thựt':'xác thực','mật khẫu':'mật khẩu','fí':'phí','trc':'trước','trướt':'trước','ck':'chuyển khoản','stk':'tài khoản','nh':'ngân hàng','dc':'được','đc':'được'}
PROTECTED=re.compile(r'https?://\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',re.I)

def _repair(text):
    text=unicodedata.normalize('NFC',text)
    # Remove format separators only between letters, never join numeric IDs.
    text=re.sub(r'([^\W\d_])[\u200b\u200c\u200d\ufeff]+(?=[^\W\d_])',r'\1',text)
    text=re.sub(r'\bo\s*[._-]\s*t\s*[._-]\s*p\b','OTP',text,flags=re.I)
    text=re.sub(r'\bs\s*[._-]\s*t\s*[._-]\s*k\b','tài khoản',text,flags=re.I)
    for source,target in WORDS.items():text=re.sub(r'(?<!\w)'+re.escape(source)+r'(?!\w)',lambda m:target,text,flags=re.I)
    text=re.sub(r'\bk\s+(?=(?:gửi|gui|đọc|doc|cần|can|được|duoc|cài|cai|chuyển|chuyen|đồng ý|dong y)\b)','không ',text,flags=re.I)
    text=re.sub(r'\bb\s+(?=(?:gửi|gui|đọc|doc|chuyển|chuyen|cho|cứ|cu|đừng|dung)\b)','bạn ',text,flags=re.I)
    text=re.sub(r'\bm\b(?=\s*(?:[.,!?;:]|$|nha\b|nhé\b|rồi\b|roi\b|hoàn\b|hoan\b|không\b|k\b))','mình',text,flags=re.I)
    text=re.sub(r'\bhoàng tiền\b','hoàn tiền',text,flags=re.I)
    return re.sub(r'[ \t]+',' ',text).strip()

def normalize_text(text):
    # Preserve URLs/email verbatim, including punctuation and query strings.
    pieces=[];start=0
    for match in PROTECTED.finditer(text):
        pieces.extend((_repair(text[start:match.start()]),match.group()));start=match.end()
    pieces.append(_repair(text[start:]))
    return ' '.join(p for p in pieces if p)

def normalize_observation(sample):
    from .model_b_features import observable
    safe=observable(sample)
    return {**safe,'history':[{**m,'text':normalize_text(m['text'])} for m in safe['history']]}

def audit_changes(sample):
    return [{'turn_id':m['turn_id'],'original':m['text'],'normalized':normalize_text(m['text'])} for m in sample['history'] if normalize_text(m['text'])!=m['text']]

def grounded_analysis(sample):
    from .evidence import analyze
    result=analyze(normalize_observation(sample));original={m['turn_id']:m for m in sample['history']}
    for field in ('signals','evidence'):
        for row in result[field]:row['quote']=original[row['turn_id']]['text']
    return result

class NormalizedEstimator:
    def __init__(self,estimator):self.estimator=estimator;self.classes_=estimator.classes_
    def decision_function(self,samples):return self.estimator.decision_function([normalize_observation(s) for s in samples])
    def predict_proba(self,samples):
        from scipy.special import softmax
        return softmax(self.decision_function(samples),axis=1)

class ProbabilityBlend:
    def __init__(self,base,adapted,adapted_weight):
        self.base=base;self.adapted=adapted;self.adapted_weight=adapted_weight;self.classes_=base.classes_
    def decision_function(self,samples):
        import numpy as np
        p=self.base.predict_proba(samples)*(1-self.adapted_weight)+self.adapted.predict_proba(samples)*self.adapted_weight
        return np.log(np.clip(p,1e-15,1.))
    def predict_proba(self,samples):
        from scipy.special import softmax
        return softmax(self.decision_function(samples),axis=1)
