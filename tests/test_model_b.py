"""Causality, calibration and serialization contracts for the B upgrade."""
import copy
import hashlib
import json

import joblib
import numpy as np
import pytest
from scipy.special import softmax

from turnguard import model_b_features as features
from turnguard.model_b_experiment import partition_validation, metrics, probability_metrics
from turnguard.model_b_models import CausalGRUClassifier, ContextHybridClassifier, fit_temperature, prepare_context_features
from turnguard.model_b_service import ModelBService, validate_observation
from turnguard.model_b_qualification import select_candidate
from turnguard.schema import LABELS, ROOT, read_jsonl


def sample(*texts, roles=None):
    return {"history": [{"turn_id": i, "speaker": (roles or ["other"] * len(texts))[i-1], "text": t} for i, t in enumerate(texts, 1)], "transaction_events": []}


@pytest.fixture(autouse=True)
def cheap_embeddings(monkeypatch):
    def vectors(texts):
        result = {}
        for text in texts:
            seed = int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "little")
            v = np.random.default_rng(seed).normal(size=384).astype(np.float32)
            result[text] = v / np.linalg.norm(v)
        return result
    monkeypatch.setattr(features, "ensure_embeddings", vectors)
    features.clear_feature_caches()
    yield
    features.clear_feature_caches()


def test_temporal_frames_are_causal_and_ignore_annotations():
    early = sample("Chào bạn", "Bạn gửi mã OTP cho tôi")
    extended = copy.deepcopy(early)
    extended["history"].append({"turn_id": 3, "speaker": "other", "text": "Tôi đồng ý gọi ngân hàng xác minh"})
    extended["transaction_events"] = [{"available_at_turn": 3, "sender_account": "12345678", "source": "user_input"}]
    assert np.array_equal(features.sequence_features(early), features.sequence_features(extended)[:2])
    polluted = copy.deepcopy(early)
    polluted["outcome"] = "scam"
    polluted["history"][0]["prefix_label"] = "HIGH_RISK"
    polluted["transaction_events"] = extended["transaction_events"]
    assert features.observed_key(polluted) == features.observed_key(early)
    assert np.array_equal(features.sequence_features(polluted), features.sequence_features(early))


def test_sequence_preserves_speaker_and_order():
    a = sample("Bạn gửi mã OTP cho tôi", "Bạn đừng gửi OTP")
    b = sample("Bạn đừng gửi OTP", "Bạn gửi mã OTP cho tôi")
    c = sample("Bạn gửi mã OTP cho tôi", "Bạn đừng gửi OTP", roles=["user", "other"])
    assert not np.array_equal(features.sequence_features(a), features.sequence_features(b))
    assert not np.array_equal(features.sequence_features(a), features.sequence_features(c))
    state = features.TemporalEvidenceVectorizer().fit([a]).transform([a, b]).toarray()
    assert state.shape == (2, 58)
    assert not np.array_equal(state[0], state[1])


def test_validation_split_keeps_whole_families_and_all_labels():
    rows = read_jsonl(ROOT / "data/splits/validation.jsonl")
    parts = partition_validation(rows)
    assert parts == partition_validation(rows)
    ids = [{c["family_id"] for c in group} for group in parts.values()]
    assert not ids[0] & ids[1] and not ids[0] & ids[2] and not ids[1] & ids[2]
    assert sum(map(len, parts.values())) == len(rows)
    for group in parts.values():
        assert {m["prefix_label"] for c in group for m in c["messages"]} == set(LABELS)


def test_calibration_handles_class_order_and_improves_fitting_nll():
    classes = ["VERIFY", "HIGH_RISK", "INSUFFICIENT"]
    labels = ["VERIFY", "HIGH_RISK", "INSUFFICIENT", "HIGH_RISK"]
    logits = np.asarray([[8, 0, 0], [0, 8, 0], [0, 0, 8], [8, 0, 0]], dtype=float)
    fit = fit_temperature(logits, classes, labels)
    assert fit["temperature"] > 1
    assert fit["calibration_nll_after"] < fit["calibration_nll_before"]
    p = softmax(logits, axis=1)
    m = probability_metrics(p, classes, labels, np.ones(4))
    expected = np.mean(-np.log([p[0, 0], p[1, 1], p[2, 2], p[3, 1]]))
    assert m["nll"] == pytest.approx(expected)
    assert 0 <= m["multiclass_brier"] <= 2


def test_unknown_outcome_is_excluded_from_false_alarm_denominator():
    meta = [dict(conversation_id="u", family_id="f", scenario="x", turn=1, outcome="unknown", first_high_evidence_turn=None)]
    result = metrics(["HIGH_RISK"], meta, ["HIGH_RISK"])
    assert result["benign_conversations"] == 0
    assert result["benign_false_alarms"] == 0
    assert result["unknown_outcome_prefixes_excluded_from_conversation_metrics"] == 1


def tiny_data():
    x = [sample("Chào bạn", "Tôi chỉ hỏi thăm"), sample("Xin chào", "Tôi đợi ngân hàng xác minh"),
         sample("Xin chào", "Gửi mã OTP cho tôi"), sample("Xin chào"),
         sample("Chào bạn", "Bạn gọi ngân hàng nhé"), sample("Chào bạn", "Cài app cho tôi")]
    return x, ["INSUFFICIENT", "VERIFY", "HIGH_RISK", "INSUFFICIENT", "VERIFY", "HIGH_RISK"]


def test_gru_padding_and_roundtrip_preserve_predictions(tmp_path):
    x, y = tiny_data()
    model = CausalGRUClassifier(hidden_size=8, epochs=2, batch_size=3)
    model.fit(x, y, validation_data=(x, y), score_callback=lambda p, c: ((float(p[0, 0]),), {"balanced_subset_macro_f1": float(p[0, 0])}))
    single = model.predict_proba([x[3]])
    mixed = model.predict_proba([x[0], x[3], x[1]])[1]
    assert np.allclose(single[0], mixed, atol=1e-6)
    assert np.allclose(model.predict_proba(x).sum(axis=1), 1)
    path = tmp_path / "gru.joblib"
    joblib.dump(model, path)
    assert np.allclose(model.predict_proba(x), joblib.load(path).predict_proba(x), atol=1e-6)


def test_service_batch_matches_classifier_and_never_rule_overrides(tmp_path):
    x, y = tiny_data()
    extractors, parts = prepare_context_features(x, {})
    model = ContextHybridClassifier().fit_prepared(extractors, parts["train"], y, np.ones(len(y)))
    # A deliberately disabled HIGH_RISK threshold tests that rule evidence
    # cannot independently force an escalation in the service.
    bundle = {"models": {"turnguard": model}, "thresholds": {"turnguard": 1.01}, "encoder": json.loads((ROOT / "models/encoder_manifest.json").read_text()), "feature_schema": "temporal-v1-401-context38", "version": "test", "architecture": "context_hybrid"}
    path = tmp_path / "b.joblib"
    joblib.dump(bundle, path)
    service = ModelBService(path)
    results = service.predict_many(x)
    assert results[2]["evidence_label"] == "HIGH_RISK"
    assert results[2]["label"] != "HIGH_RISK"
    assert results[2]["decision_source"] == "learned_model"
    assert np.allclose(list(results[2]["probabilities"].values()), model.predict_proba([x[2]])[0, [list(model.classes_).index(k) for k in LABELS]])
    assert service.predict(x[2])["label"] == results[2]["label"]
    assert service.predict_many([]) == []
    broken = copy.deepcopy(bundle)
    broken["encoder"]["revision"] = "another-revision"
    joblib.dump(broken, path)
    with pytest.raises(ValueError, match="Encoder"):
        ModelBService(path)


@pytest.mark.parametrize("s", [{"history": []}, sample(""), sample("hello", roles=["bank"])])
def test_runtime_rejects_invalid_conversations(s):
    with pytest.raises(ValueError):
        validate_observation(s)


def test_embedding_cache_rejects_wrong_encoder_and_old_format(tmp_path, monkeypatch):
    from turnguard import semantic
    monkeypatch.setattr(semantic, "ROOT", tmp_path)
    (tmp_path / "models").mkdir()
    manifest = tmp_path / "models/encoder_manifest.json"
    manifest.write_text('{"revision": "a"}')
    (tmp_path / ".cache").mkdir()
    path = tmp_path / ".cache/semantic_embeddings.npz"
    np.savez_compressed(path, texts=np.asarray(["x"]), vectors=np.zeros((1, 384)))
    semantic.embedding_store.cache_clear()
    assert semantic.embedding_store() == {}
    semantic.embedding_store()["x"] = np.ones(384, dtype=np.float32)
    semantic.persist_cache()
    semantic.embedding_store.cache_clear()
    assert "x" in semantic.embedding_store()
    manifest.write_text('{"revision": "b"}')
    semantic.embedding_store.cache_clear()
    assert semantic.embedding_store() == {}
    semantic.embedding_store.cache_clear()


def test_qualification_rejects_high_scoring_candidate_with_regression():
    stats = lambda score: dict(benign_false_alarm_rate=0., conversation_recall=1., balanced_subset_macro_f1=score, prefix_macro_f1=score, premature_scam_alerts=0)
    selection = {"baseline": stats(.8), "context": stats(.9), "gru": stats(1.)}
    qa = {"baseline": {"blocking_passed": True}, "context": {"blocking_passed": True}, "gru": {"blocking_passed": False}}
    assert select_candidate(selection, qa) == "context"


def test_qualification_cannot_release_when_all_blocking_checks_fail():
    assert select_candidate({"model": {}}, {"model": {"blocking_passed": False}}) is None
