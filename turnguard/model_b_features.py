"""Observable-only, cached temporal features for model B.

Every cache key strips annotations and unavailable transaction events. Earlier
frames use only their prefix, including positions independent of future length.
"""
from __future__ import annotations

from functools import lru_cache
import json
import re

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin

from .evidence import SIGNAL_NAMES, analyze, normalize
from .models import render
from .model_b_active import active_flags
from .semantic import ensure_embeddings, semantic_text

SIGNALS = tuple(SIGNAL_NAMES)
STATE_NAMES = tuple(sorted([
    *[f"signal_{s}" for s in SIGNALS],
    "accounts_unknown", "accounts_same", "accounts_different", "has_sender", "has_target",
]))


def observable(sample):
    history = [{k: m[k] for k in ("turn_id", "speaker", "text")} for m in sample.get("history", [])]
    end = history[-1]["turn_id"] if history else 0
    return {
        "history": history,
        "transaction_events": [{k: e[k] for k in ("available_at_turn", "sender_account", "source")} for e in sample.get("transaction_events", []) if e["available_at_turn"] <= end],
    }


def observed_key(sample):
    return json.dumps(observable(sample), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@lru_cache(maxsize=16384)
def cached_analysis(key):
    return analyze(json.loads(key))


def state_vector(result):
    signals = {s["signal"] for s in result["signals"]}
    features = {f"signal_{s}": float(s in signals) for s in SIGNALS}
    features.update({f"accounts_{v.lower()}": float(result["account_comparison"] == v) for v in ("UNKNOWN", "SAME", "DIFFERENT")})
    features.update(has_sender=float(result["sender_account"] is not None), has_target=float(result["refund_account"] is not None))
    return np.asarray([features[k] for k in STATE_NAMES], dtype=np.float32)


@lru_cache(maxsize=2048)
def cached_active(key):
    return active_flags(json.loads(key))


def recent_text(samples):
    rows = []
    for sample in samples:
        safe = observable(sample)
        safe["history"] = safe["history"][-3:]
        rows.append(render(safe))
    return rows


class ContextSemanticVectorizer(BaseEstimator, TransformerMixin):
    def __init__(self, window=3, decay=.65):
        self.window = window
        self.decay = decay

    def fit(self, samples, y=None):
        return self

    def transform(self, samples):
        store = ensure_embeddings([semantic_text(m["text"]) for s in samples for m in s["history"]])
        zero = np.zeros(384, dtype=np.float32)
        rows = []
        for sample in samples:
            other = [store[semantic_text(m["text"])] for m in sample["history"] if m["speaker"] == "other"]
            user = [store[semantic_text(m["text"])] for m in sample["history"] if m["speaker"] == "user"]
            recent = other[-self.window:]
            recency = np.average(recent, axis=0, weights=self.decay ** np.arange(len(recent) - 1, -1, -1)) if recent else zero
            rows.append(np.concatenate((other[-1] if other else zero, recency, np.mean(other, axis=0) if other else zero, np.mean(user, axis=0) if user else zero, user[-1] if user else zero)))
        return csr_matrix(np.asarray(rows, dtype=np.float32).reshape(-1, 1920))


class TemporalEvidenceVectorizer(BaseEstimator, TransformerMixin):
    def fit(self, samples, y=None):
        self.n_features_in_ = 58
        self.feature_version_ = 2
        return self

    def transform(self, samples):
        rows = []
        for sample in samples:
            safe = observable(sample)
            result = cached_analysis(observed_key(safe))
            history = safe["history"]
            last = history[-1]["turn_id"] if history else 0
            other = [m for m in history if m["speaker"] == "other"]
            latest = other[-1] if other else None
            latest_result = cached_analysis(observed_key({"history": [latest] if latest else [], "transaction_events": []}))
            recent_flags = {s["signal"] for s in latest_result["signals"]}
            ages = {s["signal"]: min(max(last - s["turn_id"], 0), 12) / 12 for s in result["signals"]}
            text = normalize(latest["text"]) if latest else ""
            indicators = [
                float(bool(re.search(r"\b(khong|dung|chua|chang)\b", text))),
                float(bool(re.search(r"canh bao|vi du|loi nhan|ho bao|trich", text))),
                float(bool(re.search(r"dinh chinh|sua lai|so dung|noi nham", text))),
                float(bool(history and history[-1]["speaker"] == "user")),
                min(len(other), 16) / 16,
                min(len(history) - len(other), 16) / 16,
            ]
            row = np.concatenate((state_vector(result), [float(s in recent_flags) for s in SIGNALS], [ages.get(s, 1.) for s in SIGNALS], indicators))
            if getattr(self, "feature_version_", 1) >= 2:
                active, withdrawn = cached_active(observed_key(safe))
                row = np.concatenate((row, [float(active[s]) for s in SIGNALS], [float(withdrawn[s]) for s in SIGNALS], [float(active["avoid_verification"] and result["account_comparison"] == "DIFFERENT"), sum(active[s] for s in ("request_otp", "request_install", "request_fee"))/3]))
            rows.append(row)
        return csr_matrix(np.asarray(rows, dtype=np.float32).reshape(-1, getattr(self, "n_features_in_", 38)))


@lru_cache(maxsize=512)
def sequence_from_key(key, feature_version=1):
    sample = json.loads(key)
    history = sample["history"]
    store = ensure_embeddings([semantic_text(m["text"]) for m in history])
    frames = []
    for i, message in enumerate(history):
        end = message["turn_id"]
        partial = {"history": history[:i + 1], "transaction_events": [e for e in sample["transaction_events"] if e["available_at_turn"] <= end]}
        result = cached_analysis(observed_key(partial))
        if feature_version >= 2:
            active, _ = cached_active(observed_key(partial))
            result = {**result, "signals": [{"signal": code} for code in SIGNALS if active[code]]}
        state = state_vector(result)
        frames.append(np.concatenate((store[semantic_text(message["text"])], [float(message["speaker"] == "other"), float(message["speaker"] == "user"), min(end, 64) / 64], state)))
    return np.asarray(frames, dtype=np.float32).reshape(-1, 401)


def sequence_features(sample, feature_version=1):
    return sequence_from_key(observed_key(sample), feature_version)


def clear_feature_caches():
    cached_analysis.cache_clear()
    sequence_from_key.cache_clear()
    cached_active.cache_clear()
