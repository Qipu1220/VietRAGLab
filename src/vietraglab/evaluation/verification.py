"""Read-only checks for persisted stages; never infer successful execution."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

from ..artifacts import RunArtifact, load_artifact
from ..data import RetrievalDataset, dataset_fingerprints, load_prepared_dataset
from ..query_formula import load_reformulations
from ..retrieval.presets import PRESETS
from ..transformations.models import SourceDocument, stable_hash, text_hash
from ..transformations.retrieval import load_transformation_index

RETRIEVAL_FILES = ("artifact.json.gz", "metrics.json", "ranks.json", "timing.json", "usage.json")
RERANK_FILES = ("artifact.json.gz", "metrics.json", "ranks.json", "timing.json", "comparison.json", "rank_changes.csv")


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def require_files(directory: Path, names: tuple[str, ...]) -> None:
    missing = [name for name in names if not (directory / name).is_file()]
    if missing:
        raise ValueError(f"missing stage files in {directory}: {', '.join(missing)}")


def successful_status(directory: Path) -> dict:
    status = read_json(directory / "execution.status.json")
    if status.get("status") != "SUCCEEDED":
        raise ValueError(f"stage did not succeed: {directory}")
    return status


def artifact_dataset(artifact: RunArtifact) -> RetrievalDataset:
    return RetrievalDataset(artifact.original_questions or artifact.questions, artifact.contexts,
                            artifact.gold_lists, artifact.qids, artifact.doc_ids)


def verify_queries(artifact: RunArtifact, *, dataset: RetrievalDataset | None = None,
                   reformulations: Path | None = None) -> None:
    if not artifact.questions or not artifact.doc_ids:
        raise ValueError("artifact needs non-empty queries and native document IDs")
    if len(set(artifact.qids)) != len(artifact.qids) or len(set(artifact.doc_ids)) != len(artifact.doc_ids):
        raise ValueError("artifact query and document IDs must be unique")
    original = artifact_dataset(artifact)
    identity = dataset_fingerprints(original)
    if artifact.metadata.get("dataset_identity") != identity:
        raise ValueError("artifact dataset/corpus hash does not match its contents")
    if dataset is not None and (identity != dataset_fingerprints(dataset) or original.qids != dataset.qids
                                or original.questions != dataset.questions):
        raise ValueError("artifact does not match the prepared dataset/corpus/query order")
    if artifact.metadata.get("query_mode") != "reformulated" or not artifact.metadata.get("query_reformulation"):
        raise ValueError("expected populated reformulated query metadata")
    if len(artifact.original_questions) != len(artifact.questions) or artifact.dense_questions != artifact.questions:
        raise ValueError("dense/BM25/rerank must share the populated reformulated query text")
    if reformulations is not None:
        saved = load_reformulations(str(reformulations), original.questions, original.qids, dataset_identity=identity)
        if artifact.questions != [row["vietnamese_query"] for row in saved["queries"]]:
            raise ValueError("artifact queries differ from the shared reformulation file")
        if artifact.metadata["query_reformulation"] != saved["metadata"]:
            raise ValueError("artifact reformulation provenance differs from the shared file")


def verify_retrieval(directory: Path, *, dataset: RetrievalDataset | None = None,
                     reformulations: Path | None = None, candidate_k: int = 100) -> RunArtifact:
    require_files(directory, RETRIEVAL_FILES)
    successful_status(directory)
    artifact = load_artifact(str(directory / "artifact.json.gz"))
    verify_queries(artifact, dataset=dataset, reformulations=reformulations)
    depth = artifact.metadata.get("candidate_k")
    if depth != candidate_k or any(len(row) != min(depth, len(artifact.contexts)) for row in artifact.rankings):
        raise ValueError(f"retrieval must preserve candidate_k={candidate_k} and every query's candidate depth")
    metrics = read_json(directory / "metrics.json")
    if not metrics or any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in metrics.values()):
        raise ValueError("retrieval has invalid metrics")
    ranks = read_json(directory / "ranks.json")
    expected = {qid: [artifact.doc_ids[index] for index in row] for qid, row in zip(artifact.qids, artifact.rankings)}
    if ranks != expected:
        raise ValueError("ranks.json differs from the retrieval artifact")
    return artifact


def verify_rerank(directory: Path, source: Path, *, model: str = "rerank-v4.0-pro", top_k: int = 50) -> RunArtifact:
    require_files(directory, RERANK_FILES)
    successful_status(directory)
    before = load_artifact(str(source / "artifact.json.gz"))
    after = load_artifact(str(directory / "artifact.json.gz"))
    verify_queries(before)
    verify_queries(after)
    for field in ("questions", "original_questions", "dense_questions", "contexts", "qids", "doc_ids", "gold_lists"):
        if getattr(before, field) != getattr(after, field):
            raise ValueError(f"rerank changed source {field}")
    metadata = after.metadata
    if (metadata.get("source_artifact_sha256") != sha256(source / "artifact.json.gz")
            or metadata.get("query_reformulation") != before.metadata.get("query_reformulation")):
        raise ValueError("rerank source hash or query provenance changed")
    if Path(metadata.get("source_artifact", "")).resolve() != (source / "artifact.json.gz").resolve():
        raise ValueError("rerank references a different source artifact path")
    if metadata.get("reranker_backend") != "cohere" or metadata.get("reranker_model") != model or metadata.get("reranker_top_k") != top_k:
        raise ValueError("rerank configuration mismatch")
    for old, new in zip(before.rankings, after.rankings):
        if set(old[:top_k]) != set(new[:top_k]) or old[top_k:] != new[top_k:]:
            raise ValueError("rerank changed saved candidates or ranking tail")
    if not read_json(directory / "metrics.json") or not read_json(directory / "comparison.json"):
        raise ValueError("rerank metrics/comparison are empty")
    return after


def verify_transform(directory: Path, dataset: RetrievalDataset | None = None) -> dict:
    require_files(directory, ("manifest.json", "source_catalog.json.gz", "validation.json", "failures.jsonl"))
    successful_status(directory)
    manifest = read_json(directory / "manifest.json")
    if manifest.get("failures") or read_json(directory / "validation.json").get("passed") is not True:
        raise ValueError("transformation is partial or failed")
    if (directory / "failures.jsonl").read_text().strip():
        raise ValueError("transformation failure registry is not empty")
    with gzip.open(directory / "source_catalog.json.gz", "rt", encoding="utf-8") as stream:
        sources = [SourceDocument(**row) for row in json.load(stream)]
    if not sources or len(sources) != manifest.get("num_sources") or stable_hash([source.to_dict() for source in sources]) != manifest.get("source_fingerprint"):
        raise ValueError("transformation source fingerprint/count mismatch")
    if any(source.source_hash != text_hash(source.text) for source in sources):
        raise ValueError("source catalog contains a stale source text hash")
    if dataset is not None and {source.parent_doc_id: source.text for source in sources} != dict(zip(dataset.doc_ids, dataset.contexts)):
        raise ValueError("transformation does not cover the frozen parent corpus")
    for arm in ("extraction", "anchors"):
        require_files(directory / "representations" / "serialization-v2" / arm, ("records.jsonl",))
    return manifest


def verify_index(directory: Path, *, transform: Path | None = None, preset: str | None = None,
                 arm: str | None = None) -> dict:
    require_files(directory, ("manifest.json", "embeddings.npy", "sources.json.gz", "records.jsonl"))
    successful_status(directory)
    index = load_transformation_index(directory)
    if not index.records:
        raise ValueError("transformed index is empty")
    if any(not record.evidence_refs for record in index.records):
        raise ValueError("transformed records require source evidence")
    if arm is not None and index.metadata.get("arm") != arm:
        raise ValueError("index representation mismatch")
    if preset is not None:
        contract = index.metadata.get("embedding_contract") or {}
        if contract.get("preset") != preset or contract.get("model_id") != PRESETS[preset].model_id:
            raise ValueError("index embedding preset mismatch")
        if index.metadata.get("model_name") != contract["model_id"] or index.metadata.get("dense_backend") != contract.get("backend"):
            raise ValueError("index model/backend differs from embedding contract")
        if index.metadata.get("dimension") != index.embeddings.shape[1] or (contract.get("dimension") is not None and contract["dimension"] != index.embeddings.shape[1]):
            raise ValueError("index vector dimension differs from embedding contract")
    if transform is not None:
        manifest = read_json(transform / "manifest.json")
        for key in ("source_fingerprint", "transform_fingerprint", "serialization_version"):
            if not manifest.get(key) or manifest[key] != index.metadata.get(key):
                raise ValueError(f"index transformation {key} mismatch")
        with gzip.open(transform / "source_catalog.json.gz", "rt", encoding="utf-8") as stream:
            expected = {row["parent_doc_id"]: SourceDocument(**row).source_hash for row in json.load(stream)}
        if expected != {parent: source.source_hash for parent, source in index.sources.items()}:
            raise ValueError("index sources differ from transformation")
        record_path = transform / "representations" / "serialization-v2" / index.metadata["arm"] / "records.jsonl"
        expected_records = [json.loads(line) for line in record_path.read_text().splitlines() if line.strip()]
        if expected_records != [record.to_dict() for record in index.records]:
            raise ValueError("index records differ from the declared serialization")
    return dict(index.metadata)


def audit_indexes(dataset_dir: Path, transform: Path, paths: list[Path]) -> dict:
    dataset, _ = load_prepared_dataset(str(dataset_dir / "dataset.json.gz"))
    manifest = verify_transform(transform, dataset)
    if len(paths) != 8:
        raise ValueError("expected all eight transformed indexes")
    seen, entries, pairs = set(), [], {}
    for path in paths:
        metadata = read_json(path / "manifest.json")
        preset = (metadata.get("embedding_contract") or {}).get("preset")
        arm = metadata.get("arm")
        if preset not in PRESETS or arm not in ("extraction", "anchors") or (preset, arm) in seen:
            raise ValueError("indexes must cover each preset/representation exactly once")
        verify_index(path, transform=transform, preset=preset, arm=arm)
        seen.add((preset, arm))
        contract = tuple(metadata.get(field) for field in ("embedding_contract", "model_name", "dimension", "query_prefix"))
        if preset in pairs and pairs[preset] != contract:
            raise ValueError(f"incompatible extraction/anchor embedding contract for {preset}")
        pairs[preset] = contract
        entries.append({"path": str(path), "preset": preset, "arm": arm, "manifest_sha256": sha256(path / "manifest.json")})
    return {"status": "VERIFIED_REUSE", "prepared_dataset": str(dataset_dir / "dataset.json.gz"),
            "dataset_identity": dataset_fingerprints(dataset), "transform_fingerprint": manifest["transform_fingerprint"],
            "parent_count": len(dataset.doc_ids), "indexes": entries}


def verify_full_solution(*, dataset_dir: Path, transform: Path, indexes: Path,
                         reformulations: Path, primary: Path) -> dict:
    successful_status(dataset_dir)
    require_files(dataset_dir, ("dataset.json.gz", "manifest.json"))
    dataset, _ = load_prepared_dataset(str(dataset_dir / "dataset.json.gz"))
    prepared_manifest = read_json(dataset_dir / "manifest.json")
    if any(prepared_manifest.get(key) != value for key, value in dataset_fingerprints(dataset).items()):
        raise ValueError("prepared manifest dataset/corpus hashes mismatch")
    manifest = verify_transform(transform, dataset)
    artifact = verify_retrieval(primary, dataset=dataset, reformulations=reformulations)
    metadata = artifact.metadata
    if metadata.get("vector_search_backend") not in ("numpy", "qdrant"):
        raise ValueError("primary must declare its vector search backend")
    if metadata["vector_search_backend"] == "qdrant" and any(metadata.get(key) is None for key in (
        "qdrant_prefetch_k", "qdrant_hnsw_ef", "qdrant_exact", "qdrant_cache_dir",
    )):
        raise ValueError("primary must record Qdrant search/cache settings")
    branches = metadata.get("dense_branches") or []
    if len(branches) != 4 or {row.get("embedding_contract", {}).get("preset") for row in branches} != set(PRESETS):
        raise ValueError("primary requires all four dense presets")
    if metadata.get("dense_weights") != [0.25] * 4:
        raise ValueError("primary dense weights must be 0.25 for each model")
    index_paths = [Path(row[key]) for row in branches for key in ("extraction_index", "anchor_index")]
    audit = audit_indexes(dataset_dir, transform, index_paths)
    if metadata.get("bm25_alpha") != 0.7 or metadata.get("bm25_k1") != 1.5 or metadata.get("bm25_b") != 0.75:
        raise ValueError("primary BM25 settings mismatch")
    for row in branches:
        if row.get("weight") != 0.25 or row.get("representation_weights") != {"extraction": 0.5, "anchors": 0.5} or row.get("raw_index"):
            raise ValueError("primary weights/representations do not describe strict transformed retrieval")
        preset = row["embedding_contract"]["preset"]
        for arm, key in (("extraction", "extraction_index"), ("anchors", "anchor_index")):
            index = read_json(Path(row[key]) / "manifest.json")
            if index.get("arm") != arm or index.get("embedding_contract") != row["embedding_contract"]:
                raise ValueError(f"primary references a different {preset}/{arm} embedding contract")
    if metadata.get("allow_partial_transform") or metadata.get("raw_fallback_only"):
        raise ValueError("primary uses a partial/fallback transformation")
    verify_rerank(primary / "rerank" / "rerank-v4.0-pro-top50", primary)
    return {"status": "SUCCEEDED", "classification": "FULL", "dataset_identity": dataset_fingerprints(dataset),
            "transform_fingerprint": manifest["transform_fingerprint"], "indexes": audit["indexes"],
            "configured_indexes_root": str(indexes), "primary_artifact_sha256": sha256(primary / "artifact.json.gz")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="Check a stage; absent stage exits 1, invalid existing stage exits 2")
    check.add_argument("--kind", choices=("prepare", "transform", "index", "retrieval", "rerank"), required=True)
    check.add_argument("--path", type=Path, required=True)
    check.add_argument("--dataset-dir", type=Path)
    check.add_argument("--reformulations", type=Path)
    check.add_argument("--candidate-k", type=int, default=100)
    check.add_argument("--source", type=Path)
    check.add_argument("--preset", choices=tuple(PRESETS))
    check.add_argument("--arm", choices=("extraction", "anchors"))
    full = commands.add_parser("full")
    for flag in ("dataset-dir", "transform", "indexes", "reformulations", "primary"):
        full.add_argument(f"--{flag}", type=Path, required=True)
    full.add_argument("--output", type=Path, required=True)
    audit = commands.add_parser("audit-indexes")
    audit.add_argument("--dataset-dir", type=Path, required=True)
    audit.add_argument("--transform", type=Path, required=True)
    audit.add_argument("--index", type=Path, action="append", required=True)
    audit.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command in ("full", "audit-indexes"):
            result = (verify_full_solution(dataset_dir=args.dataset_dir, transform=args.transform, indexes=args.indexes,
                                           reformulations=args.reformulations, primary=args.primary)
                      if args.command == "full" else audit_indexes(args.dataset_dir, args.transform, args.index))
            if args.output.exists():
                raise ValueError("verification output already exists; use a new report path")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, indent=2) + "\n")
        else:
            sentinel = "artifact.json.gz" if args.kind in ("retrieval", "rerank") else "manifest.json"
            if not (args.path / sentinel).exists():
                return 1
            dataset = load_prepared_dataset(str(args.dataset_dir / "dataset.json.gz"))[0] if args.dataset_dir else None
            if args.kind == "retrieval":
                verify_retrieval(args.path, dataset=dataset, reformulations=args.reformulations, candidate_k=args.candidate_k)
            elif args.kind == "rerank":
                if args.source is None:
                    raise ValueError("rerank check requires --source")
                verify_rerank(args.path, args.source)
            elif args.kind == "transform":
                verify_transform(args.path, dataset)
            elif args.kind == "index":
                verify_index(args.path, transform=args.source, preset=args.preset, arm=args.arm)
            else:
                successful_status(args.path)
                load_prepared_dataset(str(args.path / "dataset.json.gz"))
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"PARTIAL/BLOCKED: {error}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
