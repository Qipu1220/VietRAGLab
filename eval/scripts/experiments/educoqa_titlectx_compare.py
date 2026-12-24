"""Compare EduCoQA title-context retrieval attempts against their v8 counterparts.

Plan: eval/plans/educoqa-titlectx-2026-11-26/README.md
Paired bootstrap over queries (10,000 resamples, seed 42). Writes JSON to argv[1].
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

EXP = Path("eval/outputs/experiments/educoqa-titlectx-2026-11-26/campaigns")
BASE = {
    "accented": Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality"),
    "unaccented": Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13"),
}
METHODS = (
    "p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25",
    "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25",
)
METRICS = ("P@1", "R@10", "MRR@10", "nDCG@10", "R@20")
STORED = {"P@1": "Precision@1", "R@10": "Recall@10", "MRR@10": "MRR@10", "nDCG@10": "nDCG@10", "R@20": "Recall@20"}


def attempt(campaign: Path, method: str) -> Path:
    attempts = sorted((campaign / "datasets/EduCoQA/combinations" / method).glob("attempt-*"))
    ok = [a for a in attempts if json.loads((a / "execution.status.json").read_text()).get("status") == "SUCCEEDED"]
    if not ok:
        raise SystemExit(f"no SUCCEEDED attempt for {campaign}/{method}")
    return ok[-1]


def per_query(art: dict) -> dict[str, np.ndarray]:
    out = {m: [] for m in METRICS}
    for ranking, gold in zip(art["rankings"], art["gold_lists"]):
        gold = set(gold)
        hits = [doc in gold for doc in ranking[:20]]
        first = next((i for i, h in enumerate(hits) if h), None)
        out["P@1"].append(float(hits[0]))
        out["R@10"].append(sum(hits[:10]) / len(gold))
        out["R@20"].append(sum(hits[:20]) / len(gold))
        out["MRR@10"].append(1.0 / (first + 1) if first is not None and first < 10 else 0.0)
        dcg = sum(1.0 / math.log2(i + 2) for i, h in enumerate(hits[:10]) if h)
        idcg = sum(1.0 / math.log2(i + 2) for i in range(min(len(gold), 10)))
        out["nDCG@10"].append(dcg / idcg)
    return {m: np.array(v) for m, v in out.items()}


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    rng_seed, n_boot = 42, 10_000
    report = {"bootstrap": {"resamples": n_boot, "seed": rng_seed}, "groups": {}}
    for group, base in BASE.items():
        campaign = EXP / f"educoqa-titlectx-{group}-2026-11-26"
        for method in METHODS:
            new_dir, old_dir = attempt(campaign, method), attempt(base, method)
            new = json.load(gzip.open(new_dir / "artifact.json.gz", "rt", encoding="utf-8"))
            old = json.load(gzip.open(old_dir / "artifact.json.gz", "rt", encoding="utf-8"))
            nm, om = new["metadata"], old["metadata"]
            checks = {
                "qids_equal": new["qids"] == old["qids"],
                "questions_equal": new["questions"] == old["questions"],
                "original_questions_equal": new["original_questions"] == old["original_questions"],
                "original_questions_populated": all(new["original_questions"]),
                "gold_equal": new["gold_lists"] == old["gold_lists"],
                "doc_ids_equal": new["doc_ids"] == old["doc_ids"],
                "dataset_identity_equal": nm["dataset_identity"] == om["dataset_identity"],
                "query_mode": nm["query_mode"],
                "query_reformulation_nonempty": bool(nm.get("query_reformulation")),
                "query_reformulation_equal": digest(nm.get("query_reformulation")) == digest(om.get("query_reformulation")),
                "candidate_k": nm["candidate_k"],
                "vector_search_backend": nm["vector_search_backend"],
                "exact": nm["exact"],
            }
            a, b = per_query(new), per_query(old)
            stored_new = json.loads((new_dir / "metrics.json").read_text())
            rng = np.random.default_rng(rng_seed)
            idx = rng.integers(0, len(new["qids"]), size=(n_boot, len(new["qids"])))
            rows = {}
            for m in METRICS:
                if abs(a[m].mean() - stored_new[STORED[m]]) > 1e-9:
                    raise SystemExit(f"recomputed {m} != stored for {new_dir}")
                diff = a[m] - b[m]
                boots = diff[idx].mean(axis=1)
                rows[m] = {"v8": b[m].mean(), "titlectx": a[m].mean(), "delta": diff.mean(),
                           "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
                           "p_two_sided": float(min(1.0, 2 * min((boots <= 0).mean(), (boots >= 0).mean())))}
            report["groups"].setdefault(group, {})[method] = {
                "new_attempt": str(new_dir), "v8_attempt": str(old_dir), "checks": checks, "metrics": rows}
    Path(sys.argv[1]).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for group, methods in report["groups"].items():
        for method, row in methods.items():
            print(group, method)
            print("  checks", row["checks"])
            for m, v in row["metrics"].items():
                print(f"  {m:8s} v8={v['v8']*100:6.2f} new={v['titlectx']*100:6.2f} d={v['delta']*100:+6.2f} "
                      f"ci=[{v['ci95'][0]*100:+.2f},{v['ci95'][1]*100:+.2f}] p={v['p_two_sided']:.4f}")


if __name__ == "__main__":
    main()
