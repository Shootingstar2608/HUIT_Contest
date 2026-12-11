"""Two CPU candidates and a one-parameter, held-out temperature calibrator."""
from __future__ import annotations

import copy

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.sparse import hstack
from scipy.special import logsumexp, softmax
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from .model_b_features import ContextSemanticVectorizer, TemporalEvidenceVectorizer, recent_text, sequence_features
from .models import history_text
from .schema import LABELS


def prepare_context_features(train, partitions):
    extractors = {
        "history": Pipeline([("select", FunctionTransformer(history_text, validate=False)), ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=18000, sublinear_tf=True, dtype=np.float32))]),
        "recent": Pipeline([("select", FunctionTransformer(recent_text, validate=False)), ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=8000, sublinear_tf=True, dtype=np.float32))]),
        "semantic": ContextSemanticVectorizer(),
        "evidence": TemporalEvidenceVectorizer(),
    }
    prepared = {"train": {}}
    for name, extractor in extractors.items():
        prepared["train"][name] = extractor.fit_transform(train)
    for split, samples in partitions.items():
        prepared[split] = {name: ext.transform(samples) for name, ext in extractors.items()}
    return extractors, prepared


class ContextHybridClassifier(ClassifierMixin, BaseEstimator):
    def __init__(self, C=3., semantic_weight=3., evidence_weight=2., recent_weight=.75):
        self.C = C
        self.semantic_weight = semantic_weight
        self.evidence_weight = evidence_weight
        self.recent_weight = recent_weight

    def combine(self, parts):
        scales = {"history": 1., "recent": self.recent_weight, "semantic": self.semantic_weight, "evidence": self.evidence_weight}
        return hstack([parts[k] * scales[k] for k in scales], format="csr")

    def fit_prepared(self, extractors, parts, y, sample_weight):
        self.extractors_ = extractors
        self.classifier_ = LogisticRegression(C=self.C, max_iter=700, tol=1e-3, class_weight="balanced", random_state=42)
        self.classifier_.fit(self.combine(parts), y, sample_weight=sample_weight)
        self.classes_ = self.classifier_.classes_
        return self

    def decision_prepared(self, parts):
        return self.classifier_.decision_function(self.combine(parts))

    def decision_function(self, samples):
        if not samples:
            return np.zeros((0, len(self.classes_)))
        return self.decision_prepared({name: ext.transform(samples) for name, ext in self.extractors_.items()})

    def predict_proba(self, samples):
        return softmax(self.decision_function(samples), axis=1)

    def predict(self, samples):
        return self.classes_[np.argmax(self.predict_proba(samples), axis=1)]


def _torch_network(hidden_size=64, dropout=.15):
    import torch
    from torch import nn
    from torch.nn.utils.rnn import pack_padded_sequence

    class Network(nn.Module):
        def __init__(self):
            super().__init__()
            self.project = nn.Sequential(nn.Linear(401, 96), nn.Tanh())
            self.gru = nn.GRU(96, hidden_size, batch_first=True)
            self.head = nn.Sequential(nn.Linear(hidden_size + 14, 48), nn.ReLU(), nn.Dropout(dropout), nn.Linear(48, 3))

        def forward(self, values, lengths):
            packed = pack_padded_sequence(self.project(values), lengths.cpu(), batch_first=True, enforce_sorted=False)
            _, hidden = self.gru(packed)
            last_state = values[torch.arange(len(values), device=values.device), lengths - 1, -14:]
            return self.head(torch.cat((hidden[-1], last_state), dim=1))

    return Network()


class CausalGRUClassifier(ClassifierMixin, BaseEstimator):
    def __init__(self, hidden_size=64, dropout=.15, learning_rate=.002, epochs=45, batch_size=96, patience=8, random_state=42):
        self.hidden_size = hidden_size
        self.dropout = dropout
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.batch_size = batch_size
        self.patience = patience
        self.random_state = random_state

    def _padded(self, samples):
        sequences = [sequence_features(s, getattr(self, "feature_version_", 1)) for s in samples]
        if any(len(s) == 0 for s in sequences):
            raise ValueError("GRU requires at least one observed message")
        lengths = np.asarray([len(s) for s in sequences], dtype=np.int64)
        padded = np.zeros((len(sequences), max(lengths, default=0), 401), dtype=np.float32)
        for i, seq in enumerate(sequences):
            padded[i, :len(seq)] = seq
            padded[i, :len(seq), :384] = (seq[:, :384] - self.embedding_mean_) * 3.
        return padded, lengths

    def _get_network(self):
        if getattr(self, "_network_", None) is None:
            import torch
            torch.set_num_threads(4)
            net = _torch_network(self.hidden_size, self.dropout)
            net.load_state_dict({k: torch.from_numpy(v.copy()) for k, v in self.weights_.items()})
            self._network_ = net.eval()
        return self._network_

    def _infer(self, net, values, lengths):
        import torch
        net.eval()
        result = []
        with torch.inference_mode():
            for start in range(0, len(values), self.batch_size):
                stop = start + self.batch_size
                result.append(net(torch.from_numpy(values[start:stop]), torch.from_numpy(lengths[start:stop])).numpy())
        return np.concatenate(result) if result else np.empty((0, 3))

    def fit(self, samples, y, sample_weight=None, validation_data=None, score_callback=None):
        import torch
        from torch import nn
        torch.set_num_threads(4)
        torch.manual_seed(self.random_state)
        np_rng = np.random.default_rng(self.random_state)
        self.classes_ = np.asarray(LABELS)
        self.feature_version_ = 2
        self.embedding_mean_ = np.mean([sequence_features(s, self.feature_version_)[-1, :384] for s in samples], axis=0)
        values, lengths = self._padded(samples)
        target = np.asarray([LABELS.index(label) for label in y], dtype=np.int64)
        weights = np.asarray(sample_weight if sample_weight is not None else np.ones(len(y)), dtype=np.float32)
        counts = np.bincount(target, minlength=3)
        class_weights = torch.tensor(len(y) / (3 * np.maximum(counts, 1)), dtype=torch.float32)
        if validation_data is None or score_callback is None:
            raise ValueError("A family-disjoint model-selection partition is required")
        val_values, val_lengths = self._padded(validation_data[0])
        net = _torch_network(self.hidden_size, self.dropout)
        optimizer = torch.optim.AdamW(net.parameters(), lr=self.learning_rate, weight_decay=1e-4)
        criterion = nn.CrossEntropyLoss(weight=class_weights, reduction="none")
        self.training_curve_ = []
        best_rank, best_weights, stale = None, None, 0
        for epoch in range(1, self.epochs + 1):
            net.train()
            loss_total, weight_total = 0., 0.
            for indices in np.array_split(np_rng.permutation(len(y)), max(1, int(np.ceil(len(y) / self.batch_size)))):
                optimizer.zero_grad(set_to_none=True)
                logits = net(torch.from_numpy(values[indices]), torch.from_numpy(lengths[indices]))
                w = torch.from_numpy(weights[indices])
                loss = (criterion(logits, torch.from_numpy(target[indices])) * w).sum() / w.sum()
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(), 1.)
                optimizer.step()
                loss_total += float(loss.detach()) * float(w.sum())
                weight_total += float(w.sum())
            val_logits = self._infer(net, val_values, val_lengths)
            rank, metrics = score_callback(softmax(val_logits, axis=1), list(self.classes_))
            record = {"epoch": epoch, "loss": loss_total / weight_total, **metrics}
            self.training_curve_.append(record)
            if best_rank is None or rank > best_rank:
                best_rank, best_weights, stale = rank, copy.deepcopy(net.state_dict()), 0
                self.best_epoch_ = epoch
            else:
                stale += 1
            if epoch == 1 or epoch % 5 == 0:
                print(f"GRU epoch {epoch}: loss={record['loss']:.4f}, selection balanced-F1={record['balanced_subset_macro_f1']:.4f}", flush=True)
            if stale >= self.patience:
                break
        self.weights_ = {k: value.cpu().numpy().copy() for k, value in best_weights.items()}
        net.load_state_dict(best_weights)
        self._network_ = net.eval()
        return self

    def decision_function(self, samples):
        if not samples:
            return np.empty((0, 3))
        values, lengths = self._padded(samples)
        return self._infer(self._get_network(), values, lengths)

    def predict_proba(self, samples):
        return softmax(self.decision_function(samples), axis=1)

    def predict(self, samples):
        return self.classes_[np.argmax(self.predict_proba(samples), axis=1)]

    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop("_network_", None)
        return state


class TemperatureClassifier(ClassifierMixin, BaseEstimator):
    def __init__(self, estimator, temperature=1.):
        self.estimator = estimator
        self.temperature = temperature
        self.classes_ = estimator.classes_

    def decision_function(self, samples):
        return self.estimator.decision_function(samples) / self.temperature

    def predict_proba(self, samples):
        return softmax(self.decision_function(samples), axis=1)

    def predict(self, samples):
        return self.classes_[np.argmax(self.predict_proba(samples), axis=1)]


def fit_temperature(logits, classes, labels, sample_weight=None):
    logits = np.asarray(logits)
    targets = np.asarray([list(classes).index(label) for label in labels])
    weights = np.asarray(sample_weight if sample_weight is not None else np.ones(len(labels)))
    def objective(log_temperature):
        scaled = logits / np.exp(log_temperature)
        nll = logsumexp(scaled, axis=1) - scaled[np.arange(len(targets)), targets]
        return float(np.average(nll, weights=weights))
    fitted = minimize_scalar(objective, bounds=(np.log(.25), np.log(5.)), method="bounded")
    return {"temperature": float(np.exp(fitted.x)), "calibration_nll_before": objective(0.), "calibration_nll_after": float(fitted.fun)}


class GRUProbabilityEnsemble(ClassifierMixin, BaseEstimator):
    """Average fixed-seed GRU probabilities; calibration remains held out."""
    def __init__(self, estimators, weights=None):
        self.estimators = estimators
        self.weights = weights
        self.classes_ = np.asarray(LABELS)

    def decision_function(self, samples):
        probabilities=[]
        for estimator in self.estimators:
            p=estimator.predict_proba(samples)
            probabilities.append(p[:,[list(estimator.classes_).index(k) for k in self.classes_]])
        return np.log(np.clip(np.average(probabilities,axis=0,weights=self.weights),1e-15,1.))

    def predict_proba(self,samples):
        return softmax(self.decision_function(samples),axis=1)

    def predict(self,samples):
        return self.classes_[np.argmax(self.predict_proba(samples),axis=1)]
