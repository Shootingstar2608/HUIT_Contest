"""Train, select thresholds on validation, then freeze and evaluate on test."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import platform

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from .models import MODEL_NAMES, build_model, gate_labels, keyword_predict, labels_from_proba
from .schema import ROOT, LABELS, prefix, read_jsonl, validate, write_jsonl
from .evidence import analyze
from .semantic import ensure_embeddings, semantic_text, persist_cache


def flatten(conversations: list[dict]) -> tuple[list[dict], list[str], list[dict], np.ndarray]:
    samples, labels, metadata, weights = [], [], [], []
    for c in conversations:
        for turn, message in enumerate(c["messages"], 1):
            samples.append(prefix(c, turn))
            labels.append(message["prefix_label"])
            weights.append(1 / len(c["messages"]))
            metadata.append({"conversation_id": c["conversation_id"], "family_id": c["family_id"], "scenario": c["scenario"], "turn": turn, "truth": message["prefix_label"], "outcome": c["outcome"], "first_high_evidence_turn": c["first_high_evidence_turn"]})
    weights = np.asarray(weights)
    weights /= np.mean(weights)
    return samples, labels, metadata, weights


def conversation_metrics(metadata: list[dict], predictions: list[str], persistence: int = 1) -> dict:
    groups = {}
    for m, prediction in zip(metadata, predictions):
        groups.setdefault(m["conversation_id"], []).append((m, prediction))
    true, predicted = [], []
    delays = []
    premature = grounded = detected = missed = 0
    alerts = {}
    for cid, records in groups.items():
        records.sort(key=lambda r: r[0]["turn"])
        streak = 0
        alert = None
        for m, p in records:
            streak = streak + 1 if p == "HIGH_RISK" else 0
            if streak >= persistence:
                alert = m["turn"]
                break
        m = records[0][0]
        alerts[cid] = alert
        if m["outcome"] not in ("scam", "benign"):
            continue
        actual = m["outcome"] == "scam"
        true.append(int(actual))
        predicted.append(int(alert is not None))
        if actual:
            if alert is None:
                missed += 1
            else:
                detected += 1
                evidence_turn = m["first_high_evidence_turn"]
                if evidence_turn is None or alert < evidence_turn:
                    premature += 1
                else:
                    grounded += 1
                    delays.append(alert - evidence_turn)
    if true:
        p, r, f, _ = precision_recall_fscore_support(true, predicted, average="binary", zero_division=0)
    else:
        p = r = f = 0.
    benign = sum(v == 0 for v in true)
    false_alarms = sum(t == 0 and p == 1 for t, p in zip(true, predicted))
    positives = sum(true)
    return {
        "conversation_precision": float(p), "conversation_recall": float(r), "conversation_f1": float(f),
        "benign_false_alarm_rate": false_alarms / max(benign, 1),
        "benign_false_alarms": false_alarms, "benign_conversations": benign,
        "scam_conversations": positives, "detected_scam": detected, "missed_scam": missed,
        "premature_scam_alerts": premature, "grounded_detection_rate": grounded / max(positives, 1),
        "median_delay_after_evidence": float(np.median(delays)) if delays else None,
        "mean_delay_after_evidence": float(np.mean(delays)) if delays else None,
        "delay_denominator": len(delays), "first_alerts": alerts,
    }


def select_threshold(classes, probabilities, samples, truth, metadata, gated=False, target_fpr=.1):
    candidates = []
    for threshold in [*np.linspace(.35, .95, 13), 1.01]:
        labels = labels_from_proba(classes, probabilities, float(threshold))
        if gated:
            labels = gate_labels(samples, labels)
        stats = conversation_metrics(metadata, labels)
        score = f1_score(truth, labels, labels=list(LABELS), average="macro", zero_division=0)
        candidates.append({"threshold": float(threshold), "macro_f1": float(score), "observed_validation_fpr": stats["benign_false_alarm_rate"]})
    feasible = [x for x in candidates if x["observed_validation_fpr"] <= target_fpr]
    best = max(feasible, key=lambda x: (x["macro_f1"], -x["observed_validation_fpr"], -x["threshold"]))
    return best["threshold"], candidates


def run() -> dict:
    data_path = ROOT / "data/synthetic/conversations.jsonl"
    conversations = read_jsonl(data_path)
    validate(conversations)
    splits = {s: [c for c in conversations if c["split"] == s] for s in ("train", "validation", "test")}
    flat = {s: flatten(rows) for s, rows in splits.items()}
    train_x, train_y, _, train_weights = flat["train"]
    val_x, val_y, val_meta, _ = flat["validation"]
    test_x, test_y, test_meta, _ = flat["test"]
    bundle = {"models": {}, "thresholds": {}, "version": "0.2.0", "data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(), "encoder": json.loads((ROOT / 'models/encoder_manifest.json').read_text())}
    print("Preparing frozen semantic message embeddings", flush=True)
    ensure_embeddings([semantic_text(m['text']) for x in flat.values() for s in x[0] for m in s['history']])
    persist_cache()
    predictions = {"keyword": [keyword_predict(s) for s in test_x], "evidence": [analyze(s)['label'] for s in test_x]}
    selection = {}
    for name in ("latest", "history", "hybrid", "turnguard"):
        print(f"Training {name}: {len(train_x)} prefixes", flush=True)
        model = build_model(name)
        model.fit(train_x, train_y, classifier__sample_weight=train_weights)
        bundle["models"][name] = model
        classes = list(model.classes_)
        val_prob = model.predict_proba(val_x)
        test_prob = model.predict_proba(test_x)
        threshold, candidates = select_threshold(classes, val_prob, val_x, val_y, val_meta)
        bundle["thresholds"][name] = threshold
        selection[name] = candidates
        predictions[name] = labels_from_proba(classes, test_prob, threshold)
        if name == "hybrid":
            threshold, candidates = select_threshold(classes, val_prob, val_x, val_y, val_meta, gated=True)
            bundle["thresholds"]["legacy_gate"] = threshold
            selection["legacy_gate"] = candidates
            predictions["legacy_gate"] = gate_labels(test_x, labels_from_proba(classes, test_prob, threshold))
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump(bundle, ROOT / "models/turnguard.joblib", compress=3)
    results = []
    all_predictions = []
    policies = []
    confusion = {}
    subsets = []
    for name, pred in predictions.items():
        stats = conversation_metrics(test_meta, pred)
        alerts = stats.pop("first_alerts")
        result = {
            "model": name, "display_name": MODEL_NAMES.get(name, "Bộ luật bằng chứng"),
            "prefix_macro_f1": float(f1_score(test_y, pred, labels=list(LABELS), average="macro", zero_division=0)),
            "prefix_high_f1": float(f1_score([y == "HIGH_RISK" for y in test_y], [p == "HIGH_RISK" for p in pred], zero_division=0)),
            "threshold": bundle["thresholds"].get(name), **stats,
        }
        results.append(result)
        confusion[name] = confusion_matrix(test_y, pred, labels=list(LABELS)).tolist()
        for subset, augmented in (("original_templates", False), ("short_phrase_holdout", True)):
            indices = [i for i, m in enumerate(test_meta) if m['scenario'].startswith('short_') == augmented]
            subset_meta = [test_meta[i] for i in indices]
            subset_pred = [pred[i] for i in indices]
            subset_stats = conversation_metrics(subset_meta, subset_pred)
            subset_stats.pop('first_alerts')
            subsets.append({"model": name, "subset": subset, "prefixes": len(indices), "prefix_macro_f1": float(f1_score([test_y[i] for i in indices], subset_pred, labels=list(LABELS), average='macro', zero_division=0)), **subset_stats})
        for m, p in zip(test_meta, pred):
            all_predictions.append({**m, "model": name, "prediction": p, "first_alert_turn": alerts[m["conversation_id"]]})
        for persistence in (1, 2):
            stats_p = conversation_metrics(test_meta, pred, persistence=persistence)
            stats_p.pop("first_alerts")
            policies.append({"model": name, "persistence": persistence, **stats_p})
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "benchmark_scope": "Controlled synthetic proof of concept. No real-world effectiveness claim.",
        "annotation_scope": "Labels authored from scenario events; text patterns and labels share a designed ontology. No independent expert validation.",
        "split_scope": "Family-disjoint IDs, shared authored language components; no claim of unseen-domain or real-call generalization.",
        "validation_false_alarm_target": .1,
        "threshold_scope": "Selected on validation only. An observed validation target is not a guarantee for deployment.",
        "data_sha256": bundle["data_sha256"],
        "runtime": {"python": platform.python_version(), "sklearn": sklearn.__version__},
        "version": bundle["version"], "encoder": bundle["encoder"],
        "decision_policy": "Learned three-class classification and validation-selected threshold. Evidence is an input feature, never a rule override or veto in TurnGuard v0.2.",
        "counts": {s: {"conversations": len(splits[s]), "prefixes": len(flat[s][0]), "families": len({c['family_id'] for c in splits[s]})} for s in splits},
        "labels": dict(Counter(test_y)), "results": results, "policies": policies,
        "confusion_matrices": confusion, "validation_selection": selection,
        "test_subsets": subsets,
    }
    dest = ROOT / "reports"
    dest.mkdir(exist_ok=True)
    (dest / "evaluation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame(results).to_csv(dest / "results.csv", index=False)
    pd.DataFrame(policies).to_csv(dest / "policies.csv", index=False)
    write_jsonl(dest / "test_predictions.jsonl", all_predictions)
    print(pd.DataFrame(results)[["model", "prefix_macro_f1", "conversation_f1", "benign_false_alarm_rate", "median_delay_after_evidence"]].to_string(index=False), flush=True)
    return report


if __name__ == "__main__":
    run()
