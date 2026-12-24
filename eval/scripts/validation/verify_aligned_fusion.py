import argparse
import importlib.util
import json
import time
from pathlib import Path

import numpy as np

import vietraglab.evaluation.experiment_search as module
from vietraglab.artifacts import load_artifact
from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
from vietraglab.metrics import evaluate
from vietraglab.transformations.retrieval import _normalize_finite

parser = argparse.ArgumentParser(
    description="Verify bit-exact cached fusion against four saved dataset artifacts, without inference."
)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise ValueError("output already exists; preserve previous proof")
root = Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13")
bindings = json.loads((root / "inputs.json").read_text())
spec = importlib.util.spec_from_file_location(
    "quality_aligned_fusion", Path("src/vietraglab/transformations/aligned_fusion.py")
)
fast = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fast)
original = module.combine_parent_channels


def optimized(channels, *, weights=None, normalize_available_weights=False):
    r = fast.aligned_parent_channels(channels, weights, normalize_available_weights, _normalize_finite)
    return (
        original(channels, weights=weights, normalize_available_weights=normalize_available_weights) if r is None else r
    )


method = "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25"
results = []
for ds in ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC"]:
    p = sorted((root / "datasets" / ds / "combinations" / method).glob("attempt-*/artifact.json.gz"))[-1]
    expected = json.loads((p.parent / "artifacts.sha256.json").read_text())
    assert sha256(p) == expected["artifact.json.gz"]
    a = load_artifact(str(p))
    row = a.metadata["method_spec"]
    search = FrozenSearch(bindings[ds])
    search.questions[row["query_mode"]] = a.questions
    for key, info in a.metadata["score_cache"].items():
        assert sha256(info["path"]) == info["array_sha256"]
        scores = np.load(info["path"], mmap_mode="r", allow_pickle=False)
        if "/" in key:
            model, arm = key.split("/")
            search.parent_scores[model, arm, row["query_mode"]] = (scores, info)
        else:
            search.lexical_scores[key, row["query_mode"]] = (scores, info)
    protocol = json.loads((root / "campaign.json").read_text())["protocol"]
    indices = np.random.default_rng(42).choice(len(a.qids), size=8, replace=False)
    module.combine_parent_channels = original
    t = time.perf_counter()
    reference = [search.search(int(i), row, protocol) for i in indices]
    old_seconds = time.perf_counter() - t
    module.combine_parent_channels = optimized
    t = time.perf_counter()
    small = [search.search(int(i), row, protocol) for i in indices]
    fast_seconds = time.perf_counter() - t
    assert small == reference
    t = time.perf_counter()
    all_results = [search.search(i, row, protocol) for i in range(len(a.qids))]
    all_seconds = time.perf_counter() - t
    assert [r[0] for r in all_results] == a.rankings
    assert [r[1] for r in all_results] == a.scores
    metrics = evaluate([r[0] for r in all_results], a.gold_lists, ks=protocol["ks"], num_docs=len(a.contexts))
    assert metrics == json.loads((p.parent / "metrics.json").read_text())

    value = {
        "dataset": ds,
        "method": method,
        "queries": len(a.qids),
        "artifact_sha256": sha256(p),
        "sample_queries": len(indices),
        "reference_seconds": old_seconds,
        "optimized_seconds": fast_seconds,
        "speed_ratio": old_seconds / fast_seconds,
        "all_query_optimized_seconds": all_seconds,
        "scores_exact": True,
        "rankings_exact": True,
        "all_metrics_exact": True,
        "profile": "",
    }
    results.append(value)
    print(json.dumps({k: v for k, v in value.items() if k != "profile"}), flush=True)
    module.combine_parent_channels = original
report = {
    "status": "PASS",
    "scope": "offline cached-score quality fusion equivalence, not online latency; reference and optimized samples have no profiler",
    "helper_sha256": sha256("src/vietraglab/transformations/aligned_fusion.py"),
    "results": results,
}
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2) + "\n")
