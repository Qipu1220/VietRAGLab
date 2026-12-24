"""Verify every persisted stage before an evaluation is declared successful."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from vietraglab.artifacts import load_artifact
from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.retrieval import compatible_doc_mapping, load_vector_store


def _successful_status(directory: Path, label: str) -> dict:
    path = directory / "execution.status.json"
    if not path.exists():
        raise ValueError(f"{label} has no execution.status.json: {directory}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "SUCCEEDED":
        raise ValueError(f"{label} did not succeed: {payload.get('status')!r}")
    return payload


def _validate_rerank_matrix_sources(expected_runs: list[str], rerank_sources: dict[str, list[dict]]) -> None:
    expected_reranks = [name for name in expected_runs if "/rerank/" in name]
    if not expected_reranks:
        if rerank_sources:
            raise ValueError("unexpected rerank artifacts were found")
        return
    source_names = {name.split("/rerank/", 1)[0] for name in expected_reranks}
    reranker_names = {name.split("/rerank/", 1)[1] for name in expected_reranks}
    if len(rerank_sources) != len(source_names):
        raise ValueError("rerank artifacts do not cover every selected retrieval source")
    for source_hash, variants in rerank_sources.items():
        actual_names = ({row["name"].split("/rerank/", 1)[-1] for row in variants}
                        if all("name" in row for row in variants) else set())
        if ((actual_names and actual_names != reranker_names)
                or (not actual_names and (len(variants) != len(reranker_names)
                                          or len({row["backend"] for row in variants}) != len(variants)))):
            raise ValueError(f"source {source_hash} does not have every configured reranker branch")
        settings = {(row["top_k"], row["window_words"], row["window_overlap"], row["max_windows"])
                    for row in variants}
        if len(settings) != 1:
            raise ValueError(f"source {source_hash} rerankers do not share top-k/window settings")


def verify(
    *, dataset_dir: Path, index_dir: Path | list[Path], secondary_index_dir: Path | None,
    runs_dir: Path, expected_runs: list[str],
) -> dict:
    if not expected_runs or len(set(expected_runs)) != len(expected_runs):
        raise ValueError("expected run names must be non-empty and unique")
    prepared, _ = load_prepared_dataset(str(dataset_dir / "dataset.json.gz"))
    index_dirs = index_dir if isinstance(index_dir, list) else [index_dir]
    if not index_dirs:
        raise ValueError("at least one vector index is required")
    if secondary_index_dir is not None:
        index_dirs.append(secondary_index_dir)
    primary = load_vector_store(str(index_dirs[0]))
    identity = dataset_fingerprints(prepared)
    if dataset_fingerprints(primary.dataset) != identity:
        raise ValueError("primary index does not match the prepared dataset")
    stages = {
        "prepare": _successful_status(dataset_dir, "prepare"),
        "primary_index": _successful_status(index_dirs[0], "primary index"),
    }
    for position, directory in enumerate(index_dirs[1:], 1):
        branch = load_vector_store(str(directory))
        compatible_doc_mapping(primary, branch)
        stages[f"dense_index_{position}"] = _successful_status(directory, f"dense index {position}")

    runs = {}
    rerank_sources: dict[str, list[dict]] = {}
    for name in expected_runs:
        directory = runs_dir / name
        status = _successful_status(directory, f"run {name}")
        artifact_path = directory / "artifact.json.gz"
        if not artifact_path.is_file():
            raise ValueError(f"run {name} is missing artifact.json.gz")
        artifact = load_artifact(str(artifact_path))
        required = ["metrics.json", "ranks.json", "timing.json"]
        if artifact.metadata.get("reranker_model"):
            required.extend(["comparison.json", "rank_changes.csv"])
        else:
            required.append("usage.json")
        missing = [filename for filename in required if not (directory / filename).is_file()]
        if missing:
            raise ValueError(f"run {name} is missing artifacts: {', '.join(missing)}")
        prepared_documents = dict(zip(prepared.doc_ids, prepared.contexts))
        artifact_documents = dict(zip(artifact.doc_ids, artifact.contexts))
        prepared_gold = [sorted(prepared.doc_ids[index] for index in row) for row in prepared.gold_lists]
        artifact_gold = [sorted(artifact.doc_ids[index] for index in row) for row in artifact.gold_lists]
        original_questions = artifact.original_questions or artifact.questions
        if (
            artifact.qids != prepared.qids
            or original_questions != prepared.questions
            or artifact_documents != prepared_documents
            or artifact_gold != prepared_gold
        ):
            raise ValueError(f"run {name} does not match the prepared dataset/corpus/qrels")
        metrics = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
        if not metrics or any(not isinstance(value, (int, float)) for value in metrics.values()):
            raise ValueError(f"run {name} has invalid metrics")
        entry = {
            "status": status,
            "candidate_depth": min(map(len, artifact.rankings), default=0),
            "metric_count": len(metrics),
        }
        if artifact.metadata.get("reranker_model"):
            backend = artifact.metadata.get("reranker_backend")
            source_path = Path(str(artifact.metadata.get("source_artifact", "")))
            expected_hash = artifact.metadata.get("source_artifact_sha256")
            if backend not in {"cohere", "nemotron", "qwen3"}:
                raise ValueError(f"run {name} has an invalid reranker backend")
            if not source_path.is_file() or hashlib.sha256(source_path.read_bytes()).hexdigest() != expected_hash:
                raise ValueError(f"run {name} does not identify its unchanged source retrieval artifact")
            entry.update({"reranker_backend": backend, "source_artifact_sha256": expected_hash})
            rerank_sources.setdefault(str(expected_hash), []).append({
                "name": name, "backend": backend,
                "top_k": artifact.metadata.get("reranker_top_k"),
                "window_words": artifact.metadata.get("reranker_window_words"),
                "window_overlap": artifact.metadata.get("reranker_window_overlap"),
                "max_windows": artifact.metadata.get("reranker_max_windows"),
            })
        runs[name] = entry
    _validate_rerank_matrix_sources(expected_runs, rerank_sources)
    return {
        "version": 1,
        "status": "SUCCEEDED",
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "dataset_identity": identity,
        "stages": stages,
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--index-dir", type=Path, action="append", required=True)
    parser.add_argument("--secondary-index-dir", type=Path)
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--expected-runs", required=True, help="Comma-separated run directory names")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        payload = verify(
            dataset_dir=args.dataset_dir,
            index_dir=args.index_dir,
            secondary_index_dir=args.secondary_index_dir,
            runs_dir=args.runs_dir,
            expected_runs=[name.strip() for name in args.expected_runs.split(",") if name.strip()],
        )
    except Exception as exc:
        payload = {
            "version": 1,
            "status": "FAILED",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "error": {"type": exc.__class__.__name__, "message": str(exc)},
        }
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Evaluation verification failed: {exc}", file=sys.stderr)
        return 1
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Evaluation verified: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
