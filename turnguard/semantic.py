"""Frozen local E5 features; no model calls leave this machine.

Each message is encoded separately. We retain latest-other, mean-other and
mean-user vectors so that role reversal is not collapsed into one sentence.
Account equality belongs to the structured branch, never embedding similarity.
"""
from __future__ import annotations

from functools import lru_cache
import re

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin

from .schema import ROOT


def semantic_text(text: str) -> str:
    return "query: " + re.sub(r"\d[\d.,]*", "[số]", text.strip())


@lru_cache(maxsize=1)
def encoder():
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4)
    model = SentenceTransformer(str(ROOT / "models/semantic_encoder"), device="cpu", local_files_only=True)
    model.max_seq_length = 256
    return model


@lru_cache(maxsize=1)
def embedding_store():
    path = ROOT / ".cache/semantic_embeddings.npz"
    if path.exists():
        with np.load(path, allow_pickle=False) as saved:
            return dict(zip(saved["texts"].tolist(), saved["vectors"]))
    return {}


def ensure_embeddings(texts):
    store = embedding_store()
    missing = sorted(set(texts) - store.keys())
    if missing:
        vectors = encoder().encode(missing, batch_size=32, normalize_embeddings=True, show_progress_bar=len(missing) > 100)
        store.update(zip(missing, vectors.astype(np.float32)))
    return store


def persist_cache():
    store = embedding_store()
    path = ROOT / ".cache/semantic_embeddings.npz"
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(path, texts=np.asarray(list(store)), vectors=np.asarray(list(store.values()), dtype=np.float32))


class SemanticVectorizer(BaseEstimator, TransformerMixin):
    def fit(self, samples, y=None):
        # No labels are used to build the pretrained representation.
        return self

    def transform(self, samples):
        texts = [semantic_text(m["text"]) for s in samples for m in s["history"]]
        store = ensure_embeddings(texts)
        zero = np.zeros(384, dtype=np.float32)
        rows = []
        for sample in samples:
            other = [store[semantic_text(m["text"])] for m in sample["history"] if m["speaker"] == "other"]
            user = [store[semantic_text(m["text"])] for m in sample["history"] if m["speaker"] == "user"]
            rows.append(np.concatenate((other[-1] if other else zero, np.mean(other, axis=0) if other else zero, np.mean(user, axis=0) if user else zero)))
        return csr_matrix(np.asarray(rows, dtype=np.float32).reshape(-1, 1152))
