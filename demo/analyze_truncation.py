"""Post hoc: split the effect of R+C by whether E5 truncates the relevant document at 512 tokens.

Usage (after supplementary.py): uv run python analyze_truncation.py     Output: results_truncation.json
Confidence intervals use the cluster bootstrap of analysis/stats_utils.py.
"""
import json
import os
import re
import sys

import numpy as np
from transformers import AutoTokenizer

import core
from build_index import MODEL_NAME, MODEL_REVISION

sys.path.insert(0, os.path.join(core.HERE, "..", "analysis"))
import stats_utils  # noqa: E402

PAIRS = (("RC", "R"), ("RE", "R"), ("RE", "RC"))
NEAR_DUPLICATE = 0.6  # Jaccard similarity of the word sets


def interval(records, a, b):
    """Difference a - b with its 95% confidence interval."""
    clusters = stats_utils.query_clusters(
        {r["id"]: {"gold": [str(x) for x in r["gold"]], "input": r["q"]} for r in records})
    return stats_utils.bootstrap({r["id"]: r[a] - r[b] for r in records}, clusters)[:3]


def main():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, revision=MODEL_REVISION, local_files_only=True)
    with open(os.path.join(core.HERE, "results_supplementary.json"), encoding="utf-8") as f:
        supplementary = json.load(f)
    # The published file stores question hashes, which cannot be compared word by word.
    if any(re.fullmatch("[0-9a-f]{16}", r["q"]) for d in supplementary.values() for r in d["sets"].get("unseen", [])):
        sys.exit("results_supplementary.json holds question hashes; run supplementary.py first to get the question texts.")
    results = {}
    for dataset in core.DATASETS:
        texts, sets = core.load_index(dataset)["texts"], supplementary[dataset]["sets"]
        too_long = np.array([len(tokenizer("passage: " + t, truncation=False)["input_ids"]) for t in texts]) > 512
        results[dataset] = out = {"pct_docs_truncated": float(100 * too_long.mean())}
        for name, records in sets.items():
            out[name] = {}
            for group, flag in (("truncated", True), ("not_truncated", False)):
                # a query counts as truncated when all of its relevant documents exceed the limit
                subset = [r for r in records if all(too_long[g] for g in r["gold"]) == flag]
                out[name][group] = {"n": len(subset), **{
                    f"{a}-{b}": float(100 * np.mean([r[a] - r[b] for r in subset])) if subset else None for a, b in PAIRS}}
                if len(subset) >= 30:
                    out[name][group]["CI RC-R"] = interval(subset, "RC", "R")
        if "unseen" in sets:  # sensitivity: drop unseen questions that are close to a sampled one
            known = [set(core.tokenize(r["q"])) for r in sets["main"]]
            kept = []
            for r in sets["unseen"]:
                words = set(core.tokenize(r["q"]))
                if not any(len(words & k) >= NEAR_DUPLICATE * len(words | k) for k in known):
                    kept.append(r)
            out["n_near_duplicates"] = len(sets["unseen"]) - len(kept)
            out["RE-R without near duplicates"] = interval(kept, "RE", "R")
        print(dataset, json.dumps(out))
    with open(os.path.join(core.HERE, "results_truncation.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
