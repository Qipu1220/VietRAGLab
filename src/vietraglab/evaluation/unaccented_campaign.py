"""Query-input perturbation of the frozen sampled, retrieval-only paper matrix.

Run with the original campaign implementation snapshot plus this controller.
Corpus/index generation is deliberately absent. Qwen sees the unaccented input;
its output is not stripped. Every new query/vector uses a distinct artifact.
"""

import argparse
import copy
import gc
import hashlib
import importlib.metadata
import inspect
import json
import signal
from dataclasses import replace
from pathlib import Path

from ..data import dataset_fingerprints, load_prepared_dataset, save_dataset
from ..query_formula.qwen import QwenQueryReformulator, contract, reformulate_dataset
from .campaign_progress import WriterLock, atomic_json
from .experiment_campaign import implementation, plan_campaign, read_manifest, run_campaign, summarize, validate_result
from .experiment_matrix import DATASETS
from .experiment_search import FrozenSearch, sha256
from .paper_campaign_job import EmbeddingReuse, Heartbeat, Job


def remove_accents(text):
    from pyvi import ViUtils
    value = ViUtils.remove_accents(text)
    return value.decode("ascii") if isinstance(value, bytes) else value


def perturb_dataset(source):
    result = replace(source, questions=[remove_accents(q) for q in source.questions])
    if any(not q.strip() for q in result.questions):
        raise ValueError("PyVi produced an empty query; preserve source and stop")
    assert dataset_fingerprints(result)["corpus_sha256"] == dataset_fingerprints(source)["corpus_sha256"]
    return result


def immutable_json(path, payload):
    path = Path(path)
    if path.exists():
        if json.loads(path.read_text()) != payload:
            raise ValueError(f"immutable experiment input changed: {path}")
    else:
        atomic_json(path, payload)


def prepare_bindings(source_bindings, root, query_contract, required_indexes=None):
    """Freeze all ten inputs before inference; preserve corpus, IDs and qrels."""
    from pyvi import ViUtils
    root = Path(root).resolve()
    tool = {"package": "pyvi", "version": importlib.metadata.version("pyvi"),
            "function": "pyvi.ViUtils.remove_accents",
            "function_sha256": hashlib.sha256(inspect.getsource(ViUtils.remove_accents).encode()).hexdigest(),
            "decode": "ascii", "stage": "input-before-Qwen", "strip_rewritten_query": False}
    if set(source_bindings) != set(DATASETS):
        raise ValueError("expected exactly the ten active dataset bindings")
    bindings = copy.deepcopy(source_bindings)
    summary = []
    for name in DATASETS:
        old = source_bindings[name]
        source, metadata = load_prepared_dataset(old["prepared_dataset"])
        if dataset_fingerprints(source) != old["dataset_identity"]:
            raise ValueError(f"source identity changed: {name}")
        result = perturb_dataset(source)
        identity = dataset_fingerprints(result)
        directory = root / name
        directory.mkdir(parents=True, exist_ok=True)
        provenance = {**tool, "source_dataset": old["prepared_dataset"],
                      "source_dataset_sha256": sha256(old["prepared_dataset"]),
                      "source_identity": old["dataset_identity"], "derived_identity": identity,
                      "qids_qrels_corpus_unchanged": True}
        mapping = [{"qid": qid, "accented_input": a, "unaccented_input": b}
                   for qid, a, b in zip(source.qids, source.questions, result.questions)]
        immutable_json(directory / "query-perturbation.json", {"metadata": provenance, "queries": mapping})
        destination = directory / "dataset.json.gz"
        new_metadata = {**metadata, "query_perturbation": provenance}
        if destination.exists():
            saved, saved_metadata = load_prepared_dataset(str(destination))
            if saved != result or saved_metadata != new_metadata:
                raise ValueError(f"derived dataset changed: {name}")
        else:
            save_dataset(result, str(destination), metadata=new_metadata)
        binding = bindings[name]
        binding.update(prepared_dataset=str(destination), dataset_identity=identity,
                       query_rewriter_contract=query_contract,
                       query_perturbation=provenance,
                       reformulations=str(directory / "query_reformulations.json"))
        for mode, models in binding["query_vectors"].items():
            for model in models:
                base = directory / "query-vectors" / f"{mode}-{model}"
                models[model] = {"vectors": str(base.with_suffix(".npy")),
                                 "metadata": str(base.with_suffix(".json"))}
        # The old flat raw-index format binds queries as well as corpus. Create
        # a manifest-only derived view; never alter the source document vectors.
        for model, arms in binding["indexes"].items():
            raw = Path(arms["raw"])
            if (raw / "records.json").exists() and not (raw / "artifact.json.gz").exists():
                view = directory / "raw-index-views" / model
                view.mkdir(parents=True, exist_ok=True)
                meta = json.loads((raw / "manifest.json").read_text())
                meta.update(dataset_identity=identity, query_perturbation=provenance,
                            source_index_manifest_sha256=sha256(raw / "manifest.json"))
                immutable_json(view / "manifest.json", meta)
                for filename in ("embeddings.npy", "records.json"):
                    target = (raw / filename).resolve()
                    link = view / filename
                    if not link.exists():
                        link.symlink_to(target)
                    elif link.resolve() != target:
                        raise ValueError(f"raw index view points to different data: {link}")
                arms["raw"] = str(view)
        for model, arms in binding["indexes"].items():
            for arm, path in arms.items():
                if required_indexes is not None and (model, arm) not in required_indexes[name]:
                    continue
                if not (Path(path) / "manifest.json").exists():
                    raise ValueError(f"missing document index: {path}")
        summary.append({"dataset": name, "queries": len(result.qids), "parents": len(result.doc_ids),
                        "changed_queries": sum(a != b for a, b in zip(source.questions, result.questions)),
                        **provenance})
    return bindings, summary


class QueryAssets(Job):
    """Reuse only the existing encoder/checkpoint implementation from Job."""

    def __init__(self, bindings, root, heartbeat):
        self.bindings, self.root, self.heartbeat = bindings, Path(root), heartbeat
        self.cache_dir = Path(".cache/vietraglab/embeddings")
        self.reuse = EmbeddingReuse(self.cache_dir)
        self.batch_size = 256
        self.ledger = self.root / "preparation.jsonl"


def validate_runtime_transition(previous, current):
    """Allow a separately identified quality segment after a platform change."""
    if previous["source_hashes"] != current["source_hashes"]:
        raise ValueError("continuation source differs from previous quality implementation")
    old_env, new_env = previous["environment"], current["environment"]
    if {k: v for k, v in old_env.items() if k != "platform"} != {
            k: v for k, v in new_env.items() if k != "platform"}:
        raise ValueError("continuation changes more than the recorded platform; inspect first")


def previous_results(directory, manifest, bindings):
    """Reference validated old artifacts without rewriting their provenance."""
    if directory is None:
        return []
    previous = read_manifest(directory)
    if previous["methods"] != manifest["methods"] or previous["protocol"] != manifest["protocol"]:
        raise ValueError("previous segment has a different matrix/protocol")
    runtime = json.loads((directory / "implementation.json").read_text())
    validate_runtime_transition(runtime, implementation())
    if json.loads((directory / "inputs.json").read_text()) != bindings:
        raise ValueError("previous segment has different input bindings")
    checked, references = {}, []
    for row in previous["methods"]:
        paths = sorted((directory / "datasets" / row["dataset"] / row["plan"] / row["id"]).glob("attempt-*"))
        if not paths or json.loads((paths[-1] / "execution.status.json").read_text())["status"] != "SUCCEEDED":
            continue
        artifact, metrics, _ = validate_result(paths[-1], row, previous)
        for path, expected in artifact.metadata["input_file_hashes"].items():
            if path not in checked:
                checked[path] = sha256(path)
            if checked[path] != expected:
                raise ValueError(f"previous input changed: {path}")
        references.append({"dataset": row["dataset"], "method": row["id"],
                           "attempt": str(paths[-1].resolve()), "artifact_sha256": sha256(paths[-1] / "artifact.json.gz"),
                           "metrics": metrics, "runtime": runtime, "classification": "EXTERNAL_VALIDATED_QUALITY_RESULT"})
    return references


def execute(args):
    with WriterLock(args.job_root), Heartbeat(args.job_root) as heartbeat:
        try:
            config = json.loads(args.query_config.read_text())
            query_contract = contract(config)
            source = read_manifest(args.source_campaign)
            required = {name: {(model, arm) for row in source["methods"] if row["dataset"] == name
                               for model in row["models"] for arm in row["representations"]} for name in DATASETS}
            bindings, datasets = prepare_bindings(json.loads(args.assets.read_text()), args.data_root,
                                                 query_contract, required)
            campaign_config = copy.deepcopy(source["config"])
            campaign_config["campaign_id"] = args.campaign_id
            campaign = plan_campaign(campaign_config, args.campaign_root)
            manifest = read_manifest(campaign)
            if manifest["methods"] != source["methods"] or len(manifest["methods"]) != 4231:
                raise ValueError("expected exactly the original 4,231 dataset/method cases")
            immutable_json(args.job_root / "assets.json", bindings)
            heartbeat.update(stage="previous-segment-validation", active_campaign=str(campaign))
            references = previous_results(args.previous_campaign, manifest, bindings)
            immutable_json(args.job_root / "previous-results.json", references)
            reused = {(r["dataset"], r["method"]) for r in references}
            immutable_json(args.job_root / "preflight.json", {
                "classification": "SAMPLED_OBSERVATIONAL_RETRIEVAL_ONLY",
                "source_campaign": str(args.source_campaign), "source_spec_sha256": source["spec_sha256"],
                "campaign": str(campaign.resolve()), "datasets": datasets,
                "query_mode": "original=PyVi input; reformulated=Qwen output from PyVi input",
                "models": ["e5", "openai", "aiteamvn", "jina"],
                "model_weights": "equal within each subset", "representation_weights": "equal within each subset",
                "representations": ["raw", "extraction", "anchors"], "dense_bm25_weights": [0.7, 0.3],
                "candidate_k": 100, "ks": [1, 10, 20, 50, 100], "seed": 42,
                "reranker": None, "rerank_top_k": None, "bootstrap_samples": None,
                "vector_search_backend": "numpy", "exact": True, "protocol": manifest["protocol"],
                "online_latency": "not measured; cached-score-fusion is quality-only",
                "query_rewriter_contract": query_contract, "controller_sha256": sha256(__file__),
                "previous_campaign": str(args.previous_campaign) if args.previous_campaign else None,
                "referenced_prior_results": len(references),
                "provenance_policy": "separate runtime segments; old artifacts retained without relabeling; quality only"})
            heartbeat.update(stage="preflight-finished", active_campaign=str(campaign), total=4231)
            if args.prepare_only:
                heartbeat.update(status="SUCCEEDED", stage="inputs-prepared-no-inference")
                return
            producer = QueryAssets(bindings, args.job_root, heartbeat)
            for name in DATASETS:
                search = FrozenSearch(bindings[name])
                for mode in ("original", "reformulated"):
                    heartbeat.update(stage="query-preparation", dataset=name, active_campaign=str(campaign))
                    if mode == "reformulated":
                        rewriter = QwenQueryReformulator(config)
                        heartbeat.update(stage="query-reformulation", branch="shared", completed=0,
                                         total=len(search.dataset.qids), stage_eta=None)
                        reformulate_dataset(search.dataset.questions, search.dataset.qids, search.identity,
                            rewriter, bindings[name]["reformulations"], args.data_root / name / "qwen-cache",
                            on_progress=lambda done, total: heartbeat.update(completed=done, total=total),
                            on_event=lambda event: producer.record(dataset=name, stage="query-reformulation", **event))
                        del rewriter
                        gc.collect()
                    models = sorted({model for row in manifest["methods"]
                                     if row["dataset"] == name and row["query_mode"] == mode for model in row["models"]})
                    lexical_only = {row["id"] for row in manifest["methods"]
                                    if row["dataset"] == name and row["query_mode"] == mode and not row["models"]
                                    and (name, row["id"]) not in reused}
                    if lexical_only:
                        heartbeat.update(stage="quality-campaign", active_campaign=str(campaign), dataset=name)
                        run_campaign(campaign, bindings, dataset=name, method_ids=lexical_only)
                    for model in models:
                        producer.query_cache(name, model, mode, search.queries(mode))
                        gc.collect()
                    selected = {row["id"] for row in manifest["methods"]
                                if row["dataset"] == name and row["query_mode"] == mode
                                and (name, row["id"]) not in reused}
                    heartbeat.update(stage="quality-campaign", active_campaign=str(campaign), dataset=name)
                    if selected:
                        run_campaign(campaign, bindings, dataset=name, method_ids=selected)
                    gc.collect()
                del search
                gc.collect()
            rows = summarize(campaign)
            successful = {(r["dataset"], r["method"]) for r in rows if r["status"] == "SUCCEEDED"}
            if successful & reused or len(successful | reused) != 4231:
                raise ValueError("composite campaign does not cover exactly 4,231 unique successful cases")
            atomic_json(args.job_root / "completion.json", {
                "status": "SUCCEEDED", "classification": "COMPOSITE_SAMPLED_QUALITY_RETRIEVAL_ONLY",
                "prior_segment": str(args.previous_campaign), "new_segment": str(campaign),
                "prior_successful_cases": len(reused), "new_successful_cases": len(successful),
                "unique_successful_cases": len(successful | reused),
                "note": "quality result references across explicitly separate kernel environments; timings are not pooled"})
            heartbeat.update(status="SUCCEEDED", stage="all-4231-quality-cases-finished", completed=4231, total=4231)
        except KeyboardInterrupt:
            heartbeat.update(status="INTERRUPTED", stage="interrupted")
            raise
        except Exception as exc:
            heartbeat.update(status="BLOCKED", error=str(exc), error_type=type(exc).__name__)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--source-campaign", type=Path, required=True)
    parser.add_argument("--query-config", type=Path, required=True)
    parser.add_argument("--job-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--campaign-root", type=Path, default=Path("eval/outputs/campaigns"))
    parser.add_argument("--campaign-id", required=True)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--previous-campaign", type=Path)
    args = parser.parse_args()
    args.job_root.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGTERM, lambda sig, frame: (_ for _ in ()).throw(KeyboardInterrupt("SIGTERM")))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        execute(args)


if __name__ == "__main__":
    main()
