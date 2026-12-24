"""Compare representations using frozen queries, cached indexes and production scoring.

This is a retrieval ablation, not a Full Solution or a 31-method benchmark.
No transformation, query rewrite or reranking is performed. Raw embeddings are
created only with --build-raw; all existing transformed/query vectors are reused.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from vietraglab.artifacts import load_artifact, save_artifact
from vietraglab.data import RetrievalDataset, dataset_fingerprints
from vietraglab.metrics import evaluate, per_query_metric
from vietraglab.query_formula.reformulation import load_reformulations
from vietraglab.retrieval.bm25 import bm25_scores
from vietraglab.retrieval.fusion import hybrid_scores
from vietraglab.retrieval.openai import token_count
from vietraglab.retrieval.presets import PRESETS, contract_from_manifest, resolve_embedding_contract
from vietraglab.retrieval.store import encode_texts
from vietraglab.significance import paired_bootstrap
from vietraglab.transformations.retrieval import (
    combine_parent_channels,
    load_transformation_index,
    max_pool_parent_scores,
    rank_parent_scores,
)
from vietraglab.transformations.serialization import build_raw_records

ACTIVE = ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC", "ViRHE4QA", "ALQAC",
          "ZaloLegalQA", "ViNewsQA", "ViMedAQA", "UIT-ViQuAD2"]
METRICS = ["Precision@1", "Recall@10", "MRR@10", "nDCG@10", "Recall@20"]
ROOT = Path(__file__).resolve().parents[3]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.name == "execution.status.json" and "state" in value:
        value = {**value, "status": value["state"]}
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def local(path):
    return ROOT / path.removeprefix("/app/") if path.startswith("/app/") else Path(path)


def now():
    return datetime.now(timezone.utc).isoformat()


def source_inputs(row):
    path = ROOT / "eval/outputs" / row["reference_artifact"]
    artifact = load_artifact(str(path))
    assert artifact.metadata["query_mode"] == "reformulated"
    assert artifact.original_questions and artifact.metadata["query_reformulation"]
    frozen = RetrievalDataset(artifact.original_questions, artifact.contexts,
                              artifact.gold_lists, artifact.qids, artifact.doc_ids)
    identity = dataset_fingerprints(frozen)
    assert identity == artifact.metadata["dataset_identity"], "Frozen identity mismatch"
    reformulation = ROOT / "eval/outputs" / row["shared_reformulation"]
    payload = load_reformulations(str(reformulation), artifact.original_questions,
                                 artifact.qids, dataset_identity=identity)
    assert [q["vietnamese_query"] for q in payload["queries"]] == artifact.questions
    assert payload["metadata"] == artifact.metadata["query_reformulation"]
    branches = artifact.metadata["dense_branches"]
    assert len(branches) == 4
    assert {b["model"] for b in branches} == {c.model_id for c in PRESETS.values()}
    usage = json.loads((path.parent / "usage.json").read_text())["query_embeddings"]
    return path, artifact, identity, reformulation, branches, usage


def query_vectors(cache, key, questions, dimension):
    meta = json.loads((cache / f"{key}.json").read_text())
    expected = [hashlib.sha256(q.encode()).hexdigest() for q in questions]
    assert meta["configuration"]["role"] == "query"
    assert meta["configuration"]["text_sha256"] == expected
    array = np.load(cache / f"{key}.npy")
    assert array.shape == (len(questions), dimension) and np.isfinite(array).all()
    assert np.allclose(np.linalg.norm(array, axis=1), 1, atol=1e-4)
    return array, meta["configuration"]


def reusable_raw_openai(cache, contexts, contract, telemetry):
    """Validate older role-free OpenAI caches before reusing unchanged inputs.

    OpenAI has no role/task/prompt distinction. Older error-on-overflow and new
    right-truncate contracts are equivalent only when every input fits.
    Local-model legacy caches lack revision/task/length evidence and are excluded.
    """
    if contract.backend != "openai" or contract.dimension != 3072:
        return None
    wanted = [hashlib.sha256(t.encode()).hexdigest() for t in contexts]
    for path in cache.glob("*.json"):
        metadata = json.loads(path.read_text())
        config = metadata.get("configuration", {})
        if config.get("version") not in {1, 2}:
            continue
        if config.get("model") != contract.model_id or config.get("backend") != "openai":
            continue
        if config.get("prefix") != contract.document_prefix or config.get("dimension") not in {None, 3072}:
            continue
        hashes = config.get("text_sha256", [])
        positions = {h: i for i, h in enumerate(hashes)}
        if not set(wanted).issubset(positions):
            continue
        if any(token_count(t, contract.model_id) > (contract.max_length or 8192) for t in contexts):
            continue
        vectors = np.load(path.with_suffix(".npy"))
        if vectors.shape != (len(hashes), 3072) or not np.isfinite(vectors).all():
            continue
        assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4)
        telemetry.update({"cache_hit": True, "legacy_cache_reused": str(path),
            "cache_key": path.stem, "api_requests_current": 0,
            "validation": "same model/dimension/prefix; exact per-text SHA256 alignment; every input fits current limit",
            "legacy_cache_sha256": sha(path.with_suffix(".npy")),
            "api_usage_reused": metadata.get("api_usage", {})})
        return np.asarray(vectors[[positions[h] for h in wanted]], dtype=np.float32)
    return None


def lexical_fusion(parents, dense, lexical):
    if np.isfinite(dense).all():
        return hybrid_scores(dense, lexical, alpha=.7)
    # A document without anchors remains eligible through BM25 alone. Never
    # normalize -inf as if it were a finite cosine score or silently lose qrels.
    ids, fused = combine_parent_channels(
        {"dense": (parents, dense), "bm25": (parents, lexical)},
        weights={"dense": .7, "bm25": .3})
    assert ids == parents and np.isfinite(fused).all()
    return fused


def dataset_run(args, row):
    source, artifact, identity, rewrite, branches, usage = source_inputs(row)
    out = args.output / row["dataset"]
    out.mkdir(parents=True, exist_ok=True)
    source_hash = sha(source)
    indices = [load_transformation_index(local(b["extraction_index"])) for b in branches]
    parents = list(indices[0].sources)
    assert set(parents) == set(artifact.doc_ids)
    doc_position = {d: i for i, d in enumerate(artifact.doc_ids)}
    reorder = [doc_position[d] for d in parents]
    for index in indices:
        assert set(index.sources) == set(parents)
        assert all(index.sources[d].text == artifact.contexts[doc_position[d]] for d in parents)
    raw_records = build_raw_records([indices[0].sources[d] for d in artifact.doc_ids])
    raw_inputs = [record.embedding_text for record in raw_records]
    lexical = bm25_scores(artifact.questions, artifact.contexts, k1=1.5, b=0.75)[:, reorder]
    channels = {arm: {} for arm in ["extraction", "anchors", "combined", "raw"]}
    index_evidence = []
    raw_blockers = []
    coverage = {}
    by_model = {}
    started = time.perf_counter()
    for position, (branch, extraction, query_usage) in enumerate(zip(branches, indices, usage)):
        anchors = load_transformation_index(local(branch["anchor_index"]))
        assert anchors.sources == extraction.sources
        assert anchors.metadata.get("embedding_contract") == extraction.metadata.get("embedding_contract")
        contract = contract_from_manifest(extraction.metadata)
        query, config = query_vectors(args.cache, query_usage["cache_key"], artifact.questions,
                                     int(extraction.metadata["dimension"]))
        legacy_contract = contract.preset == "legacy"
        if legacy_contract:
            assert contract.backend == "openai" and contract.model_id == PRESETS["openai"].model_id
            assert extraction.metadata["embedding_prefix"] == "" and extraction.metadata["query_prefix"] == ""
            assert extraction.metadata["dimension"] == 3072
            long_input = extraction.metadata["embedding_cache"]["long_input"]
            assert long_input["max_tokens_before"] <= 8192 and long_input["truncated_inputs"] == 0
            contract = resolve_embedding_contract(preset="openai", max_length=config.get("max_length"),
                long_input_strategy=config["long_input_strategy"])
            # The cached legacy query contract has no max_length field. Retain
            # that exact query provenance while using the documented raw limit.
            if config.get("max_length") is None:
                contract = replace(contract, max_length=None)
        role = contract.for_role("query")
        assert config["model"] == contract.model_id and config["backend"] == contract.backend
        assert config["prefix"] == role["prefix"] and config["revision"] == contract.revision
        assert config["code_revision"] == contract.code_revision and config["task"] == role["task"]
        assert config["max_length"] == contract.max_length
        arm_channels = {}
        for arm, index in [("extraction", extraction), ("anchors", anchors)]:
            indexed = {r.parent_doc_id for r in index.records}
            assert indexed.issubset(set(parents))
            missing = [d for d in parents if d not in indexed]
            coverage[f"{contract.preset}-{arm}"] = {
                "parent_count": len(parents), "indexed_parent_count": len(indexed),
                "missing_parent_ids": missing,
                "policy": "keep full frozen qrels; unavailable dense scores stay -inf; no raw fallback"}
            ids, pooled, _ = max_pool_parent_scores(query @ index.embeddings.T, index.records,
                                                    source_order=parents)
            assert ids == parents
            _, normalized = combine_parent_channels({arm: (ids, pooled)})
            arm_channels[arm] = (ids, pooled)
            channels[arm][str(position)] = (ids, normalized)
        combined = combine_parent_channels(arm_channels, weights={"extraction": .5, "anchors": .5})
        channels["combined"][str(position)] = combined
        if args.build_raw:
            telemetry = {}
            raw_root = out / "raw-indexes" / contract.preset
            raw_root.mkdir(parents=True, exist_ok=True)
            dump(raw_root / "execution.status.json", {"state": "RUNNING", "started_at": now()})
            print(f'{row["dataset"]}: raw document embedding {contract.preset}', flush=True)
            try:
                raw_contract = replace(contract, long_input_strategy="right_truncate",
                    max_length=8192 if contract.backend == "openai" and contract.max_length is None else contract.max_length)
                vectors = reusable_raw_openai(args.cache, raw_inputs, raw_contract, telemetry)
                if vectors is None:
                    local_batch = 1 if contract.preset == "jina" else args.batch_size
                    vectors = encode_texts(raw_inputs, model_name=contract.model_id,
                        backend=contract.backend, contract=raw_contract, role="document",
                        batch_size=local_batch, cache_dir=str(args.cache), device="cpu",
                        cpu_attention_backend="torch-sdpa-v1" if contract.preset == "jina" and args.jina_cpu_sdpa else None,
                        env_file=str(ROOT / ".env"), telemetry=telemetry)
                np.save(raw_root / "embeddings.npy", vectors)
                dump(raw_root / "records.json", [record.to_dict() for record in raw_records])
                dump(raw_root / "manifest.json", {"dataset": row["dataset"], "arm": "raw",
                    "embedding_contract": raw_contract.to_dict(), "dimension": vectors.shape[1],
                    "doc_ids": artifact.doc_ids, "dataset_identity": identity,
                    "source_artifact": str(source), "source_artifact_sha256": source_hash,
                    "embedding_cache": telemetry, "raw_serialization": "production build_raw_records: optional title + unmodified context; one record per parent",
                    "device": "cpu", "batch_size": 1 if contract.preset == "jina" else args.batch_size,
                    "cpu_attention_backend": "torch-sdpa-v1" if contract.preset == "jina" and args.jina_cpu_sdpa else None,
                    "embeddings_sha256": sha(raw_root / "embeddings.npy")})
                dump(raw_root / "execution.status.json", {"state": "SUCCEEDED", "completed_at": now()})
                ids, raw_scores = combine_parent_channels({"raw": (parents, (query @ vectors.T)[:, reorder])})
                channels["raw"][str(position)] = (ids, raw_scores)
                arm_channels["raw"] = (ids, raw_scores)
            except Exception as exc:
                blocker = {"stage": f"raw-index/{contract.preset}", "error": str(exc)}
                raw_blockers.append(blocker)
                dump(raw_root / "execution.status.json", {"state": "FAILED", "completed_at": now(), **blocker})
                print(f'{row["dataset"]}: BLOCKED {blocker}', flush=True)
        by_model[contract.preset] = {}
        for arm, (ids, scores) in arm_channels.items():
            for label, matrix in [("dense", scores), ("hybrid", lexical_fusion(ids, scores, lexical))]:
                ranks = [[doc_position[ids[i]] for i in r] for r in rank_parent_scores(ids, matrix, 100)]
                by_model[contract.preset][f"{arm}-{label}"] = evaluate(ranks, artifact.gold_lists,
                    ks=[1, 3, 5, 10, 20, 50, 100], num_docs=len(parents))
        index_evidence.append({"model": contract.preset, "contract": contract.to_dict(),
            "legacy_contract": legacy_contract,
            "query_cache_key": query_usage["cache_key"],
            "query_cache_sha256": sha(args.cache / f'{query_usage["cache_key"]}.npy'),
            **{f"{arm}_index": {"path": str(local(branch[key])), "manifest_sha256": sha(local(branch[key]) / "manifest.json"),
               "embeddings_sha256": sha(local(branch[key]) / "embeddings.npy")}
               for arm, key in [("extraction", "extraction_index"), ("anchors", "anchor_index")]}})
        print(f'{row["dataset"]}: scored {contract.preset}', flush=True)
    dump(out / "metrics.by-model.json", by_model)
    dump(out / "representation-coverage.json", coverage)
    shared_preparation_seconds = time.perf_counter() - started
    results = {}
    for arm, model_channels in channels.items():
        if len(model_channels) != 4:
            continue  # Explicit blockers below; never label a subset as all-model.
        ids, dense = combine_parent_channels(model_channels, weights={str(i): .25 for i in range(4)})
        for label, matrix in [("dense", dense), ("hybrid", lexical_fusion(ids, dense, lexical))]:
            method_started = time.perf_counter()
            name = f"{arm}-{label}"
            directory = out / "runs" / name
            rank_positions = rank_parent_scores(ids, matrix, 100)
            ranks = [[doc_position[ids[i]] for i in r] for r in rank_positions]
            scores = [[float(matrix[q, i]) for i in r] for q, r in enumerate(rank_positions)]
            ranking_seconds = time.perf_counter() - method_started
            metrics = evaluate(ranks, artifact.gold_lists, ks=[1, 3, 5, 10, 20, 50, 100], num_docs=len(parents))
            metadata = {**artifact.metadata, "stage": "representation-ablation", "method": name,
                "created_at": now(), "classification": "RETRIEVAL_ONLY",
                "vector_search_backend": "numpy", "exact": True,
                "qdrant_prefetch_k": None, "qdrant_hnsw_ef": None, "qdrant_exact": None,
                "qdrant_cache_dir": None, "source_artifact": str(source),
                "source_artifact_sha256": source_hash, "query_reformulation_file": str(rewrite),
                "query_reformulation_file_sha256": sha(rewrite), "dataset_identity": identity,
                "dense_weights": [.25] * 4, "candidate_k": 100, "reranker": None,
                "representation": arm, "representation_weights": {"extraction": .5, "anchors": .5}
                   if arm == "combined" else {arm: 1.0},
                "bm25_alpha": .7 if label == "hybrid" else None,
                "bm25_corpus": "raw" if label == "hybrid" else None,
                "bm25_k1": 1.5 if label == "hybrid" else None, "bm25_b": .75 if label == "hybrid" else None,
                "dense_branches": [{**branch, "weight": .25,
                    "raw_index": str(out / "raw-indexes" / evidence["model"]) if arm == "raw" else None,
                    "extraction_index": branch["extraction_index"] if arm in {"extraction", "combined"} else None,
                    "anchor_index": branch["anchor_index"] if arm in {"anchors", "combined"} else None,
                    "representation_weights": {"extraction": .5, "anchors": .5} if arm == "combined" else {arm: 1.0}}
                    for branch, evidence in zip(branches, index_evidence)],
                "index_evidence": index_evidence, "scope": "frozen queries/corpus from retained run; no new sampling",
                "representation_coverage": coverage,
                "seed": 42}
            run = replace(artifact, rankings=ranks, scores=scores, metadata=metadata)
            save_artifact(run, str(directory / "artifact.json.gz"))
            dump(directory / "metrics.json", metrics)
            dump(directory / "ranks.json", {qid: [artifact.doc_ids[i] for i in r] for qid, r in zip(run.qids, ranks)})
            dump(directory / "usage.json", {"query_api_requests_current": 0, "transform_api_requests_current": 0,
                "raw_embedding_manifests": [str(out / "raw-indexes" / e["model"] / "manifest.json") for e in index_evidence]
                    if arm == "raw" else [], "rerank_api_requests_current": 0})
            dump(directory / "execution.status.json", {"state": "SUCCEEDED", "completed_at": now()})
            dump(directory / "timing.json", {
                "measurement_kind": "shared-preparation-and-saved-score-ranking",
                "dataset_preparation_seconds_shared": shared_preparation_seconds,
                "method_ranking_seconds": ranking_seconds,
                "latency_distribution": None,
                "note": "shared preparation includes cache/index work and optional raw embedding; method timing only ranks saved scores, excludes fusion/inference, and is not query latency",
            })
            results[name] = {"path": str(directory), "metrics": metrics}
            if name == "combined-hybrid":
                agreement = np.mean([a == b for a, b in zip(ranks, artifact.rankings)])
                audit = {"source_backend": artifact.metadata.get("vector_search_backend"),
                    "new_backend": "numpy", "identical_top100_fraction": float(agreement),
                    "source_artifact_sha256": source_hash,
                    "metric_deltas": {k: metrics[k]-evaluate(artifact.rankings, artifact.gold_lists,
                         ks=[1,10,20], num_docs=len(parents))[k] for k in METRICS}}
                dump(out / "prior-run-audit.json", audit)
                if audit["source_backend"] == "numpy":
                    # BLAS implementations can reorder almost equal float32
                    # scores. Verify candidate identity and bound every changed
                    # score/rank before accepting a numerical reproduction.
                    tolerance = 2e-5
                    differences = []
                    for q, (before, after) in enumerate(zip(artifact.rankings, ranks)):
                        old_scores = dict(zip(before, artifact.scores[q]))
                        new_scores = dict(zip(after, scores[q]))
                        assert set(before) == set(after), "Reproduction changed candidate set"
                        assert max(abs(old_scores[d]-new_scores[d]) for d in before) < tolerance
                        if before != after:
                            changed = [i for i, d in enumerate(before) if d != after[i]]
                            gap = max(abs(new_scores[before[i]]-new_scores[after[i]]) for i in changed)
                            assert gap < tolerance, "Reproduction changed non-tied rankings"
                            differences.append({"qid": artifact.qids[q], "positions": changed,
                                                "max_swapped_score_gap": gap})
                    assert all(abs(d) < 1e-12 for d in audit["metric_deltas"].values()), audit
                    audit.update({"numerical_tolerance": tolerance,
                                  "near_tie_reorders": differences, "fixed_metric_reproduction": True})
                    dump(out / "prior-run-audit.json", audit)
    comparisons = {}
    if "raw-dense" in results:
        for label in ["dense", "hybrid"]:
            baseline = load_artifact(str(Path(results[f"raw-{label}"]["path"]) / "artifact.json.gz"))
            for arm in ["extraction", "anchors", "combined"]:
                treatment = load_artifact(str(Path(results[f"{arm}-{label}"]["path"]) / "artifact.json.gz"))
                comparisons[f"{arm}-{label}-vs-raw"] = {metric: paired_bootstrap(
                    per_query_metric(baseline.rankings, artifact.gold_lists, metric, num_docs=len(parents)),
                    per_query_metric(treatment.rankings, artifact.gold_lists, metric, num_docs=len(parents)),
                    samples=10000, seed=42) for metric in METRICS}
    dump(out / "comparison.json", comparisons)
    assert sha(source) == source_hash
    summary = {"dataset": row["dataset"], "num_queries": len(artifact.questions), "num_documents": len(parents),
        "status": "PARTIAL" if raw_blockers or not args.build_raw else "SUCCEEDED",
        "blockers": raw_blockers or ([] if args.build_raw else [{"stage": "raw", "error": "--build-raw not enabled"}]),
        "representation_coverage": coverage, "results": results}
    dump(out / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/vietraglab/embeddings")
    parser.add_argument("--build-raw", action="store_true")
    parser.add_argument("--dataset", choices=ACTIVE, action="append")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--jina-cpu-sdpa", action="store_true",
                        help="opt into numerically checked fp32 CPU attention; separately versioned embedding cache")
    args = parser.parse_args()
    args.output = args.output.resolve()
    registry = json.loads((ROOT / "eval/outputs/latest/index.json").read_text())
    rows = [next(r for r in registry["datasets"] if r["dataset"] == n) for n in (args.dataset or ACTIVE)]
    preflight = {"created_at": now(), "datasets": rows, "output_root": str(args.output),
        "scope": "reuse complete frozen corpus and query/qrels scope of retained runs; no new sampling",
        "query_mode": "reformulated", "presets": ["e5", "openai", "aiteamvn", "jina"],
        "model_weights": [.25]*4, "representations": {"raw": 1, "extraction": 1, "anchors": 1},
        "control": {"extraction": .5, "anchors": .5}, "dense_bm25": [[1,0],[.7,.3]],
        "bm25_corpus": "raw", "candidate_k": 100, "reranker": None, "top_k": None,
        "raw_serialization": "production build_raw_records; optional source title + body",
        "raw_long_input_policy": "right_truncate at each model's configured/native limit; telemetry persisted",
        "jina_cpu_attention_backend": "torch-sdpa-v1" if args.jina_cpu_sdpa else None,
        "metrics_cutoffs": [1,3,5,10,20,50,100], "seed": 42, "bootstrap_samples": 10000,
        "vector_search_backend": "numpy", "exact": True, "build_missing_raw_embeddings": args.build_raw}
    args.output.mkdir(parents=True, exist_ok=True)
    phase = "raw" if args.build_raw else "transformed"
    subset = "-".join(args.dataset or ["all-active"])
    dump(args.output / f"preflight-{subset}-{phase}.json", preflight)
    if not (args.output / "preflight.json").exists():
        dump(args.output / "preflight.json", preflight)
    summaries = []
    for row in rows:
        directory = args.output / row["dataset"]
        if (directory / "summary.json").exists():
            previous = json.loads((directory / "summary.json").read_text())
            if previous["status"] == "SUCCEEDED":
                for result in previous["results"].values():
                    run = load_artifact(str(Path(result["path"]) / "artifact.json.gz"))
                    assert run.metadata["query_mode"] == "reformulated"
                    assert sha(run.metadata["source_artifact"]) == run.metadata["source_artifact_sha256"]
                    assert sha(run.metadata["query_reformulation_file"]) == run.metadata["query_reformulation_file_sha256"]
                    assert json.loads((Path(result["path"])/"metrics.json").read_text()) == result["metrics"]
                summaries.append(previous)
                continue
        if not row.get("reference_artifact"):
            summary = {"dataset": row["dataset"], "status": "BLOCKED", "results": {},
                "blockers": [{"stage": "transform/index", "error": "No complete extraction/anchor indexes or transformed retrieval source; do not use raw fallback."}]}
        else:
            try:
                summary = dataset_run(args, row)
            except Exception as exc:
                summary = {"dataset": row["dataset"], "status": "BLOCKED", "results": {},
                           "blockers": [{"stage": "representation benchmark", "error": str(exc)}]}
                print(f'{row["dataset"]}: BLOCKED {exc}', flush=True)
        dump(directory / "summary.json", summary)
        summaries.append(summary)
        dump(args.output / "summary.json", summaries)
    dump(args.output / "summary.json", summaries)
    print(json.dumps([{k:s[k] for k in ["dataset","status","blockers"]} for s in summaries], indent=2))


if __name__ == "__main__":
    main()
