"""Validate and consolidate a representation ablation without running paid stages."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from benchmark_representations import ACTIVE, METRICS, ROOT, dump, now, sha

from vietraglab.artifacts import load_artifact
from vietraglab.data import RetrievalDataset, dataset_fingerprints
from vietraglab.metrics import evaluate


def verify_dataset(directory: Path, summary: dict) -> dict:
    expected = {f"{arm}-{mode}" for arm in ("raw", "extraction", "anchors", "combined")
                for mode in ("dense", "hybrid")}
    assert set(summary["results"]) == expected, "Missing representation/mode"
    source = None
    evidence = []
    checked_files = {}

    def checked_sha(path):
        path = Path(path)
        if path not in checked_files:
            checked_files[path] = sha(path)
        return checked_files[path]

    for name, result in summary["results"].items():
        run_dir = Path(result["path"])
        assert run_dir.resolve() == (directory / "runs" / name).resolve()
        artifact = load_artifact(str(run_dir / "artifact.json.gz"))
        metadata = artifact.metadata
        assert metadata["query_mode"] == "reformulated"
        assert metadata["query_reformulation"] and artifact.original_questions
        assert artifact.questions == artifact.dense_questions
        assert metadata["candidate_k"] == 100 and metadata["seed"] == 42
        assert metadata["vector_search_backend"] == "numpy" and metadata["exact"]
        assert metadata["classification"] == "RETRIEVAL_ONLY" and metadata["reranker"] is None
        assert len(metadata["dense_branches"]) == 4 and metadata["dense_weights"] == [.25] * 4
        assert checked_sha(metadata["source_artifact"]) == metadata["source_artifact_sha256"]
        assert checked_sha(metadata["query_reformulation_file"]) == metadata["query_reformulation_file_sha256"]
        if source is None:
            source = load_artifact(metadata["source_artifact"])
        for field in ("questions", "dense_questions", "original_questions", "contexts", "gold_lists", "qids", "doc_ids"):
            assert getattr(artifact, field) == getattr(source, field), f"Changed frozen {field}"
        identity = dataset_fingerprints(RetrievalDataset(
            artifact.original_questions, artifact.contexts, artifact.gold_lists,
            artifact.qids, artifact.doc_ids))
        assert identity == metadata["dataset_identity"]
        assert metadata["representation"] == name.split("-")[0]
        if name.endswith("hybrid"):
            assert metadata["bm25_alpha"] == .7 and metadata["bm25_corpus"] == "raw"
        else:
            assert metadata["bm25_alpha"] is None and metadata["bm25_corpus"] is None
        for branch in metadata["index_evidence"]:
            cache = ROOT / ".cache/vietraglab/embeddings" / (branch["query_cache_key"] + ".npy")
            assert checked_sha(cache) == branch["query_cache_sha256"]
            for arm in ("extraction", "anchors"):
                index = branch[arm + "_index"]
                for filename, hash_key in (("manifest.json", "manifest_sha256"), ("embeddings.npy", "embeddings_sha256")):
                    assert checked_sha(Path(index["path"]) / filename) == index[hash_key]
        metrics = json.loads((run_dir / "metrics.json").read_text())
        assert metrics == result["metrics"]
        recomputed = evaluate(artifact.rankings, artifact.gold_lists,
                             ks=[1, 3, 5, 10, 20, 50, 100], num_docs=len(artifact.contexts))
        assert metrics == recomputed, "Metrics do not match artifact rankings"
        status = json.loads((run_dir / "execution.status.json").read_text())
        assert status.get("status", status.get("state")) == "SUCCEEDED"
        evidence.append({"method": name, "artifact": str(run_dir / "artifact.json.gz"),
                         "artifact_sha256": checked_sha(run_dir / "artifact.json.gz"),
                         "metrics": str(run_dir / "metrics.json"),
                         "execution_status": str(run_dir / "execution.status.json")})

    for model in ("e5", "openai", "aiteamvn", "jina"):
        index = directory / "raw-indexes" / model
        manifest = json.loads((index / "manifest.json").read_text())
        assert manifest["dataset_identity"] == identity and manifest["doc_ids"] == source.doc_ids
        assert checked_sha(manifest["source_artifact"]) == manifest["source_artifact_sha256"]
        vectors = np.load(index / "embeddings.npy", mmap_mode="r")
        assert vectors.shape == (len(source.doc_ids), manifest["dimension"])
        assert np.isfinite(vectors).all() and np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4)
        if manifest.get("embeddings_sha256"):
            assert checked_sha(index / "embeddings.npy") == manifest["embeddings_sha256"]
        status = json.loads((index / "execution.status.json").read_text())
        assert status.get("status", status.get("state")) == "SUCCEEDED"

    comparison = json.loads((directory / "comparison.json").read_text())
    assert set(comparison) == {f"{arm}-{mode}-vs-raw" for arm in ("extraction", "anchors", "combined")
                               for mode in ("dense", "hybrid")}
    assert all(set(values) == set(METRICS) for values in comparison.values())
    for name, values in comparison.items():
        arm, mode, _, _ = name.split("-")
        baseline = summary["results"][f"raw-{mode}"]["metrics"]
        treatment = summary["results"][f"{arm}-{mode}"]["metrics"]
        for metric, result in values.items():
            assert result["n_queries"] == len(source.questions)
            assert result["bootstrap_samples"] == 10000 and result["seed"] == 42
            assert abs(result["baseline"] - baseline[metric]) < 1e-12
            assert abs(result["treatment"] - treatment[metric]) < 1e-12
            assert abs(result["delta"] - (treatment[metric] - baseline[metric])) < 1e-12
    return {"dataset": summary["dataset"], "status": "VERIFIED", "checked_at": now(),
            "stages": {"frozen_scope": "VERIFIED", "shared_reformulated_query": "VERIFIED",
                       "cached_transformed_indexes": "VERIFIED", "four_raw_indexes": "VERIFIED",
                       "eight_retrieval_runs": "VERIFIED", "metrics": "VERIFIED",
                       "paired_bootstrap": str(directory / "comparison.json"), "rerank": "OUT_OF_SCOPE"},
            "runs": evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    summaries, checks = [], []
    for dataset in ACTIVE:
        directory = args.output.resolve() / dataset
        path = directory / "summary.json"
        summary = json.loads(path.read_text()) if path.exists() else {
            "dataset": dataset, "status": "RUNNING", "results": {}, "blockers": []}
        summaries.append(summary)
        if summary["status"] == "SUCCEEDED":
            try:
                checks.append(verify_dataset(directory, summary))
            except (AssertionError, KeyError, ValueError, OSError) as exc:
                checks.append({"dataset": dataset, "status": "FAILED_VERIFICATION", "error": str(exc)})
        else:
            checks.append({"dataset": dataset, "status": summary["status"],
                           "blockers": summary.get("blockers", [])})
    dump(args.output / "summary.json", summaries)
    status = "VERIFIED" if all(c["status"] == "VERIFIED" for c in checks) else "PARTIAL"
    dump(args.output / "handoff.json", {"created_at": now(), "status": status,
         "classification": "RETRIEVAL_ONLY", "requested_datasets": ACTIVE, "datasets": checks})
    print(json.dumps([{k: c[k] for k in ("dataset", "status")} for c in checks], indent=2))
    if any(c["status"] == "FAILED_VERIFICATION" for c in checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
