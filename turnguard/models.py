"""CPU baselines and an inspectable text + evidence model."""
from __future__ import annotations

import re

import joblib
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import FunctionTransformer

from .evidence import analyze, normalize, numeric_features
from .schema import ROOT, LABELS
from .semantic import SemanticVectorizer

MODEL_NAMES = {
    "keyword": "Từ khóa",
    "latest": "AI · tin nhắn mới nhất",
    "history": "AI · lịch sử hội thoại",
    "hybrid": "AI · lịch sử + bằng chứng",
    "legacy_gate": "Bản cũ · luật quyết định rủi ro cao",
    "turnguard": "TurnGuard · AI ngữ nghĩa + văn bản + bằng chứng",
}


def render(sample: dict, latest: bool = False) -> str:
    history = sample["history"][-1:] if latest else sample["history"]
    text = " \n ".join(f"{m['speaker']}: {m['text']}" for m in history)
    # External metadata is equally available to all text baselines at that time.
    nturn = sample["history"][-1]["turn_id"] if sample["history"] else 0
    for event in sample.get("transaction_events", []):
        if event["available_at_turn"] <= nturn:
            text += f" \n người dùng cung cấp tài khoản gửi: {event['sender_account']}"
    return text


def history_text(samples: list[dict]) -> list[str]:
    return [render(s) for s in samples]


def latest_text(samples: list[dict]) -> list[str]:
    return [render(s, latest=True) for s in samples]


class EvidenceVectorizer(BaseEstimator, TransformerMixin):
    def fit(self, samples, y=None):
        self.vectorizer_ = DictVectorizer()
        self.vectorizer_.fit([numeric_features(s) for s in samples])
        return self

    def transform(self, samples):
        return self.vectorizer_.transform([numeric_features(s) for s in samples])


def build_model(kind: str) -> Pipeline:
    text = Pipeline([
        ("select", FunctionTransformer(latest_text if kind == "latest" else history_text, validate=False)),
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=18000, sublinear_tf=True)),
    ])
    if kind == "turnguard":
        features = FeatureUnion([("text", text), ("semantic", SemanticVectorizer()), ("evidence", EvidenceVectorizer())], transformer_weights={"text": 1.0, "semantic": 3.0, "evidence": 2.0})
    elif kind == "hybrid":
        features = FeatureUnion([("text", text), ("evidence", EvidenceVectorizer())], transformer_weights={"text": 1.0, "evidence": 2.0})
    else:
        features = text
    return Pipeline([
        ("features", features),
        ("classifier", LogisticRegression(C=3.0, max_iter=700, tol=1e-3, class_weight="balanced", random_state=42)),
    ])


def keyword_predict(sample: dict) -> str:
    text = normalize(" ".join(m["text"] for m in sample["history"] if m["speaker"] == "other"))
    if any(w in text for w in ("otp", "mat khau", "ma pin", "cai app", "tai ung dung", "phi tra soat", "phi xac minh", "phi mo khoa")):
        return "HIGH_RISK"
    if any(w in text for w in ("chuyen lai", "hoan tien", "gui lai", "khoa tai khoan", "dung lien he")):
        return "VERIFY"
    return "INSUFFICIENT"


def labels_from_proba(classes: list[str], probabilities: np.ndarray, threshold: float = .5) -> list[str]:
    index = {label: classes.index(label) for label in LABELS}
    result = []
    for p in probabilities:
        if p[index["HIGH_RISK"]] >= threshold:
            result.append("HIGH_RISK")
        else:
            result.append(max(("INSUFFICIENT", "VERIFY"), key=lambda label: p[index[label]]))
    return result


def gate_labels(samples: list[dict], labels: list[str]) -> list[str]:
    result = []
    for sample, label in zip(samples, labels):
        grounded = analyze(sample)["label"]
        # Explicit sensitive requests have priority even for a very short chat.
        # An ML-only high-risk verdict needs grounded support before escalation.
        if grounded == "HIGH_RISK":
            result.append("HIGH_RISK")
        elif label == "HIGH_RISK":
            result.append("VERIFY")
        else:
            result.append(label)
    return result


def load_bundle(path=None) -> dict | None:
    path = path or ROOT / "models" / "turnguard.joblib"
    return joblib.load(path) if path.exists() else None


def predict(sample: dict, bundle: dict | None = None, method: str = "turnguard") -> dict:
    grounded = analyze(sample)
    probabilities = {}
    if method == "keyword":
        label = keyword_predict(sample)
    elif method == "evidence" or bundle is None:
        label = grounded["label"]
    else:
        # Legacy gate is an explicit comparator only; learned TurnGuard has no
        # post-classification rule override or veto for HIGH_RISK.
        kind = "hybrid" if method == "legacy_gate" else method
        model = bundle["models"][kind]
        proba = model.predict_proba([sample])
        classes = list(model.classes_)
        probabilities = {label: float(proba[0, classes.index(label)]) for label in LABELS}
        label = labels_from_proba(classes, proba, bundle["thresholds"][method])[0]
        if method == "legacy_gate":
            label = gate_labels([sample], [label])[0]
    return {
        **grounded, "label": label, "evidence_label": grounded["label"],
        "probabilities": probabilities, "method": method,
        "decision_source": "learned_model" if probabilities and method != "legacy_gate" else "legacy_gate" if method == "legacy_gate" else "rules",
        "explanation_scope": "Bằng chứng do bộ trích xuất kiểm tra riêng; không phải diễn giải nhân quả hoàn chỉnh của mô hình AI.",
    }
