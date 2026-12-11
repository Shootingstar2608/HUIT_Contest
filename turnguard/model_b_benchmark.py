"""Reproducible CPU timings, separately from predictive model selection."""
from __future__ import annotations

import argparse
import copy
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from .schema import ROOT


def benchmark_sample(length):
    topics = ["biên nhận", "thời gian", "chi nhánh", "địa chỉ", "người nhận", "chứng từ", "lịch hẹn", "tổng đài"]
    return {"history": [{"turn_id": i, "speaker": "user" if i % 2 == 0 else "other", "text": f"Mình cần kiểm tra {topics[(i-1) % 8]}, mục {chr(97+(i-1)//8)} trước khi trao đổi tiếp."} for i in range(1, length+1)], "transaction_events": []}


def worker(path, repetitions=40):
    from .model_b_service import ModelBService
    from .model_b_features import clear_feature_caches
    from .semantic import embedding_store, semantic_text
    begin = time.perf_counter()
    service = ModelBService(path)
    load = time.perf_counter() - begin
    # Remove only these neutral benchmark messages. Do not overwrite the disk
    # corpus cache; this is a process-isolated measurement.
    store = embedding_store()
    for m in benchmark_sample(128)["history"]:
        store.pop(semantic_text(m["text"]), None)
    clear_feature_caches()
    begin = time.perf_counter()
    service.predict(benchmark_sample(8))
    first = time.perf_counter() - begin
    results = []
    for length in (8, 16, 32, 128):
        sample = benchmark_sample(length)
        service.predict(sample)
        warm = []
        for _ in range(repetitions):
            begin = time.perf_counter()
            service.predict(sample)
            warm.append((time.perf_counter()-begin)*1000)
        # Disable response caching to expose actual feature+model inference.
        feature_warm = []
        service.cache_size = 0
        service.clear_cache()
        for _ in range(repetitions):
            begin = time.perf_counter()
            service.predict(sample)
            feature_warm.append((time.perf_counter()-begin)*1000)
        service.cache_size = 128
        # Same observed prefix, one newly received message with a new embedding.
        updates = []
        for i in range(5):
            updated = copy.deepcopy(sample)
            updated["history"].append({"turn_id": length+1, "speaker": "other", "text": f"Xin đối chiếu chứng từ phiên {chr(65+i)} vào ngày thuận tiện cho bạn."})
            store.pop(semantic_text(updated["history"][-1]["text"]), None)
            begin = time.perf_counter()
            service.predict(updated)
            updates.append((time.perf_counter()-begin)*1000)
        results.append({"observed_turns": length, "warm_repetitions": repetitions,
                        "warm_median_ms": float(np.median(warm)), "warm_p95_ms": float(np.percentile(warm, 95)),
                        "feature_warm_median_ms": float(np.median(feature_warm)), "feature_warm_p95_ms": float(np.percentile(feature_warm,95)),
                        "new_message_repetitions": len(updates), "new_message_median_ms": float(np.median(updates)), "new_message_p95_ms": float(np.percentile(updates, 95))})
    return {"architecture": service.bundle["architecture"], "model_sha256": service.model_sha256, "bundle_load_seconds": load, "first_uncached_8_turn_prediction_seconds": first, "timings": results}


def run():
    rows = []
    for name in ("baseline_retuned", "context_hybrid", "causal_gru"):
        path = ROOT / f"models/turnguard_b_{name}.joblib"
        begin = time.perf_counter()
        result = subprocess.run([sys.executable, "-m", "turnguard.model_b_benchmark", "--worker", str(path)], cwd=ROOT, capture_output=True, text=True, check=True, timeout=180)
        row = json.loads(result.stdout.strip().splitlines()[-1])
        row["isolated_process_total_seconds"] = time.perf_counter()-begin
        rows.append(row)
        print(name, "warm 8/16/32 median ms:", [round(t["warm_median_ms"], 2) for t in row["timings"]], flush=True)
    report = {"scope": "Local CPU microbenchmark, neutral synthetic inputs; no network/service load test. One isolated process per architecture. First prediction includes encoder initialization, imports and embedding misses. Warm means repeated identical prefix including response-cache hits. Feature-warm disables response caching and measures actual transform/classification with cached embeddings/features. New-message means one embedding miss after a cached prefix. Not directly comparable with v0.3 warm figures unless response caching is disabled.",
              "python": platform.python_version(), "platform": platform.platform(), "cpu_count": os.cpu_count(), "torch_threads": 4, "results": rows}
    (ROOT / "reports/model_b/latency.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", type=Path)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(args.worker)))
    else:
        run()
