"""Plan, execute and summarize immutable retrieval experiment campaigns.

The executor separates actual cached-query search from quality-only cached-score
fusion. It never creates paid assets or calls historical batch timing latency.
"""

import argparse
import csv
import hashlib
import json
import re
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from ..artifacts import RunArtifact, load_artifact, save_artifact
from ..metrics import evaluate
from .benchmark_timing import benchmark_queries, environment
from .campaign_progress import ProcessLog, QueryCheckpoint, WriterLock, atomic_json, process_status
from .experiment_matrix import DATASETS, build_matrix
from .experiment_search import FrozenSearch, sha256

PROTOCOL = {
    "candidate_k": 100, "ks": [1, 10, 20, 50, 100], "bm25_k1": 1.5, "bm25_b": .75,
    "rrf_constant": 60, "rrf_depth": 100, "seed": 42, "repeats": 3,
    "warmup_queries": 10, "vector_search_backend": "numpy", "exact": True,
    "reranker": None, "measurement_kind": "cached-query-search",
}
REQUIRED = ("artifact.json.gz", "metrics.json", "timing.json", "latency.jsonl", "ranks.json", "usage.json")
METRICS = ("Precision@1", "Recall@10", "MRR@10", "nDCG@10", "Recall@20")


def now():
    return datetime.now(timezone.utc).isoformat()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def implementation():
    root = Path(__file__).resolve().parents[1]
    files = (
        "evaluation/experiment_campaign.py", "evaluation/experiment_matrix.py",
        "evaluation/experiment_search.py", "evaluation/benchmark_timing.py",
        "evaluation/campaign_progress.py",
        "evaluation/score_cache.py",
        "metrics.py", "data.py", "artifacts.py", "retrieval/fusion.py",
        "retrieval/bm25.py", "retrieval/lexical_index.py", "transformations/retrieval.py",
        "query_formula/reformulation.py",
    )
    return {"source_hashes": {name: sha256(root / name) for name in files}, "environment": environment()}


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_json(path, value)


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        fields = list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v) if isinstance(v, (list, tuple, dict)) else v for k, v in row.items()})


def plan_campaign(config, root):
    """Freeze the matrix once; a changed protocol requires a new campaign ID."""
    identifier = config["campaign_id"]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", identifier):
        raise ValueError("campaign_id must be a safe directory name")
    if set(config) - {"campaign_id", "matrix_version", "datasets", "paper_champions", "reranker", "protocol", "sampling"}:
        raise ValueError("unknown campaign configuration fields")
    if set(config.get("protocol", {})) - set(PROTOCOL):
        raise ValueError("unknown protocol fields")
    protocol = {**PROTOCOL, **config.get("protocol", {})}
    if config.get("sampling"):
        sampling = config["sampling"]
        if sampling.get("corpus_scope") != "sampled-pairs" or not isinstance(sampling.get("max_pairs"), int) or sampling["max_pairs"] <= 0:
            raise ValueError("paper sampling must explicitly declare positive max_pairs and sampled-pairs corpus")
    if protocol["reranker"] is not None or protocol["measurement_kind"] not in ("cached-query-search", "cached-score-fusion"):
        raise ValueError("this executor supports retrieval-only search or quality-only score fusion")
    if protocol["vector_search_backend"] != "numpy" or protocol["exact"] is not True:
        raise ValueError("cached campaign requires exact NumPy search")
    if protocol["candidate_k"] <= 0 or protocol["repeats"] <= 0 or protocol["warmup_queries"] < 0:
        raise ValueError("invalid candidate depth or timing repetitions")
    if protocol["rrf_constant"] <= 0 or protocol["rrf_depth"] <= 0:
        raise ValueError("invalid RRF parameters")
    if not {1, 10, 20}.issubset(protocol["ks"]) or any(not isinstance(k, int) or k <= 0 for k in protocol["ks"]):
        raise ValueError("metric cutoffs must include 1, 10 and 20")
    if protocol["bm25_k1"] <= 0 or not 0 <= protocol["bm25_b"] <= 1:
        raise ValueError("invalid BM25 parameters")
    matrix = build_matrix(config)
    manifest = {"schema_version": 1, "campaign_id": identifier, "config": config,
                "protocol": protocol, "methods": matrix, "classification": "RETRIEVAL_ONLY"}
    manifest["spec_sha256"] = fingerprint(manifest)
    directory = Path(root) / identifier
    path = directory / "campaign.json"
    if path.exists():
        existing = json.loads(path.read_text())
        if existing != manifest:
            raise ValueError("existing campaign differs; choose a new campaign_id")
        return directory
    directory.mkdir(parents=True, exist_ok=False)
    write_json(path, manifest)
    write_csv(directory / "matrix.csv", matrix)
    summarize(directory)
    return directory


def read_manifest(directory):
    manifest = json.loads((directory / "campaign.json").read_text())
    expected = manifest.pop("spec_sha256")
    if fingerprint(manifest) != expected:
        raise ValueError("campaign manifest was modified")
    manifest["spec_sha256"] = expected
    return manifest


def method_directory(directory, row):
    return directory / "datasets" / row["dataset"] / row["plan"] / row["id"]


def attempts(directory):
    return sorted(directory.glob("attempt-[0-9][0-9][0-9][0-9]")) if directory.exists() else []


def validate_result(path, row, manifest):
    status = json.loads((path / "execution.status.json").read_text())
    if status.get("status") != "SUCCEEDED":
        raise ValueError("attempt did not succeed")
    hashes = json.loads((path / "artifacts.sha256.json").read_text())
    for name in REQUIRED:
        if hashes.get(name) != sha256(path / name):
            raise ValueError(f"result hash mismatch: {name}")
    artifact = load_artifact(str(path / "artifact.json.gz"))
    metadata = artifact.metadata
    runtime = json.loads((path.parents[4] / "implementation.json").read_text())
    if metadata.get("implementation_sha256") != fingerprint(runtime):
        raise ValueError("result implementation provenance mismatch")
    if metadata.get("campaign_spec_sha256") != manifest["spec_sha256"] or metadata.get("method_spec") != row:
        raise ValueError("result does not belong to this campaign/method")
    if metadata.get("query_mode") != row["query_mode"] or metadata.get("candidate_k") != manifest["protocol"]["candidate_k"]:
        raise ValueError("result query/search protocol mismatch")
    if row["query_mode"] == "reformulated" and (not metadata.get("query_reformulation") or not artifact.original_questions):
        raise ValueError("reformulated result has no query provenance")
    metrics = json.loads((path / "metrics.json").read_text())
    actual = evaluate(artifact.rankings, artifact.gold_lists, ks=manifest["protocol"]["ks"], num_docs=len(artifact.contexts))
    if actual != metrics:
        raise ValueError("metrics do not match artifact rankings")
    timing = json.loads((path / "timing.json").read_text())
    if timing.get("measurement_kind") != manifest["protocol"]["measurement_kind"]:
        raise ValueError("timing boundary does not match campaign")
    return artifact, metrics, timing


def select_methods(manifest, *, dataset=None, method=None, method_ids=None):
    if method is not None and method_ids is not None:
        raise ValueError('choose method or method_ids, not both')
    candidates = [r for r in manifest['methods'] if dataset is None or r['dataset'] == dataset]
    if method_ids is not None:
        unknown = set(method_ids) - {r['id'] for r in candidates}
        if unknown:
            raise ValueError(f'unknown method IDs in selected scope: {sorted(unknown)}')
    return [r for r in candidates if (method is None or r['id'] == method)
            and (method_ids is None or r['id'] in method_ids)]


def run_campaign(directory, bindings, *, dataset=None, method=None, method_ids=None):
    directory = Path(directory)
    manifest = read_manifest(directory)
    if set(bindings) - set(DATASETS):
        raise ValueError("bindings include out-of-scope dataset names")
    selected = select_methods(manifest, dataset=dataset, method=method, method_ids=method_ids)
    if not selected:
        raise ValueError("filters match no planned method")
    # Complete each plan in dataset-sized blocks, keeping one corpus resident.
    plan_order = {name: i for i, name in enumerate(("paper", "individual", "combinations"))}
    selected.sort(key=lambda row: (plan_order[row["plan"]], DATASETS.index(row["dataset"])))
    resume_argv = [sys.executable, "-m", "vietraglab.evaluation.experiment_campaign", "run",
                   "--campaign", str(directory.resolve()), "--assets", str((directory / "inputs.json").resolve())]
    if dataset is not None:
        resume_argv += ["--dataset", dataset]
    if method is not None:
        resume_argv += ["--method", method]
    if method_ids is not None:
        resume_argv += ["--methods", *sorted(method_ids)]
    with WriterLock(directory), ProcessLog(directory, dataset=dataset, method=method,
                                           working_directory=str(Path.cwd()), resume_argv=resume_argv) as process:
        try:
            runtime_path = directory / "implementation.json"
            runtime = implementation()
            if runtime_path.exists() and json.loads(runtime_path.read_text()) != runtime:
                raise ValueError("implementation or measurement environment changed; choose a new campaign_id")
            if not runtime_path.exists():
                write_json(runtime_path, runtime)
            inputs = directory / "inputs.json"
            if inputs.exists() and json.loads(inputs.read_text()) != bindings:
                raise ValueError("input bindings changed; choose a new campaign_id")
            if not inputs.exists():
                write_json(inputs, bindings)
            assets = {}
            for row in selected:
                if assets and row["dataset"] not in assets:
                    assets.clear()
                process.update(dataset=row["dataset"], method=row["id"], stage="assets-preflight",
                               attempt=None, completed_samples=0, total_samples=None)
                method_root = method_directory(directory, row)
                previous = attempts(method_root)
                setup_started = time.perf_counter()
                try:
                    if row["dataset"] not in assets:
                        assets[row["dataset"]] = FrozenSearch(bindings[row["dataset"]])
                    search = assets[row["dataset"]]
                    sampling = manifest["config"].get("sampling")
                    if sampling:
                        meta = search.dataset_metadata
                        checks = {"max_pairs": sampling["max_pairs"], "sample_seed": sampling["seed"],
                                  "corpus_scope": sampling["corpus_scope"], "upstream_commit": sampling["upstream_commit"],
                                  "prefer_unique": sampling["prefer_unique"], "dedup": sampling["dedup"]}
                        if any(meta.get(k) != value for k, value in checks.items()) or len(search.dataset.qids) > sampling["max_pairs"]:
                            raise ValueError("prepared dataset does not match declared paper sampling")
                    evidence = search.prepare(row, manifest["protocol"])
                    if previous and (previous[-1] / "execution.status.json").exists():
                        status = json.loads((previous[-1] / "execution.status.json").read_text())
                        if status.get("status") == "SUCCEEDED":
                            artifact, _, _ = validate_result(previous[-1], row, manifest)
                            if artifact.metadata["input_file_hashes"] != evidence:
                                raise ValueError("successful attempt's assets changed; choose a new campaign_id")
                            process.event("method-reused", dataset=row["dataset"], method=row["id"], attempt=str(previous[-1]))
                            continue
                except (KeyError, OSError, ValueError) as exc:
                    # Preserve successful attempts when evidence becomes invalid.
                    previous_status = previous[-1] / "execution.status.json" if previous else None
                    if previous_status and previous_status.exists() and json.loads(previous_status.read_text()).get("status") == "SUCCEEDED":
                        raise
                    method_root.mkdir(parents=True, exist_ok=True)
                    resume_blocked = previous and (previous[-1] / "checkpoint.sqlite").exists()
                    attempt = previous[-1] if resume_blocked else method_root / f"attempt-{len(previous) + 1:04d}"
                    attempt.mkdir(exist_ok=bool(resume_blocked))
                    write_json(attempt / "execution.status.json", {
                        "status": "BLOCKED", "stage": "assets-preflight", "error": str(exc), "at": now()})
                    process.update(status="BLOCKED", error=str(exc), attempt=str(attempt))
                    process.event("method-blocked", attempt=str(attempt), error=str(exc))
                    return 2
                method_root.mkdir(parents=True, exist_ok=True)
                resumable = previous and (previous[-1] / "checkpoint.sqlite").exists()
                attempt = previous[-1] if resumable else method_root / f"attempt-{len(previous) + 1:04d}"
                attempt.mkdir(exist_ok=bool(resumable))
                write_json(attempt / "execution.status.json", {"status": "RUNNING", "started_at": now()})
                process.update(attempt=str(attempt), stage="cached-query-search")
                process.event("method-resumed" if resumable else "method-started", dataset=row["dataset"], method=row["id"], attempt=str(attempt))
                started = time.perf_counter()
                try:
                    score_cache_info = None
                    score_preparation_seconds = 0
                    if manifest["protocol"]["measurement_kind"] == "cached-score-fusion":
                        process.update(stage="quality-score-preparation")
                        before_scores = time.perf_counter()
                        score_cache_info = search.prepare_score_cache(row, manifest["protocol"],
                            directory / "shared-score-cache", evidence,
                            progress=lambda done, total: process.update(score_preparation_queries=done, score_preparation_total=total))
                        score_preparation_seconds = time.perf_counter() - before_scores
                        process.update(stage="quality-score-fusion")
                    identity = {"schema_version": 1, "campaign": manifest["spec_sha256"],
                                "method": row, "implementation": fingerprint(runtime),
                                "input_file_hashes": evidence, "qids": search.dataset.qids}
                    with QueryCheckpoint(attempt / "checkpoint.sqlite", identity) as checkpoint:
                        results, timing, samples = benchmark_queries(
                            lambda qi: search.search(qi, row, manifest["protocol"]), search.dataset.qids,
                            repeats=manifest["protocol"]["repeats"],
                            warmup_queries=manifest["protocol"]["warmup_queries"], seed=manifest["protocol"]["seed"],
                            checkpoint=checkpoint,
                            progress=lambda done, total: process.update(completed_samples=done, total_samples=total))
                    process.update(stage="saving-results")
                    rankings, scores = map(list, zip(*results))
                    ds = search.dataset
                    metadata = {
                        "dataset": row["dataset"], "query_mode": row["query_mode"],
                        "query_reformulation": search.reformulation if row["query_mode"] == "reformulated" else None,
                        "dataset_identity": search.identity, "scope": search.binding["scope"],
                        "campaign_spec_sha256": manifest["spec_sha256"], "method_spec": row,
                        "implementation_sha256": fingerprint(runtime),
                        "candidate_k": manifest["protocol"]["candidate_k"],
                        "vector_search_backend": "numpy", "exact": True,
                        "classification": "RETRIEVAL_ONLY", "reranker": None,
                        "measurement_kind": manifest["protocol"]["measurement_kind"],
                        "score_cache": score_cache_info,
                        "representation_group": representation_group(row),
                        "input_file_hashes": evidence, "created_at": now(),
                        "vector_dtypes": {f"{m}/{a}": str(search.indexes[m, a][0].dtype)
                                          for m in row["models"] for a in row["representations"]},
                        "query_vectors": "validated persisted cache; inference excluded from timings",
                        "lexical_tokenizer": "vietraglab.retrieval.bm25.tokenize: lowercase Unicode regex",
                        "missing_representation_policy": "retain frozen qrels; no raw fallback; missing dense scores are -inf",
                    }
                    if search.binding.get("corpus_output_policy"):
                        metadata["corpus_output_policy"] = search.binding["corpus_output_policy"]
                        metadata["corpus_quality_validation"] = "diagnostic-only; generated content retained; no manual repair"
                        metadata["transformation_semantic_audit"] = "NOT_REQUIRED_BY_USER_PROTOCOL"
                    artifact = RunArtifact(
                        search.queries(row["query_mode"]), ds.contexts, ds.gold_lists, ds.qids,
                        rankings, scores, metadata, doc_ids=ds.doc_ids,
                        original_questions=ds.questions if row["query_mode"] == "reformulated" else [])
                    save_artifact(artifact, str(attempt / "artifact.json.gz"))
                    write_json(attempt / "metrics.json", evaluate(rankings, ds.gold_lists,
                               ks=manifest["protocol"]["ks"], num_docs=len(ds.contexts)))
                    timing.update({
                        "measurement_kind": manifest["protocol"]["measurement_kind"],
                        "includes": ["fusion", "normalization", "top-k"] if score_cache_info is not None else ["lexical scoring", "vector search", "parent aggregation", "fusion", "top-k"],
                        "excludes": ["query encoding", "live reformulation", "asset loading", "corpus transformation", "index construction", "artifact writing", "checkpoint/progress IO", "interruption gaps"],
                        "asset_preflight_seconds": started - setup_started,
                        "asset_preflight_note": "may reuse previously loaded assets; not independent cold-start time",
                        "live_end_to_end_latency": None,
                        "search_latency_measured": score_cache_info is None,
                        "score_cache_preparation_seconds": score_preparation_seconds,
                        "score_cache_note": "quality-only cached-score fusion timing excludes score generation; not retrieval latency" if score_cache_info is not None else None,
                    })
                    if score_cache_info is not None:
                        timing["excludes"] += ["vector search", "parent aggregation", "lexical scoring", "score-cache preparation"]
                    write_json(attempt / "timing.json", timing)
                    (attempt / "latency.jsonl").write_text("".join(json.dumps(s) + "\n" for s in samples))
                    write_json(attempt / "ranks.json", {qid: [ds.doc_ids[i] for i in ranks] for qid, ranks in zip(ds.qids, rankings)})
                    write_json(attempt / "usage.json", {"api_calls_current": 0, "asset_reuse": True,
                               "offline_stage_seconds": None, "offline_stage_note": "read producer stage timings; not measured by this search run"})
                    write_json(attempt / "artifacts.sha256.json", {n: sha256(attempt / n) for n in REQUIRED})
                    write_json(attempt / "execution.status.json", {"status": "SUCCEEDED", "completed_at": now(),
                               "attempt_wall_seconds": time.perf_counter() - started})
                    validate_result(attempt, row, manifest)
                    process.event("method-succeeded", dataset=row["dataset"], method=row["id"], attempt=str(attempt))
                except BaseException as exc:
                    write_json(attempt / "execution.status.json", {"status": "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED", "at": now(), "error": str(exc)})
                    process.event("method-interrupted" if isinstance(exc, KeyboardInterrupt) else "method-failed", attempt=str(attempt), error=str(exc))
                    raise
            return 0
        finally:
            summarize(directory)


def representation_group(row):
    if not row["models"] or row["representations"] == ["raw"]:
        return "raw-only"
    return "raw-plus-transformed" if "raw" in row["representations"] else "transformed-only"


def summarize(directory):
    directory = Path(directory)
    manifest = read_manifest(directory)
    active_writer = process_status(directory)["writer_active"]
    rows = []
    for spec in manifest["methods"]:
        previous = attempts(method_directory(directory, spec))
        row = {"dataset": spec["dataset"], "plan": spec["plan"], "method": spec["id"],
               "query_mode": spec["query_mode"], "representations": spec["representations"],
               "models": spec["models"], "representation_group": representation_group(spec),
               "lexical": spec["lexical"], "fusion": spec["fusion"],
               "model_weights": spec["model_weights"], "representation_weights": spec["representation_weights"],
               "dense_weight": spec["dense_weight"], "lexical_weight": spec["lexical_weight"],
               "measurement_kind": manifest["protocol"]["measurement_kind"],
               "status": "PLANNED", "evidence": "", "error": ""}
        if previous:
            path = previous[-1]
            row["evidence"] = str(path)
            try:
                status = json.loads((path / "execution.status.json").read_text())
                row["status"] = status["status"]
                if row["status"] == "RUNNING" and not active_writer:
                    row["status"] = "INTERRUPTED"
                row["error"] = status.get("error", "")
                if row["status"] == "SUCCEEDED":
                    _, metrics, timing = validate_result(path, spec, manifest)
                    row.update({k: metrics[k] for k in METRICS})
                    prefix = "quality_fusion" if timing["measurement_kind"] == "cached-score-fusion" else "cached_search"
                    row.update({f"{prefix}_{k}": timing[k] for k in (
                        "latency_ms_mean", "latency_ms_p50", "latency_ms_p95", "latency_ms_p99",
                        "throughput_queries_per_second", "measured_wall_seconds")})
            except (ValueError, KeyError, OSError) as exc:
                row.update(status="INVALID", error=str(exc))
        rows.append(row)
    write_json(directory / "summary.json", rows)
    write_csv(directory / "summary.csv", rows)
    complete = all(r["status"] == "SUCCEEDED" for r in rows)
    write_json(directory / "campaign.status.json", {
        "status": "SUCCEEDED" if complete else "PARTIAL", "classification": "RETRIEVAL_ONLY",
        "expected_methods": len(rows), "succeeded_methods": sum(r["status"] == "SUCCEEDED" for r in rows),
        "note": "no rerank; not Full Solution; no cross-dataset metric averaging", "updated_at": now()})
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("--config", type=Path, required=True)
    plan.add_argument("--output-root", type=Path, default=Path("eval/outputs/campaigns"))
    run = sub.add_parser("run")
    run.add_argument("--campaign", type=Path, required=True)
    run.add_argument("--assets", type=Path, required=True)
    run.add_argument("--dataset", choices=DATASETS)
    filters = run.add_mutually_exclusive_group()
    filters.add_argument("--method")
    filters.add_argument("--methods", nargs='+')
    summary = sub.add_parser("summary")
    summary.add_argument("--campaign", type=Path, required=True)
    status = sub.add_parser("status", help="show progress and kernel writer liveness")
    status.add_argument("--campaign", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "plan":
        print(plan_campaign(json.loads(args.config.read_text()), args.output_root))
    elif args.command == "run":
        def interrupted(signum, frame):
            raise KeyboardInterrupt(f"received signal {signum}; resume the same command")

        previous = signal.signal(signal.SIGTERM, interrupted)
        try:
            return run_campaign(args.campaign, json.loads(args.assets.read_text()), dataset=args.dataset, method=args.method, method_ids=args.methods)
        except KeyboardInterrupt:
            return 130
        finally:
            signal.signal(signal.SIGTERM, previous)
    elif args.command == "status":
        print(json.dumps(process_status(args.campaign), ensure_ascii=False, indent=2))
    else:
        summarize(args.campaign)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
