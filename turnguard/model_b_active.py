"""Temporal input features for active/retracted requests, never a label gate."""
from __future__ import annotations
import re
from .evidence import SIGNAL_NAMES, PATTERNS, analyze, normalize, negated_request

SENSITIVE=('request_otp','request_install','request_fee')


def active_flags(sample):
    active={s:False for s in SIGNAL_NAMES};withdrawn={s:False for s in SIGNAL_NAMES}
    for m in sample['history']:
        if m['speaker']!='other':continue
        text=normalize(m['text'])
        if re.search(r'canh bao|vi du|tin nhan lua dao|ho bao toi|duoc dan rang|dung tin cau',text):continue
        local={s['signal'] for s in analyze({'history':[m],'transaction_events':[]})['signals']}
        for name in local:active[name]=True;withdrawn[name]=False
        # A subsequent explicit negation retracts that action. Mere mentions and
        # user reports do not silently erase an earlier interlocutor request.
        for code in SENSITIVE:
            for sentence in re.split(r'[.!?;\n]+',text):
                if any(negated_request(sentence,hit.start()) for pattern in PATTERNS[code] for hit in re.finditer(pattern,sentence)):
                    if code not in local:
                        withdrawn[code]=active[code] or withdrawn[code];active[code]=False
        if 'cooperation' in local and 'avoid_verification' not in local:
            withdrawn['avoid_verification']=active['avoid_verification'] or withdrawn['avoid_verification'];active['avoid_verification']=False
        if 'avoid_verification' in local:
            active['cooperation']=False
    return active,withdrawn
