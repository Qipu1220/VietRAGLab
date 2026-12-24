"""Run the explicit VietRAGLab stages from one reproducible JSON config.

Run from the repository root with a canonical multi-vector config.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from vietraglab.artifacts import load_artifact
from vietraglab.config import BASELINE_NAMES, EXTENDED_RETRIEVAL_NAMES, RERANKABLE_NAMES, expected_matrix_runs
from vietraglab.metrics import per_query_metric
from vietraglab.observability import ExecutionLogger
from vietraglab.retrieval.elasticsearch import _read_env_value
from vietraglab.significance import paired_bootstrap

BENCHMARK_LOGGER = ExecutionLogger()


def _run(args: list[str]) -> None:
    command = [sys.executable, "-m", "vietraglab.cli", *args]
    _run_logged(command, stage=args[0])


def _run_script(script: str, args: list[str], *, stage: str) -> None:
    _run_logged([sys.executable, script, *args], stage=stage)


def _run_logged(command: list[str], *, stage: str) -> None:
    print("\n$", " ".join(command), flush=True)
    started = time.perf_counter()
    BENCHMARK_LOGGER.event("benchmark.step.started", stage=stage, command=command)
    try:
        result = subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        BENCHMARK_LOGGER.event(
            "benchmark.step.failed", level="ERROR", stage=stage, command=command,
            exit_code=exc.returncode, duration_seconds=time.perf_counter() - started,
        )
        raise
    BENCHMARK_LOGGER.event(
        "benchmark.step.succeeded", stage=stage, command=command,
        exit_code=result.returncode, duration_seconds=time.perf_counter() - started,
    )


def _append_option(args: list[str], name: str, value: Any) -> None:
    if value is None:
        return
    if isinstance(value, bool):
        if value:
            args.append(name)
    else:
        args.extend([name, str(value)])


def _metrics_row(path: Path, **labels: str) -> dict[str, str]:
    metrics = json.loads(path.read_text(encoding="utf-8"))
    row = {**labels, **{key: str(value) for key, value in metrics.items()}}
    for artifact_name in ("timing.json", "usage.json"):
        artifact_path = path.parent / artifact_name
        if artifact_path.exists():
            payload = json.loads(artifact_path.read_text(encoding="utf-8"))
            for key, value in _flatten(payload, artifact_name.removesuffix(".json")).items():
                row[key] = str(value)
    return row


def _flatten(value: Any, prefix: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {prefix: value}
    result: dict[str, Any] = {}
    for key, child in value.items():
        result.update(_flatten(child, f"{prefix}.{key}"))
    return result


def _compare_runs(
    baseline_path: Path, treatment_path: Path, *, samples: int, seed: int
) -> dict[str, Any]:
    baseline = load_artifact(str(baseline_path / "artifact.json.gz"))
    treatment = load_artifact(str(treatment_path / "artifact.json.gz"))
    if (
        baseline.qids != treatment.qids
        or baseline.original_questions != treatment.original_questions
        or baseline.questions != treatment.questions
        or baseline.metadata.get("query_mode") != treatment.metadata.get("query_mode")
        or baseline.metadata.get("dataset_identity") != treatment.metadata.get("dataset_identity")
        or any(set(left) != set(right) for left, right in zip(baseline.rankings, treatment.rankings))
    ):
        raise ValueError("paired bootstrap runs do not share identical queries, source candidates, mode and dataset")
    left_source = baseline.metadata.get("source_artifact_sha256")
    right_source = treatment.metadata.get("source_artifact_sha256")
    if left_source and right_source and left_source != right_source:
        raise ValueError("paired rerankers do not originate from the same retrieval artifact")
    metrics = ("Precision@1", "MRR@10", "nDCG@10", "Recall@10", "Recall@20", "Recall@100")
    depth = min(min(map(len, baseline.rankings)), min(map(len, treatment.rankings)))
    return {
        name: paired_bootstrap(
            per_query_metric(baseline.rankings, baseline.gold_lists, name, num_docs=len(baseline.contexts)),
            per_query_metric(treatment.rankings, treatment.gold_lists, name, num_docs=len(treatment.contexts)),
            samples=samples,
            seed=seed,
        )
        for name in metrics
        if int(name.rsplit("@", 1)[1]) <= depth
    }


def _write_summary(root: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    columns = sorted({column for row in rows for column in row})
    with (root / "summary.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _multi_vector_benchmark(config: dict[str, Any], *, force: bool) -> None:
    root = Path(config.get("output_root", "eval/outputs/benchmark-multi-vector"))
    elasticsearch = config.get("elasticsearch", {})
    query_mode = config.get("query_mode")
    if query_mode == "bilingual":
        query_mode = "reformulated"
    if query_mode not in {"original", "reformulated"}:
        raise ValueError("query_mode must be explicitly set to original or reformulated")
    run_names = tuple(run["name"] for run in config["runs"])
    if len(set(run_names)) != len(run_names):
        raise ValueError("retrieval run names must be unique")
    configured_run_set = set(run_names)
    if configured_run_set != set(BASELINE_NAMES) and configured_run_set != set(EXTENDED_RETRIEVAL_NAMES):
        raise ValueError("config must define either the canonical 7-run or extended 15-run matrix")
    indexes = config.get("indexes", {})
    required_indexes = {"e5", "openai"} if set(run_names) == set(BASELINE_NAMES) else {"e5", "openai", "aiteamvn", "jina"}
    if set(indexes) != required_indexes:
        raise ValueError(f"config requires exactly these indexes: {sorted(required_indexes)}")
    rerankable_names = tuple(config.get("rerank_runs", [name for name in RERANKABLE_NAMES if name in run_names]))
    if len(set(rerankable_names)) != len(rerankable_names) or not set(rerankable_names).issubset(run_names):
        raise ValueError("rerank_runs must contain unique configured retrieval names")
    rerankers = config.get("rerankers", [])
    if not isinstance(rerankers, list):
        raise ValueError("rerankers must be a list; use an empty list for retrieval-only")
    backends = [row.get("backend") for row in rerankers]
    if any(backend not in {"cohere", "nemotron", "qwen3"} for backend in backends):
        raise ValueError("reranker backend must be cohere, nemotron or qwen3")
    if len(set(backends)) != len(backends):
        raise ValueError("reranker backends must be unique")
    reranker_names = [row.get("name") for row in rerankers]
    if any(not isinstance(name, str) or not name for name in reranker_names) or len(set(reranker_names)) != len(reranker_names):
        raise ValueError("reranker names must be non-empty and unique")
    expected = {
        "bm25": ("bm25", "e5", None),
        "e5-dense": ("dense", "e5", None),
        "e5-hybrid": ("hybrid", "e5", None),
        "openai-dense": ("dense", "openai", None),
        "openai-hybrid": ("hybrid", "openai", None),
        "multi-dense": ("multi-dense", "e5", "openai"),
        "multi-hybrid": ("multi-hybrid", "e5", "openai"),
    }
    for run in config["runs"]:
        method = run.get("method")
        branch_names = run.get("indexes")
        if run["name"] in expected:
            actual = (method, run.get("index"), run.get("secondary_index"))
            if actual != expected[run["name"]]:
                raise ValueError(f"run {run['name']!r} has invalid legacy method/index routing")
        elif method in {"dense", "hybrid"}:
            if run.get("index") not in indexes or branch_names or run.get("secondary_index"):
                raise ValueError(f"run {run['name']!r} has invalid single-index routing")
        elif method in {"multi-dense", "multi-hybrid"}:
            if not isinstance(branch_names, list) or len(branch_names) < 2 or any(name not in indexes for name in branch_names):
                raise ValueError(f"run {run['name']!r} requires a valid indexes list")
            weights = run.get("weights")
            if weights is not None and len(weights) != len(branch_names):
                raise ValueError(f"run {run['name']!r} must provide one weight per index")
        else:
            raise ValueError(f"run {run['name']!r} has an invalid method")
    e5_config, openai_config = indexes["e5"], indexes["openai"]
    if (
        e5_config.get("dense_backend") != "sentence-transformers"
        or e5_config.get("model") != "intfloat/multilingual-e5-large"
        or e5_config.get("document_prefix") != "passage: "
        or e5_config.get("query_prefix") != "query: "
    ):
        raise ValueError("e5 index must use multilingual-e5-large with passage/query prefixes")
    if (
        openai_config.get("dense_backend") != "openai"
        or openai_config.get("document_prefix", "")
        or openai_config.get("query_prefix", "")
    ):
        raise ValueError("openai index must use the OpenAI backend without prefixes")
    if "aiteamvn" in indexes and indexes["aiteamvn"].get("embedding_preset") != "aiteamvn":
        raise ValueError("aiteamvn index must use the aiteamvn embedding preset")
    if "jina" in indexes and indexes["jina"].get("embedding_preset") != "jina":
        raise ValueError("jina index must use the jina embedding preset")
    root.mkdir(parents=True, exist_ok=True)
    common = ["--force"] if force else []
    rows: list[dict[str, str]] = []
    manifest = {
        "version": 1,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "config_sha256": hashlib.sha256(json.dumps(config, sort_keys=True).encode("utf-8")).hexdigest(),
        "query_mode": query_mode,
        "config": config,
    }
    (root / "benchmark_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    for dataset in config["datasets"]:
        dataset_name = dataset["name"]
        prepared = root / "datasets" / dataset_name
        prepare_args = ["prepare", "--csv", dataset["csv"], "--output-dir", str(prepared), *common]
        for key, option in (
            ("qrels", "--qrels"), ("qid_col", "--qid-col"), ("docid_col", "--docid-col"),
            ("qrels_qid_col", "--qrels-qid-col"), ("qrels_docid_col", "--qrels-docid-col"),
            ("qrels_rel_col", "--qrels-rel-col"), ("max_queries", "--max-queries"),
            ("sample_seed", "--sample-seed"), ("normalize", "--normalize"),
            ("prefer_unique_docs", "--prefer-unique-docs"),
        ):
            _append_option(prepare_args, option, dataset.get(key))
        _run(prepare_args)

        index_paths: dict[str, Path] = {}
        rewrite_path = root / "reformulations" / dataset_name / "query_reformulations.json"
        shared_es_index = dataset.get(
            "elasticsearch_index", f"{elasticsearch.get('index_prefix', 'vietraglab')}-{dataset_name}"
        ).lower()
        for index_name in indexes:
            index_config = config["indexes"][index_name]
            index_path = root / "indexes" / dataset_name / index_name
            index_paths[index_name] = index_path
            model_name = index_config.get("model") or _read_env_value(
                index_config.get("model_env", "OPENAI_EMBEDDING_MODEL"),
                index_config.get("env_file", elasticsearch.get("env_file", ".env")),
            )
            if not model_name:
                raise ValueError(f"index {index_name!r} requires model or its configured model_env")
            if index_name == "openai" and model_name != "text-embedding-3-large":
                raise ValueError("OPENAI_EMBEDDING_MODEL must be text-embedding-3-large for this protocol")
            index_args = [
                "index", "--dataset-dir", str(prepared), "--model", model_name,
                "--elasticsearch-index", shared_es_index, "--output-dir", str(index_path), *common,
            ]
            _append_option(index_args, "--dense-backend", index_config.get("dense_backend"))
            merged = {**elasticsearch, **config.get("embedding", {}), **index_config}
            for key, option in (
                ("document_prefix", "--document-prefix"), ("batch_size", "--batch-size"),
                ("device", "--device"), ("openai_api_key_env", "--openai-api-key-env"),
                ("url", "--elasticsearch-url"), ("api_key_env", "--elasticsearch-api-key-env"),
                ("env_file", "--env-file"), ("bm25_k1", "--bm25-k1"), ("bm25_b", "--bm25-b"),
                ("cache_dir", "--embedding-cache-dir"), ("dimension", "--embedding-dimension"),
                ("max_input_tokens", "--openai-max-input-tokens"),
                ("long_input_strategy", "--openai-long-input-strategy"),
                ("max_batch_tokens", "--openai-max-batch-tokens"), ("max_retries", "--openai-max-retries"),
                ("embedding_preset", "--embedding-preset"), ("revision", "--model-revision"),
                ("code_revision", "--code-revision"), ("max_length", "--embedding-max-length"),
                ("embedding_long_input_strategy", "--embedding-long-input-strategy"),
            ):
                _append_option(index_args, option, merged.get(key))
            _run(index_args)
            if index_name == "e5" and query_mode == "reformulated":
                reformulation = config.get("reformulation", {})
                existing_model = None
                if rewrite_path.exists():
                    existing_payload = json.loads(rewrite_path.read_text(encoding="utf-8"))
                    existing_model = (existing_payload.get("metadata") or {}).get("model")
                model = reformulation.get("model") or _read_env_value(
                    reformulation.get("model_env", "OPENAI_LLM_MODEL"),
                    reformulation.get("env_file", ".env"),
                ) or existing_model
                if not model:
                    raise ValueError("reformulated benchmark requires OPENAI_LLM_MODEL or reformulation.model")
                reformulate_args = [
                    "reformulate-dataset", "--dataset-dir", str(prepared), "--model", model,
                    "--output", str(rewrite_path),
                ]
                _append_option(reformulate_args, "--api-key-env", reformulation.get("api_key_env"))
                _append_option(reformulate_args, "--env-file", reformulation.get("env_file"))
                _append_option(reformulate_args, "--cache-dir", reformulation.get("cache_dir"))
                _append_option(reformulate_args, "--refresh-cache", reformulation.get("refresh_cache"))
                _run(reformulate_args)

        run_paths: dict[str, Path] = {}
        for run in config["runs"]:
            run_path = root / "runs" / dataset_name / query_mode / run["name"]
            run_paths[run["name"]] = run_path
            branch_names = run.get("indexes") or [run["index"]]
            primary = config["indexes"][branch_names[0]]
            rag_args = [
                "rag", "--index-dir", str(index_paths[branch_names[0]]), "--method", run["method"],
                "--query-mode", query_mode, "--query-prefix", primary.get("query_prefix", ""),
                "--output-dir", str(run_path), *common,
            ]
            if run.get("secondary_index"):
                secondary_name = run["secondary_index"]
                rag_args.extend([
                    "--secondary-index-dir", str(index_paths[secondary_name]),
                    "--secondary-query-prefix", config["indexes"][secondary_name].get("query_prefix", ""),
                ])
            elif run.get("indexes"):
                for secondary_name in branch_names[1:]:
                    rag_args.extend(["--dense-index-dir", str(index_paths[secondary_name])])
                for weight in run.get("weights", [1.0] * len(branch_names)):
                    rag_args.extend(["--dense-weight", str(weight)])
            merged = {**elasticsearch, **config.get("embedding", {}), **config.get("retrieval", {}), **run}
            for key, option in (
                ("batch_size", "--batch-size"), ("device", "--device"),
                ("openai_api_key_env", "--openai-api-key-env"), ("alpha", "--alpha"),
                ("beta", "--beta"), ("bm25_k1", "--bm25-k1"), ("bm25_b", "--bm25-b"),
                ("bm25_backend", "--bm25-backend"), ("url", "--elasticsearch-url"),
                ("api_key_env", "--elasticsearch-api-key-env"), ("env_file", "--env-file"),
                ("candidate_k", "--candidate-k"), ("ks", "--ks"),
                ("cache_dir", "--embedding-cache-dir"),
                ("max_input_tokens", "--openai-max-input-tokens"),
                ("long_input_strategy", "--openai-long-input-strategy"),
                ("max_batch_tokens", "--openai-max-batch-tokens"), ("max_retries", "--openai-max-retries"),
            ):
                _append_option(rag_args, option, merged.get(key))
            if query_mode == "reformulated":
                rag_args.extend(["--reformulated-queries-file", str(rewrite_path)])
            _run(rag_args)
            rows.append(_metrics_row(
                run_path / "metrics.json", dataset=dataset_name, method=run["name"],
                query_mode=query_mode, stage="rag",
            ))

        rerank_paths: dict[str, dict[str, Path]] = {}
        reranking_common = config.get("reranking", {})
        for reranker in rerankers:
            backend, reranker_name = reranker["backend"], reranker["name"]
            rerank_paths[reranker_name] = {}
            # Processes are deliberately sequential. Each exits before the next local model
            # starts, so Nemotron and Qwen3 are never resident in VRAM together.
            for run in config["runs"]:
                if run["name"] not in rerankable_names:
                    continue
                source_path = run_paths[run["name"]]
                rerank_path = source_path / "rerank" / reranker_name
                rerank_paths[reranker_name][run["name"]] = rerank_path
                rerank_args = [
                    "rerank", "--backend", backend, "--run-dir", str(source_path),
                    "--output-dir", str(rerank_path), *common,
                ]
                merged_reranker = {**reranking_common, **reranker}
                for key, option in (
                    ("model", "--model"), ("revision", "--revision"),
                    ("device", "--device"), ("dtype", "--dtype"),
                    ("batch_size", "--batch-size"), ("max_length", "--max-length"),
                    ("instruction", "--instruction"), ("top_k", "--top-k"),
                    ("api_key_env", "--api-key-env"), ("api_keys_file", "--api-keys-file"),
                    ("env_file", "--env-file"), ("window_words", "--window-words"),
                    ("window_overlap", "--window-overlap"), ("max_windows", "--max-windows"),
                    ("max_rate_limit_retries", "--max-rate-limit-retries"),
                    ("rate_limit_backoff_seconds", "--rate-limit-backoff-seconds"),
                    ("rate_limit_max_backoff_seconds", "--rate-limit-max-backoff-seconds"),
                    ("ks", "--ks"), ("bootstrap_samples", "--bootstrap-samples"),
                    ("seed", "--seed"),
                ):
                    _append_option(rerank_args, option, merged_reranker.get(key))
                _run(rerank_args)
                rows.append(_metrics_row(
                    rerank_path / "metrics.json", dataset=dataset_name, method=run["name"],
                    query_mode=query_mode, stage="rerank", reranker_name=reranker_name,
                    reranker_backend=backend,
                    reranker_model=str(merged_reranker.get("model") or "backend-default"),
                    reranker_max_length=(str(merged_reranker.get("max_length", ""))
                                         if backend != "cohere" else ""),
                    reranker_truncation=(
                        "content_longest_first_reserving_prefix_and_suffix" if backend == "qwen3"
                        else "tokenizer_right_truncation" if backend == "nemotron"
                        else "Cohere API/window policy"
                    ),
                ))

        expected_runs = expected_matrix_runs(
            reranker_names, retrieval_names=run_names, rerankable_names=rerankable_names,
        )
        dataset_rows = [row for row in rows if row.get("dataset") == dataset_name]
        expected_row_count = len(run_names) + len(rerankable_names) * len(rerankers)
        unique_rows = {
            (row["method"], row["stage"], row.get("reranker_name", ""))
            for row in dataset_rows
        }
        if len(dataset_rows) != expected_row_count or len(unique_rows) != expected_row_count:
            raise RuntimeError(
                f"{dataset_name}/{query_mode} must produce {len(run_names)} retrieval plus "
                f"{len(rerankable_names)} selected hybrid rerank rows for each of "
                f"{len(rerankers)} selected rerankers"
            )

        verification_path = root / "verification" / dataset_name / query_mode / "pipeline.status.json"
        _run_script(
            "eval/scripts/validation/verify_eval.py",
            [
                "--dataset-dir", str(prepared),
                *sum((["--index-dir", str(index_paths[name])] for name in indexes), []),
                "--runs-dir", str(root / "runs" / dataset_name / query_mode),
                "--expected-runs", ",".join(expected_runs),
                "--output", str(verification_path),
            ],
            stage="verify-eval",
        )

        bootstrap = config.get("bootstrap", {})
        samples, seed = int(bootstrap.get("samples", 10_000)), int(bootstrap.get("seed", 42))
        comparisons = {
            "configuration": {"paired": True, "samples": samples, "seed": seed, "confidence_interval": 0.95},
        }
        for comparison in config.get("comparisons", []):
            left, right = comparison["left"], comparison["right"]
            comparisons[f"{left}_vs_{right}"] = _compare_runs(
                run_paths[left], run_paths[right], samples=samples, seed=seed,
            )
        for run in config["runs"]:
            baseline_name = run["name"]
            if baseline_name not in rerankable_names:
                continue
            for reranker in rerankers:
                name = reranker["name"]
                comparisons[f"{baseline_name}_vs_{name}"] = _compare_runs(
                    run_paths[baseline_name], rerank_paths[name][baseline_name],
                    samples=samples, seed=seed,
                )
            for left_index, left in enumerate(rerankers):
                for right in rerankers[left_index + 1:]:
                    comparisons[f"{baseline_name}:{left['name']}_vs_{right['name']}"] = _compare_runs(
                        rerank_paths[left["name"]][baseline_name],
                        rerank_paths[right["name"]][baseline_name], samples=samples, seed=seed,
                    )
        comparison_path = root / "comparisons" / dataset_name / query_mode / "paired_bootstrap.json"
        comparison_path.parent.mkdir(parents=True, exist_ok=True)
        comparison_path.write_text(json.dumps(comparisons, ensure_ascii=False, indent=2), encoding="utf-8")

    _write_summary(root, rows)
    manifest["completed_at"] = datetime.now(timezone.utc).isoformat()
    (root / "benchmark_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nBenchmark complete: {root / 'summary.csv'}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Reproducible multi-dataset VietRAGLab benchmark")
    parser.add_argument("--config", required=True, help="Benchmark JSON configuration")
    parser.add_argument("--force", action="store_true", help="Reuse non-empty output directories")
    args = parser.parse_args()

    config_path = Path(args.config)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    root = Path(config.get("output_root", "eval/outputs/benchmark"))
    root.mkdir(parents=True, exist_ok=True)
    BENCHMARK_LOGGER.reset("benchmark")
    BENCHMARK_LOGGER.attach(root)
    BENCHMARK_LOGGER.event("benchmark.started", config=str(config_path), force=args.force)
    try:
        if "indexes" not in config:
            raise ValueError(
                "legacy benchmark configs are read-only history; use a canonical config "
                "with query_mode, e5/openai indexes, exactly seven retrieval runs and "
                "an optional rerankers list"
            )
        _multi_vector_benchmark(config, force=args.force)
    except KeyboardInterrupt as exc:
        BENCHMARK_LOGGER.finish("FAILED", exc)
        print("Benchmark cancelled", file=sys.stderr)
        return 130
    except Exception as exc:
        BENCHMARK_LOGGER.finish("FAILED", exc)
        print(f"Benchmark failed: {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 1
    BENCHMARK_LOGGER.finish("SUCCEEDED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
