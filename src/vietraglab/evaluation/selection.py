"""Canonical five-metric winner selection from a complete 31-method matrix."""

from __future__ import annotations

import argparse
import json
import math
from itertools import combinations
from pathlib import Path

from ..transformations.models import stable_hash
from .verification import sha256, verify_retrieval

SELECTION_METRICS = ("Precision@1", "Recall@10", "MRR@10", "nDCG@10", "Recall@20")
PRESETS = ("e5", "openai", "aiteamvn", "jina")


def method_signature(artifact) -> tuple:
    metadata = artifact.metadata
    alpha = metadata.get("bm25_alpha")
    branches = metadata.get("dense_branches") or []
    if alpha == 0:
        return ((), "bm25")
    presets = [branch.get("embedding_contract", {}).get("preset") for branch in branches]
    if not presets or len(set(presets)) != len(presets) or any(preset not in PRESETS for preset in presets):
        raise ValueError("method must declare distinct supported dense presets")
    if alpha not in (None, 0.7):
        raise ValueError("canonical matrix requires dense-only or dense/BM25=0.7/0.3")
    if metadata.get("raw_fallback_only") or metadata.get("allow_partial_transform") or any(branch.get("raw_index") for branch in branches):
        raise ValueError("canonical transformed matrix cannot contain raw fallback/partial methods")
    for branch in branches:
        if not math.isclose(branch.get("weight", -1), 1 / len(branches)):
            raise ValueError("canonical matrix requires equal dense weights")
        if branch.get("representation_weights") != {"extraction": 0.5, "anchors": 0.5}:
            raise ValueError("canonical matrix requires extraction/anchors at 0.5/0.5")
    return (tuple(sorted(presets)), "dense" if alpha is None else "hybrid")


def select_winners(runs_dir: Path, *, reformulations: Path | None = None,
                   dataset=None, metrics: tuple[str, ...] = SELECTION_METRICS,
                   mode: str = "canonical") -> dict:
    if tuple(metrics) != SELECTION_METRICS:
        raise ValueError("canonical selection uses exactly Precision@1,Recall@10,MRR@10,nDCG@10,Recall@20")
    expected = {((), "bm25")}
    for size in range(1, 5):
        for subset in combinations(PRESETS, size):
            expected.update((tuple(sorted(subset)), kind) for kind in ("dense", "hybrid"))
    if mode == "primary-single-model-ablations":
        expected = {((), "bm25"), (tuple(sorted(PRESETS)), "dense"), (tuple(sorted(PRESETS)), "hybrid")}
        expected.update(((preset,), kind) for preset in PRESETS for kind in ("dense", "hybrid"))
    elif mode != "canonical":
        raise ValueError("unknown matrix mode")
    paths = sorted(path.parent for path in runs_dir.glob("*/artifact.json.gz"))
    if len(paths) != len(expected):
        raise ValueError(f"expected exactly {len(expected)} retrieval methods for {mode}, found {len(paths)}")
    methods, signatures, query_keys, search_keys = [], set(), set(), set()
    branch_contracts = {}
    primary = None
    for path in paths:
        artifact = verify_retrieval(path, dataset=dataset, reformulations=reformulations)
        signature = method_signature(artifact)
        if signature in signatures:
            raise ValueError(f"duplicate matrix method: {path}")
        signatures.add(signature)
        metadata = artifact.metadata
        query_keys.add(stable_hash({"identity": metadata["dataset_identity"], "qids": artifact.qids,
                                    "original": artifact.original_questions, "shared": artifact.questions,
                                    "reformulation": metadata["query_reformulation"]}))
        search_keys.add(stable_hash({key: metadata.get(key) for key in (
            "vector_search_backend", "qdrant_prefetch_k", "qdrant_hnsw_ef", "qdrant_exact", "candidate_k",
        )}))
        for branch in metadata.get("dense_branches", []):
            preset = branch.get("embedding_contract", {}).get("preset")
            value = stable_hash({key: branch.get(key) for key in ("embedding_contract", "extraction_index", "anchor_index")})
            if preset in branch_contracts and branch_contracts[preset] != value:
                raise ValueError(f"matrix changes the {preset} index/embedding contract")
            branch_contracts[preset] = value
        values = json.loads((path / "metrics.json").read_text())
        if any(metric not in values for metric in metrics):
            raise ValueError(f"selection metrics missing: {path}")
        row = {"method": path.name, "run_dir": str(path.resolve()),
               "source_artifact_sha256": sha256(path / "artifact.json.gz"),
               "dataset_identity": metadata["dataset_identity"], "candidate_k": 100,
               "metrics": {metric: float(values[metric]) for metric in metrics}}
        methods.append(row)
        if signature == (tuple(sorted(PRESETS)), "hybrid"):
            primary = row
    if signatures != expected or len(query_keys) != 1 or len(search_keys) != 1:
        raise ValueError("matrix must contain every required method with one shared query and search protocol")
    winners, selected_names = {}, set()
    for metric in metrics:
        best = max(row["metrics"][metric] for row in methods)
        names = sorted(row["method"] for row in methods if math.isclose(row["metrics"][metric], best, rel_tol=1e-12, abs_tol=1e-12))
        winners[metric] = {"value": best, "methods": names}
        selected_names.update(names)
    selected = [row for row in methods if row["method"] in selected_names]
    return {"version": 1, "protocol": "canonical-five-metric-selected-rerank" if mode == "canonical" else "primary-single-model-ablation-selected-rerank",
            "rule": "best or tied-best on at least one fixed selection metric",
            "selection_metrics": list(metrics), "retrieval_method_count": len(expected),
            "query_signature": next(iter(query_keys)), "winners_by_metric": winners,
            "selected_methods": selected,
            "strict_full_solution_primary": {**primary, "selected_winner": primary["method"] in selected_names}}


def persist_selection(path: Path, payload: dict) -> None:
    if path.exists():
        if json.loads(path.read_text()) != payload:
            raise ValueError("selection manifest changed; preserve it and use a new output path/checkpoint")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def selected_run_paths(payload: dict, *, include_primary: bool = True) -> list[Path]:
    if payload.get("protocol") != "canonical-five-metric-selected-rerank" or payload.get("selection_metrics") != list(SELECTION_METRICS):
        raise ValueError("not a canonical five-metric selection manifest")
    rows = list(payload["selected_methods"])
    primary = payload["strict_full_solution_primary"]
    if include_primary and primary["method"] not in {row["method"] for row in rows}:
        rows.append(primary)
    paths = []
    for row in rows:
        path = Path(row["run_dir"])
        if sha256(path / "artifact.json.gz") != row["source_artifact_sha256"]:
            raise ValueError(f"selected source artifact changed: {path}")
        paths.append(path)
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--reformulations", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metrics", default=",".join(SELECTION_METRICS))
    parser.add_argument("--mode", choices=("canonical", "primary-single-model-ablations"), default="canonical")
    args = parser.parse_args()
    try:
        payload = select_winners(args.runs_dir, reformulations=args.reformulations,
                                 metrics=tuple(args.metrics.split(",")), mode=args.mode)
        persist_selection(args.output, payload)
        for row in payload["selected_methods"]:
            print(row["run_dir"])
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"PARTIAL/BLOCKED: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
