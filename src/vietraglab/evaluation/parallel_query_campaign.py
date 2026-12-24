"""Two dataset workers with exact aligned fusion and immutable quality references."""

import argparse
import ast
import copy
import ctypes
import gc
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from ..artifacts import load_artifact
from ..query_formula.qwen import QwenQueryReformulator, reformulate_dataset
from .campaign_progress import WriterLock, atomic_json
from .experiment_campaign import fingerprint, implementation, plan_campaign, read_manifest, run_campaign, summarize
from .experiment_matrix import DATASETS
from .experiment_search import FrozenSearch, sha256
from .paper_campaign_job import EmbeddingReuse
from .unaccented_campaign import QueryAssets, immutable_json

OLD_JOB = Path("eval/outputs/jobs/pyvi-unaccented-kernel-continuation-2026-11-13")
OLD = Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13")
INITIAL = Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-2026-11-12")
REFERENCE_SOURCE = Path("eval/outputs/implementations/pyvi-unaccented-kernel-continuation-2026-11-13/src/vietraglab")
PROOF = Path("eval/reports/pyvi-fusion-performance-2026-11-18/equivalence.json")
REWRITE_CONFIG = Path("eval/configs/query-rewriter.qwen3-4b.json")
DATA_ROOT = Path("eval/outputs/pyvi-unaccented-q1000-seed42-2026-11-12")


def now():
    return datetime.now(timezone.utc).isoformat()


def available_gib():
    lines = Path("/proc/meminfo").read_text().splitlines()
    return next(int(line.split()[1]) / 1024**2 for line in lines if line.startswith("MemAvailable:"))


def release_memory():
    gc.collect()
    ctypes.CDLL(None).malloc_trim(0)


class Status:
    def __init__(self, directory, **fields):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.state = {"pid": os.getpid(), "status": "RUNNING", "started_at": now(), **fields}

    def update(self, **fields):
        self.state.update(fields, updated_at=now())
        atomic_json(self.directory / "process.json", self.state)


@contextmanager
def waiting_lock(directory, status):
    directory.mkdir(parents=True, exist_ok=True)
    while True:
        lock = WriterLock(directory)
        try:
            lock.__enter__()
            break
        except RuntimeError:
            status.update(resource_wait=str(directory))
            time.sleep(2)
    try:
        yield
    finally:
        lock.__exit__(None, None, None)
        status.update(resource_wait=None)


class GuardedQwen(QwenQueryReformulator):
    def __init__(self, config, root, status):
        super().__init__(config)
        self.root, self.status = root, status

    def _load(self):
        if self.model is not None:
            return
        release_memory()
        with waiting_lock(self.root / "model-load-lock", self.status):
            while available_gib() < 24:
                self.status.update(stage="waiting-for-model-memory", available_gib=available_gib())
                time.sleep(5)
                release_memory()
            self.status.update(stage="query-reformulation", available_gib=available_gib())
            super()._load()


def function_ast(path, name):
    tree = ast.parse(Path(path).read_text())
    return ast.dump(next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name))


def freeze_references(root):
    """Hash/metadata validation; old artifacts and runtime labels remain intact."""
    bindings = json.loads((OLD_JOB / "assets.json").read_text())
    manifest = read_manifest(OLD)
    proof = json.loads(PROOF.read_text())
    source_root = Path(__file__).resolve().parents[1]
    if proof["status"] != "PASS" or proof["helper_sha256"] != sha256(source_root / "transformations/aligned_fusion.py"):
        raise ValueError("aligned fusion equivalence proof differs from executing helper")
    if function_ast(source_root / "transformations/retrieval.py", "max_pool_parent_scores") != function_ast(
            REFERENCE_SOURCE / "transformations/retrieval.py", "max_pool_parent_scores"):
        raise ValueError("pooling changed; old atomic scores cannot be reused")
    runtimes = {directory: json.loads((directory / "implementation.json").read_text()) for directory in (INITIAL, OLD)}
    manifests = {directory: read_manifest(directory) for directory in (INITIAL, OLD)}
    if any(m["methods"] != manifest["methods"] or m["protocol"] != manifest["protocol"] for m in manifests.values()):
        raise ValueError("historical segments have different matrix/protocol")
    refs, hashes = [], {}
    for dataset in DATASETS:
        search = FrozenSearch(bindings[dataset])
        for row in (r for r in manifest["methods"] if r["dataset"] == dataset):
            successes = []
            for directory in (INITIAL, OLD):
                paths = sorted((directory / "datasets" / dataset / row["plan"] / row["id"]).glob("attempt-*"))
                if paths and json.loads((paths[-1] / "execution.status.json").read_text())["status"] == "SUCCEEDED":
                    successes.append((directory, paths[-1]))
            if len(successes) > 1:
                raise ValueError("duplicate prior success; require explicit reconciliation")
            if not successes:
                continue
            directory, path = successes[0]
            expected = json.loads((path / "artifacts.sha256.json").read_text())
            for filename in ("artifact.json.gz", "metrics.json", "timing.json", "ranks.json", "usage.json", "latency.jsonl"):
                if sha256(path / filename) != expected[filename]:
                    raise ValueError(f"historical artifact changed: {path / filename}")
            artifact = load_artifact(str(path / "artifact.json.gz"))
            meta = artifact.metadata
            if (meta["campaign_spec_sha256"] != manifests[directory]["spec_sha256"]
                    or meta["method_spec"] != row or meta["dataset_identity"] != search.identity
                    or meta["implementation_sha256"] != fingerprint(runtimes[directory])):
                raise ValueError("historical spec/input/runtime metadata differs")
            if artifact.questions != search.queries(row["query_mode"]):
                raise ValueError("historical query text differs")
            if row["query_mode"] == "reformulated" and (not meta.get("query_reformulation") or artifact.original_questions != search.dataset.questions):
                raise ValueError("historical reformulation provenance differs")
            if any(getattr(artifact, field) != getattr(search.dataset, field) for field in ("contexts", "doc_ids", "gold_lists", "qids")):
                raise ValueError("historical corpus/qrels/qids differ")
            for filename, digest in meta["input_file_hashes"].items():
                if filename not in hashes:
                    hashes[filename] = sha256(filename)
                if hashes[filename] != digest:
                    raise ValueError(f"historical input changed: {filename}")
            refs.append({"dataset": dataset, "method": row["id"], "attempt": str(path.resolve()),
                         "artifact_sha256": expected["artifact.json.gz"], "runtime": runtimes[directory],
                         "metrics": json.loads((path / "metrics.json").read_text()),
                         "validation": "required file hashes, method/runtime metadata, query/corpus/qrels and current input hashes; stored metrics preserved"})
        atomic_json(root / "reference-progress.json", {"dataset": dataset, "validated_prior_cases": len(refs), "updated_at": now()})
    immutable_json(root / "assets.json", bindings)
    immutable_json(root / "references.json", refs)
    immutable_json(root / "target.json", manifest)
    immutable_json(root / "preflight.json", {"classification": "SAMPLED_OBSERVATIONAL_QUALITY_RETRIEVAL_ONLY",
        "target_cases": len(manifest["methods"]), "prior_validated_cases": len(refs), "max_dataset_workers": 2,
        "source_runtime_segments": [str(INITIAL), str(OLD)], "equivalence_proof": str(PROOF),
        "equivalence_sha256": sha256(PROOF), "fusion_helper_sha256": proof["helper_sha256"],
        "protocol": manifest["protocol"], "query_contract": bindings[DATASETS[0]]["query_rewriter_contract"],
        "representation_weights": "unchanged equal weights per selected subset", "dense_model_weights": "unchanged equal weights per selected subset",
        "sampling": manifest["config"]["sampling"], "data_root": str(DATA_ROOT), "output_root": str(root.resolve()),
        "resource_policy": "8 model threads per worker; serialize model loads and embedding cache writes; require24GiB before loading Qwen",
        "timing_policy": "concurrent quality sweep only; do not pool or report as online latency", "new_api_scope": "only missing query assets; no document preparation"})
    immutable_json(root / "implementation.json", implementation())


def migrate_score_cache(root, dataset, campaign):
    bindings = json.loads((root / "assets.json").read_text())
    identity = bindings[dataset]["dataset_identity"]
    source_root = Path(__file__).resolve().parents[1]
    destination = campaign / "shared-score-cache"
    destination.mkdir(exist_ok=True)
    count = 0
    for header in sorted((OLD / "shared-score-cache").glob("*/metadata.json")):
        meta = json.loads(header.read_text())
        if meta["identity"]["dataset_identity"] != identity:
            continue
        array = header.parent / "scores.npy"
        if sha256(array) != meta["array_sha256"]:
            raise ValueError("source atomic score cache changed")
        derived = copy.deepcopy(meta)
        derived["identity"]["source_hashes"]["transformations/retrieval.py"] = sha256(source_root / "transformations/retrieval.py")
        key = hashlib.sha256(json.dumps(derived["identity"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        folder = destination / key
        folder.mkdir(exist_ok=True)
        link = folder / "scores.npy"
        if not link.exists():
            link.symlink_to(array.resolve())
        elif link.resolve() != array.resolve():
            raise ValueError("derived score cache link differs")
        derived["derivation"] = {"source_metadata": str(header.resolve()), "source_metadata_sha256": sha256(header),
                                 "proof": str(PROOF), "reason": "pooling unchanged by AST; fusion bit-exact; immutable atomic arrays reused"}
        immutable_json(folder / "metadata.json", derived)
        count += 1
    return count


def worker(root, dataset):
    directory = root / "workers" / dataset
    status = Status(directory, dataset=dataset)
    with WriterLock(directory):
        try:
            bindings = json.loads((root / "assets.json").read_text())
            target = json.loads((root / "target.json").read_text())
            refs = {(r["dataset"], r["method"]) for r in json.loads((root / "references.json").read_text())}
            config = copy.deepcopy(target["config"])
            config.update(campaign_id=f"pyvi-fast-2026-11-18-{dataset}", datasets=[dataset])
            campaign = plan_campaign(config, root / "campaigns")
            rows = read_manifest(campaign)["methods"]
            assert rows == [r for r in target["methods"] if r["dataset"] == dataset]
            status.update(stage="score-cache-reuse", campaign=str(campaign))
            count = migrate_score_cache(root, dataset, campaign)
            status.update(reused_atomic_score_arrays=count)
            producer = QueryAssets(bindings, directory, status)
            search = FrozenSearch(bindings[dataset])
            for mode in ("original", "reformulated"):
                selected = [r for r in rows if r["query_mode"] == mode and (dataset, r["id"]) not in refs]
                if not selected:
                    continue
                if mode == "reformulated":
                    status.update(stage="query-reformulation", completed=0, total=len(search.dataset.qids))
                    rewriter = GuardedQwen(json.loads(REWRITE_CONFIG.read_text()), root, status)
                    reformulate_dataset(search.dataset.questions, search.dataset.qids, search.identity, rewriter,
                        bindings[dataset]["reformulations"], DATA_ROOT / dataset / "qwen-cache",
                        on_progress=lambda done, total: status.update(completed=done, total=total),
                        on_event=lambda event: producer.record(dataset=dataset, stage="query-reformulation", **event))
                    del rewriter
                    release_memory()
                for model in sorted({model for row in selected for model in row["models"]}):
                    with waiting_lock(root / "embedding-cache-lock", status):
                        entry = bindings[dataset]["query_vectors"][mode][model]
                        if not all(Path(path).exists() for path in entry.values()):
                            producer.reuse = EmbeddingReuse(producer.cache_dir)
                        with waiting_lock(root / "model-load-lock", status):
                            producer.query_cache(dataset, model, mode, search.queries(mode))
                    release_memory()
                status.update(stage="quality-campaign", campaign=str(campaign))
                run_campaign(campaign, bindings, dataset=dataset, method_ids={r["id"] for r in selected})
                release_memory()
            summary = summarize(campaign)
            success = {(r["dataset"], r["method"]) for r in summary if r["status"] == "SUCCEEDED"}
            wanted = {(dataset, r["id"]) for r in rows}
            if success & refs or (success | (refs & wanted)) != wanted:
                raise ValueError("dataset success/reference coverage is incomplete or duplicated")
            status.update(status="SUCCEEDED", stage="dataset-finished", new_successes=len(success), referenced_successes=len(refs & wanted))
        except KeyboardInterrupt:
            status.update(status="INTERRUPTED", stage="interrupted")
            raise
        except Exception as exc:
            status.update(status="BLOCKED", error=str(exc), error_type=type(exc).__name__)
            raise


def composite(root):
    target = json.loads((root / "target.json").read_text())
    refs = {(r["dataset"], r["method"]): r for r in json.loads((root / "references.json").read_text())}
    counts = {dataset: {"done": 0, "target": 0} for dataset in DATASETS}
    for row in target["methods"]:
        dataset = row["dataset"]
        counts[dataset]["target"] += 1
        key = dataset, row["id"]
        if key in refs:
            counts[dataset]["done"] += 1
            continue
        folder = root / "campaigns" / f"pyvi-fast-2026-11-18-{dataset}" / "datasets" / dataset / row["plan"] / row["id"]
        paths = sorted(folder.glob("attempt-*/execution.status.json"))
        if paths and json.loads(paths[-1].read_text())["status"] == "SUCCEEDED":
            counts[dataset]["done"] += 1
    return counts


def manage(root, prepare_only=False):
    root.mkdir(parents=True, exist_ok=True)
    status = Status(root, stage="preflight", max_workers=2)
    running = {}
    with WriterLock(root):
        try:
            if not (root / "preflight.json").exists():
                status.update(stage="reference-validation")
                with WriterLock(OLD), WriterLock(INITIAL):
                    freeze_references(root)
            immutable_json(root / "implementation.json", implementation())
            counts = composite(root)
            if prepare_only:
                status.update(status="SUCCEEDED", stage="preflight-only", counts=counts)
                return
            queue = [d for d in DATASETS if counts[d]["done"] < counts[d]["target"]]
            failed = []
            while queue or running:
                while queue and len(running) < 2 and not failed:
                    dataset = queue.pop(0)
                    directory = root / "workers" / dataset
                    directory.mkdir(parents=True, exist_ok=True)
                    with (directory / "pipeline.log").open("a") as log:
                        process = subprocess.Popen([sys.executable, "-m", "vietraglab.evaluation.parallel_query_campaign", "worker", "--root", str(root), "--dataset", dataset],
                                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log)
                    running[dataset] = process
                workers = {}
                for dataset, process in list(running.items()):
                    path = root / "workers" / dataset / "process.json"
                    workers[dataset] = json.loads(path.read_text()) if path.exists() else {"status": "STARTING", "pid": process.pid}
                    result = process.poll()
                    if result is not None:
                        if result:
                            failed.append({"dataset": dataset, "exit_code": result, "state": workers[dataset]})
                        del running[dataset]
                counts = composite(root)
                done = sum(v["done"] for v in counts.values())
                status.update(stage="parallel-datasets", succeeded_methods=done, total_methods=4231,
                              workers=workers, counts=counts, available_gib=available_gib(), failures=failed)
                lines = ["# PyVi accelerated campaign", "", f"Status: {status.state['status']}",
                         f"Updated: {status.state['updated_at']}", f"Completed: {done}/4231", "Max dataset workers: 2", ""]
                lines += [f"- {d}: {c['done']}/{c['target']}" for d, c in counts.items()]
                lines += ["", "Active workers:"] + [f"- {d}: {v.get('stage', v.get('status'))}; PID {v.get('pid')}" for d, v in workers.items()]
                (root / "STATUS.md").write_text("\n".join(lines) + "\n")
                if failed and not running:
                    raise RuntimeError(f"dataset worker blocked: {failed}")
                if running:
                    time.sleep(5)
            if sum(v["done"] for v in counts.values()) != 4231:
                raise ValueError("composite target incomplete")
            atomic_json(root / "completion.json", {"status": "SUCCEEDED", "unique_quality_cases": 4231, "counts": counts,
                         "classification": "COMPOSITE_SAMPLED_OBSERVATIONAL_RETRIEVAL_ONLY", "timings_pooled": False})
            status.update(status="SUCCEEDED", stage="all-quality-cases-finished")
        except KeyboardInterrupt:
            for process in running.values():
                process.terminate()
            for process in running.values():
                process.wait()
            status.update(status="INTERRUPTED")
            raise
        except Exception as exc:
            status.update(status="BLOCKED", error=str(exc))
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["manage", "worker"])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--dataset", choices=DATASETS)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda sig, frame: (_ for _ in ()).throw(KeyboardInterrupt("SIGTERM")))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        if args.mode == "manage":
            manage(args.root, args.prepare_only)
        elif args.dataset:
            worker(args.root, args.dataset)
        else:
            parser.error("worker requires dataset")


if __name__ == "__main__":
    main()
