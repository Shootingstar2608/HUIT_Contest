"""Person B's development experiment. Never opens a test partition.

Run: python -m turnguard.model_b_experiment
Architecture selection, calibration fitting and decision-policy selection use
three family-disjoint parts of the existing DEVELOPMENT validation set.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import platform
import time

import joblib
import numpy as np
from scipy.special import softmax
from sklearn.metrics import f1_score, confusion_matrix

from .evidence import analyze
from .model_b_data import build_development
from .experiment import flatten, conversation_metrics
from .model_b_models import ContextHybridClassifier, CausalGRUClassifier, GRUProbabilityEnsemble, TemperatureClassifier, fit_temperature, prepare_context_features
from .models import labels_from_proba
from .schema import ROOT, LABELS, read_jsonl, validate, write_jsonl
from .semantic import ensure_embeddings, semantic_text, persist_cache

GRID = [dict(C=c, semantic_weight=s, evidence_weight=e, recent_weight=r)
        for c, s, e, r in itertools.product((.5, 3.), (1.5, 3.), (1., 2.), (.75, 1.5))]
GRU_SEEDS = (17, 42, 73)
THRESHOLDS = [float(x) for x in np.linspace(.25, .95, 29)] + [1.01]
TARGET_FPR = .05
MIN_RECALL = .90


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def partition_validation(conversations, seed=42):
    """Split complete families; stratify coarse scenario type, never prefixes."""
    strata = defaultdict(set)
    for c in conversations:
        f = c["family_id"]
        bucket = "original" if f.startswith("F") else "sensitive" if "-sensitive-" in f else "safe" if "-safe-" in f else "verify" if "-verify-" in f else "context"
        strata[bucket].add(f)
    rng = np.random.default_rng(seed)
    assigned = {k: set() for k in ("selection", "calibration", "policy")}
    for bucket in sorted(strata):
        families = rng.permutation(sorted(strata[bucket])).tolist()
        # Small strata cannot occur in every part; original families cover all
        # labels in every part. Reserve one family per part whenever possible.
        n = len(families)
        a = max(1, n // 2)
        b = max(1, (n - a) // 2) if n >= 2 else 0
        if n >= 3:
            a = min(a, n - 2)
        for key, ids in zip(assigned, (families[:a], families[a:a+b], families[a+b:])):
            assigned[key].update(ids)
    result = {key: [c for c in conversations if c["family_id"] in ids] for key, ids in assigned.items()}
    if any(set(m["prefix_label"] for c in rows for m in c["messages"]) != set(LABELS) for rows in result.values()):
        raise ValueError("Each development part must contain all three labels; supply more independent families")
    return result


def metrics(truth, metadata, predictions):
    # Unknown outcome is not a verified benign example. Prefix annotation is
    # still usable; conversation-level FPR/recall use known outcomes only.
    known = [i for i, m in enumerate(metadata) if m["outcome"] in ("scam", "benign")]
    conv = conversation_metrics([metadata[i] for i in known], [predictions[i] for i in known])
    conv.pop("first_alerts")
    subsets = {}
    selectors = {
        "original_templates": lambda m: not m["scenario"].startswith(("short_", "bdev_")),
        "short_phrase_holdout": lambda m: m["scenario"].startswith("short_"),
        "b_development_challenges": lambda m: m["scenario"].startswith("bdev_"),
    }
    for name, select in selectors.items():
        indices = [i for i,m in enumerate(metadata) if select(m)]
        if indices:
            subsets[name] = float(f1_score([truth[i] for i in indices], [predictions[i] for i in indices], labels=list(LABELS), average="macro", zero_division=0))
    return {
        "prefix_macro_f1": float(f1_score(truth, predictions, labels=list(LABELS), average="macro", zero_division=0)),
        "balanced_subset_macro_f1": float(np.mean(list(subsets.values()))),
        "subset_macro_f1": subsets,
        "confusion_matrix": confusion_matrix(truth, predictions, labels=list(LABELS)).tolist(),
        "confusion_label_order": list(LABELS),
        "unknown_outcome_prefixes_excluded_from_conversation_metrics": len(metadata) - len(known),
        "prefix_count": len(truth),
        **conv,
    }


def rank_metrics(stats):
    feasible = stats["benign_false_alarm_rate"] <= TARGET_FPR and stats["conversation_recall"] >= MIN_RECALL
    return (int(feasible), stats["balanced_subset_macro_f1"], stats["prefix_macro_f1"],
            -stats["benign_false_alarm_rate"], -stats["premature_scam_alerts"])


def choose_threshold(probabilities, classes, truth, metadata):
    candidates = []
    for threshold in THRESHOLDS:
        pred = labels_from_proba(list(classes), probabilities, threshold)
        stats = metrics(truth, metadata, pred)
        candidates.append({"threshold": threshold, **stats})
    best = max(candidates, key=lambda r: (*rank_metrics(r), -r["threshold"]))
    return best, candidates


def probability_metrics(proba, classes, truth, weights):
    index = np.asarray([list(classes).index(y) for y in truth])
    targets = np.eye(len(classes))[index]
    correct = np.argmax(proba, axis=1) == index
    confidence = np.max(proba, axis=1)
    bins = []
    ece = 0.
    for low, high in zip(np.linspace(0, 1, 11)[:-1], np.linspace(0, 1, 11)[1:]):
        mask = (confidence >= low) & (confidence < high if high < 1 else confidence <= high)
        if not mask.any():
            continue
        mass = float(weights[mask].sum() / weights.sum())
        accuracy = float(np.average(correct[mask], weights=weights[mask]))
        avg = float(np.average(confidence[mask], weights=weights[mask]))
        ece += mass * abs(accuracy - avg)
        bins.append(dict(low=float(low), high=float(high), count=int(mask.sum()), confidence=avg, accuracy=accuracy))
    return {"nll": float(np.average(-np.log(np.clip(proba[np.arange(len(index)), index], 1e-15, 1)), weights=weights)),
            "multiclass_brier": float(np.average(np.sum((proba-targets)**2, axis=1), weights=weights)),
            "ece_10_bins": ece, "reliability_bins": bins}


def run(train_path=None, validation_path=None, output=None, epochs=45):
    start = time.perf_counter()
    train_path = Path(train_path or ROOT / "data/splits/train.jsonl")
    validation_path = Path(validation_path or ROOT / "data/splits/validation.jsonl")
    dest = Path(output or ROOT / "reports/model_b")
    dest.mkdir(parents=True, exist_ok=True)
    baseline_path = ROOT / "models/baselines/turnguard_v0_2.joblib"
    if not baseline_path.exists():
        raise FileNotFoundError("Preserve models/turnguard.joblib as models/baselines/turnguard_v0_2.joblib first")
    train, validation = read_jsonl(train_path), read_jsonl(validation_path)
    if any(c["split"] != "train" for c in train) or any(c["split"] != "validation" for c in validation):
        raise ValueError("Only train and validation input files are allowed; no test rows")
    validate(train + validation)
    original_partitions = partition_validation(validation)
    development = build_development()
    train = train + development["train"]
    partitions = {k: rows + development[k] for k,rows in original_partitions.items()}
    validate(train + [c for rows in partitions.values() for c in rows])
    family_sets = [{c["family_id"] for c in rows} for rows in [train,*partitions.values()]]
    if any(a & b for i,a in enumerate(family_sets) for b in family_sets[i+1:]):
        raise ValueError("Family overlap between fitting and development partitions")
    write_jsonl(dest / "authored_development.jsonl", [c for rows in development.values() for c in rows])
    flat = {"train": flatten(train), **{k: flatten(rows) for k, rows in partitions.items()}}
    # Equal conversation mass within a source; extra weight is explicit for
    # targeted training examples. No calibration/policy weights are increased.
    train_w = flat["train"][3]
    for i, meta in enumerate(flat["train"][2]):
        if meta["scenario"].startswith("bdev_"): train_w[i] *= 3.
    encoder_manifest = json.loads((ROOT / "models/encoder_manifest.json").read_text())
    protocol = {
        "created_at": datetime.now(timezone.utc).isoformat(), "seed": 42,
        "scope": "Synthetic development experiment, not blind evaluation or real-world performance",
        "test_evaluated": False, "test_files_opened": [],
        "inputs": {"train": {"path": str(train_path.relative_to(ROOT)) if train_path.is_relative_to(ROOT) else str(train_path), "sha256": digest(train_path)}, "validation": {"path": str(validation_path.relative_to(ROOT)) if validation_path.is_relative_to(ROOT) else str(validation_path), "sha256": digest(validation_path)}},
        "baseline_sha256": digest(baseline_path), "encoder": encoder_manifest,
        "runtime": {"python": platform.python_version(), "numpy": np.__version__, "sklearn": __import__("sklearn").__version__, "torch": __import__("torch").__version__},
        "source_sha256": {name: digest(ROOT / "turnguard" / name) for name in ("model_b_data.py", "model_b_active.py", "model_b_experiment.py", "model_b_features.py", "model_b_models.py", "experiment.py", "evidence.py", "semantic.py", "schema.py", "models.py")},
        "partition_counts": {k: {"conversations": len(rows), "prefixes": len(flat[k][0]), "families": len({c['family_id'] for c in rows})} for k, rows in {"train": train, **partitions}.items()},
        "partition_families": {k: sorted({c['family_id'] for c in rows}) for k, rows in partitions.items()},
        "fit_policy": {"classifier": "train only", "hyperparameters_and_early_stopping": "selection only", "temperature": "calibration only", "temperature_acceptance_and_final_threshold": "policy only"},
        "candidate_grid": GRID, "gru": {"hidden_size": 64, "epochs_max": epochs, "patience": 8, "encoder_frozen": True, "seeds": list(GRU_SEEDS), "variants": "Best single seed versus three fixed probability blends with best-seed masses 1/3, .5, .75; selection decides, smallest best-seed mass wins tied eligible blends"},
        "authored_development": {"path": "reports/model_b/authored_development.jsonl", "sha256": digest(dest / "authored_development.jsonl"), "counts": {k: len(v) for k,v in development.items()}, "training_weight_multiplier": 3., "scope": "Known-error synthetic development; neither new independent data nor blind testing"},
        "target_observed_fpr": TARGET_FPR, "minimum_observed_recall": MIN_RECALL,
        "threshold_grid": THRESHOLDS,
        "rank": "Feasible FPR <= .05 and recall >= .90 first; then mean original/short/B-development macro-F1, overall macro-F1, lower FPR, fewer premature alerts; lowest tied threshold. If infeasible, retain and report explicitly.",
        "release": "Separate B artifact; existing default model/web remain unchanged. New A blind set required before performance claims.",
    }
    save_json(dest / "protocol.json", protocol)
    print("Protocol frozen:", protocol["partition_counts"], flush=True)
    train_x, train_y, _, weights = flat["train"]
    selection_x, selection_y, selection_meta, _ = flat["selection"]
    ensure_embeddings([semantic_text(m["text"]) for part in flat.values() for s in part[0] for m in s["history"]])
    persist_cache()
    baseline = joblib.load(baseline_path)
    estimators = {"baseline_retuned": baseline["models"]["turnguard"]}
    summary, selection_rows = {}, []
    def score(probs, classes):
        best, _ = choose_threshold(probs, classes, selection_y, selection_meta)
        return rank_metrics(best), best
    base_prob = estimators["baseline_retuned"].predict_proba(selection_x)
    _, summary["baseline_retuned"] = score(base_prob, estimators["baseline_retuned"].classes_)
    print("Preparing context features", flush=True)
    extractors, parts = prepare_context_features(train_x, {k: flat[k][0] for k in partitions})
    best_context, best_rank = None, None
    for config in GRID:
        model = ContextHybridClassifier(**config).fit_prepared(extractors, parts["train"], train_y, weights)
        rank, result = score(softmax(model.decision_prepared(parts["selection"]), axis=1), model.classes_)
        selection_rows.append({"architecture": "context_hybrid", "config": config, **result})
        print("Context", config, "selection F1", round(result["balanced_subset_macro_f1"], 4), flush=True)
        if best_rank is None or rank > best_rank:
            best_rank, best_context = rank, model
            summary["context_hybrid"] = result
    estimators["context_hybrid"] = best_context
    seed_runs=[]
    seed_estimators=[]
    best_gru_rank=None
    for seed in GRU_SEEDS:
        candidate = CausalGRUClassifier(epochs=epochs, random_state=seed)
        candidate.fit(train_x, train_y, sample_weight=weights, validation_data=(selection_x, selection_y), score_callback=score)
        rank, result = score(candidate.predict_proba(selection_x), candidate.classes_)
        seed_estimators.append(candidate)
        seed_runs.append({"seed": seed, "selection": result, "best_epoch": candidate.best_epoch_, "curve": candidate.training_curve_})
        if best_gru_rank is None or rank > best_gru_rank:
            best_gru_rank, gru = rank, candidate
            summary["causal_gru"] = result
    single_best = gru
    variants=[]
    best_variant_rank=best_gru_rank
    selected_variant="single_seed"
    best_index=next(i for i,m in enumerate(seed_estimators) if m is single_best)
    # Fixed finite grid: equal seed averaging, and two blends that retain the
    # selection-winning seed. Selection only decides; no policy/QA tuning.
    for best_mass in (1/3,.5,.75):
        blend_weights=[(1-best_mass)/2]*3;blend_weights[best_index]=best_mass
        ensemble=GRUProbabilityEnsemble(seed_estimators,blend_weights)
        ensemble_rank,ensemble_result=score(ensemble.predict_proba(selection_x),ensemble.classes_)
        variants.append({"best_seed_weight":best_mass,"weights":blend_weights,"selection":ensemble_result})
        if ensemble_rank > best_variant_rank or (ensemble_rank == best_variant_rank and selected_variant == "single_seed"):
            best_variant_rank=ensemble_rank;gru=ensemble;summary["causal_gru"]=ensemble_result
            selected_variant="weighted_probability_ensemble"
    estimators["causal_gru"] = gru
    save_json(dest / "seed_stability.json", {"scope": "Three initialization seeds on one fixed development split; best seed selected on selection; not independent runs of the full data split", "runs": seed_runs, "best_single_seed": single_best.random_state, "ensemble_variants": variants, "selected_variant": selected_variant, "selected_weights": getattr(gru,"weights",None), "ensemble_tie_preference": "Prefer the fixed three-seed average when selection rank ties or improves; each member is train fitted, selection early stopped"})
    # Remove each branch, refit the classifier on train and score selection.
    # These are diagnostic controls; they do not enter architecture selection.
    ablations=[]
    for branch in ("history", "recent", "semantic", "evidence"):
        train_parts={k: v.copy() for k,v in parts["train"].items()}
        sel_parts={k: v.copy() for k,v in parts["selection"].items()}
        train_parts[branch]=train_parts[branch]*0;sel_parts[branch]=sel_parts[branch]*0
        control=ContextHybridClassifier(**best_context.get_params()).fit_prepared(extractors,train_parts,train_y,weights)
        _, stats=score(softmax(control.decision_prepared(sel_parts),axis=1),control.classes_)
        ablations.append({"removed_branch":branch,"selection":stats})
    from .models import build_model
    refit_control=build_model("turnguard")
    refit_control.fit(train_x,train_y,classifier__sample_weight=weights)
    _,control_stats=score(refit_control.predict_proba(selection_x),refit_control.classes_)
    save_json(dest / "same_data_control.json", {"scope":"v0.2 architecture refit on identical augmented train and sample weights, scored on selection; not a release candidate", "selection":control_stats})
    save_json(dest / "ablations.json", {"scope":"Train-refitted branch removal, measured on development selection only", "full_model":summary["context_hybrid"],"controls":ablations})
    # Architecture is fixed BEFORE policy/calibration inspection. Exact ties
    # prefer the simpler baseline, then context hybrid, then GRU.
    architecture = max(estimators, key=lambda name: rank_metrics(summary[name]))
    save_json(dest / "architecture_selection.json", {"selected": architecture, "selection_metrics": summary, "context_search": selection_rows, "gru_best_epoch": single_best.best_epoch_, "gru_training_curve": single_best.training_curve_})
    print("Architecture selected on selection only:", architecture, flush=True)
    reports, policies, bundles = {}, {}, {}
    policy_x, policy_y, policy_meta, policy_w = flat["policy"]
    cal_x, cal_y, _, cal_w = flat["calibration"]
    error_rows = []
    for name, estimator in estimators.items():
        cal_logits = estimator.decision_function(cal_x)
        calibration = fit_temperature(cal_logits, estimator.classes_, cal_y, cal_w)
        policy_logits = estimator.decision_function(policy_x)
        raw = softmax(policy_logits, axis=1)
        calibrated = softmax(policy_logits / calibration["temperature"], axis=1)
        raw_stats = probability_metrics(raw, estimator.classes_, policy_y, policy_w)
        cal_stats = probability_metrics(calibrated, estimator.classes_, policy_y, policy_w)
        accept = cal_stats["nll"] < raw_stats["nll"]
        chosen_temperature = calibration["temperature"] if accept else 1.
        proba = calibrated if accept else raw
        best, candidates = choose_threshold(proba, estimator.classes_, policy_y, policy_meta)
        reports[name] = {"selection": summary[name], "policy": best, "calibration": {**calibration, "temperature_near_search_boundary": calibration["temperature"] < .251 or calibration["temperature"] > 4.99, "accepted_on_policy": accept, "deployed_temperature": chosen_temperature, "raw_policy": raw_stats, "calibrated_policy": cal_stats}}
        policies[name] = candidates
        model = TemperatureClassifier(estimator, chosen_temperature)
        bundle = {"models": {"turnguard": model}, "thresholds": {"turnguard": best["threshold"]}, "version": "0.4.0-b", "architecture": name, "encoder": encoder_manifest, "feature_schema": "temporal-v2-401-context58", "protocol_sha256": digest(dest / "protocol.json"), "calibration": reports[name]["calibration"], "test_evaluated": False}
        bundles[name] = bundle
        joblib.dump(bundle, ROOT / f"models/turnguard_b_{name}.joblib", compress=3)
        predictions = labels_from_proba(list(estimator.classes_), proba, best["threshold"])
        for sample, truth, meta, pred, p in zip(policy_x, policy_y, policy_meta, predictions, proba):
            rule = analyze(sample)["label"]
            if pred != truth or pred != rule:
                error_rows.append({"model": name, **meta, "prediction": pred, "rule_label": rule, "model_wrong": pred != truth, "model_rule_disagree": pred != rule, "probabilities": dict(zip(list(estimator.classes_), map(float, p))), "sample": sample})
    frozen_prediction = labels_from_proba(list(estimators["baseline_retuned"].classes_), estimators["baseline_retuned"].predict_proba(policy_x), baseline["thresholds"]["turnguard"])
    reports["baseline_frozen"] = {"policy": metrics(policy_y, policy_meta, frozen_prediction), "threshold": baseline["thresholds"]["turnguard"], "note": "Historical v0.2 baseline already used old validation; descriptive control, not a new blind estimate"}
    release_bundle = bundles[architecture]
    release_path = ROOT / "models/turnguard_b_v0_3.joblib"
    chosen_stats = reports[architecture]["policy"]
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "protocol": protocol,
              "selected_architecture": architecture, "selected_context_config": best_context.get_params(),
              "gru_best_epoch": single_best.best_epoch_, "models": reports,
              "policy_constraints_met": rank_metrics(chosen_stats)[0] == 1,
              "elapsed_seconds": time.perf_counter() - start,
              "release": {"path": "models/turnguard_b_v0_3.joblib", "sha256": None, "default_model_modified": False,
                          "status": "qualification_pending; requires Person A independent blind evaluation"},
              "limitations": ["All current input is synthetic and shares a designed ontology.", "Existing validation was used in v0.2 development; these partitions are development controls, not fresh external validation.", "Small policy subsets make observed FPR unstable; zero events is not zero population risk.", "Do not compare these validation figures directly with old test metrics.", "Evidence extraction explains observed signals, not causal model attribution.", "One development split; three GRU initialization seeds do not estimate data-split uncertainty.", "Known QA errors motivated authored B development examples; QA results are regression checks, not independent performance."]}
    save_json(dest / "evaluation.json", report)
    save_json(dest / "policy_search.json", policies)
    write_jsonl(dest / "errors_and_disagreements.jsonl", error_rows)
    persist_cache()
    for name, result in reports.items():
        r = result["policy"]
        print(name, "macro-F1", round(r["prefix_macro_f1"], 4), "short/original mean", round(r["balanced_subset_macro_f1"], 4), "FPR", round(r["benign_false_alarm_rate"], 4), flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path)
    parser.add_argument("--validation", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--epochs", type=int, default=45)
    args = parser.parse_args()
    run(args.train, args.validation, args.output, args.epochs)
