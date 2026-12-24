"""Run only the 211 missing UIT-ViQuAD methods with declared query recovery."""

import argparse
import json
import signal
import threading
from pathlib import Path

from vietraglab.evaluation.campaign_progress import WriterLock, atomic_json
from vietraglab.evaluation.experiment_campaign import (
    REQUIRED,
    fingerprint,
    plan_campaign,
    read_manifest,
    run_campaign,
    validate_result,
)
from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
from vietraglab.evaluation.parallel_query_campaign import Status, now, release_memory, waiting_lock
from vietraglab.evaluation.unaccented_campaign import QueryAssets, immutable_json

OLD = Path("eval/outputs/jobs/pyvi-accelerated-2026-11-18")
NAME = "UIT-ViQuAD"


class LockedStatus(Status):
    def __init__(self, *args, **kwargs):
        self.mutex = threading.RLock()
        super().__init__(*args, **kwargs)

    def update(self, **fields):
        with self.mutex:
            super().update(**fields)


def freeze_references(root, target):
    prior = {(r["dataset"], r["method"]): r for r in json.loads((OLD / "references.json").read_text())}
    refs, missing = [], []
    for row in target["methods"]:
        key = row["dataset"], row["id"]
        if key in prior:
            path = Path(prior[key]["attempt"])
        else:
            base = OLD / "campaigns" / f"pyvi-fast-2026-11-18-{row['dataset']}"
            folder = base / "datasets" / row["dataset"] / row["plan"] / row["id"]
            paths = sorted(folder.glob("attempt-*/execution.status.json"))
            if not paths or json.loads(paths[-1].read_text())["status"] != "SUCCEEDED":
                missing.append(row)
                continue
            path = paths[-1].parent
        if json.loads((path / "execution.status.json").read_text())["status"] != "SUCCEEDED":
            raise ValueError("referenced attempt no longer successful")
        hashes_path = path / "artifacts.sha256.json"
        hashes = json.loads(hashes_path.read_text())
        if any(not (path / name).is_file() or not hashes.get(name) for name in REQUIRED):
            raise ValueError("referenced result missing required evidence")
        refs.append({"dataset": row["dataset"], "method": row["id"], "plan": row["plan"],
                     "attempt": str(path.resolve()), "artifact_hashes": hashes,
                     "hash_manifest_sha256": sha256(hashes_path)})
    if len(refs) != 4020 or len(missing) != 211 or any(
            r["dataset"] != NAME or r["query_mode"] != "reformulated" for r in missing):
        raise ValueError("recovery scope differs from 4020 preserved plus 211 reformulated cases")
    immutable_json(root / "references.json", refs)
    immutable_json(root / "selected-methods.json", missing)
    return refs, missing


def new_successes(campaign, selected):
    found = []
    for row in selected:
        folder = campaign / "datasets" / NAME / row["plan"] / row["id"]
        paths = sorted(folder.glob("attempt-*/execution.status.json"))
        if paths and json.loads(paths[-1].read_text())["status"] == "SUCCEEDED":
            found.append((row, paths[-1].parent))
    return found


def display(root, status, campaign, selected):
    successes = new_successes(campaign, selected)
    status.update(succeeded_methods=4020 + len(successes), total_methods=4231,
                  new_successes=len(successes), preserved_successes=4020)
    lines = ["# PyVi UIT-ViQuAD recovery continuation", "",
             f"Status: {status.state['status']}", f"Updated: {status.state['updated_at']}",
             f"Stage: {status.state.get('stage')}",
             f"Completed: {4020 + len(successes)}/4231",
             f"UIT-ViQuAD: {211 + len(successes)}/422", "",
             "Generation policy: 999 unchanged Qwen queries + 1 explicitly recovered query.",
             "Scope: sampled observational retrieval-only; no rerank/online latency claim."]
    child = campaign / "process.json"
    if child.exists():
        d = json.loads(child.read_text())
        lines += [f"Method: {d.get('method')}",
                  f"Query samples: {d.get('completed_samples')}/{d.get('total_samples')}"]
    (root / "STATUS.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    status = LockedStatus(root, stage="preflight", generation_policy="ONE_DECLARED_QUERY_RECOVERY")
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt("SIGTERM")))
    campaign, selected, stop, thread, monitor_errors = None, [], threading.Event(), None, []
    with WriterLock(root), WriterLock(OLD):
        try:
            query_root = root / "query-recovery"
            ready = json.loads((query_root / "process.json").read_text())
            if ready["status"] != "SUCCEEDED":
                raise ValueError("single-query recovery did not succeed")
            bindings = json.loads((query_root / "assets.json").read_text())
            search = FrozenSearch(bindings[NAME])
            questions = search.queries("reformulated")
            if len(questions) != 1000 or search.reformulation["technical_recovery"]["recovered_distinct_queries"] != 1:
                raise ValueError("missing full query set or explicit recovery provenance")
            target = json.loads((OLD / "target.json").read_text())
            refs, selected = freeze_references(root, target)
            config = {**target["config"], "campaign_id": "pyvi-uit-query-recovery-2026-11-24", "datasets": [NAME]}
            campaign = plan_campaign(config, root / "campaigns")
            manifest = read_manifest(campaign)
            wanted = [r for r in manifest["methods"] if r["query_mode"] == "reformulated"]
            if wanted != selected:
                raise ValueError("recovery selected methods differ from original matrix")
            immutable_json(root / "assets.json", bindings)
            status.update(query_reformulation_sha256=sha256(query_root / "query_reformulations.json"),
                          campaign=str(campaign), selected_methods=len(selected))

            def monitor():
                while not stop.wait(10):
                    try:
                        display(root, status, campaign, selected)
                    except Exception as exc:
                        monitor_errors.append(str(exc))

            thread = threading.Thread(target=monitor, daemon=True)
            thread.start()
            producer = QueryAssets(bindings, root, status)
            for model in ("aiteamvn", "e5", "jina", "openai"):
                status.update(stage="query-embedding", branch=f"{model}/query-reformulated")
                with waiting_lock(OLD / "embedding-cache-lock", status):
                    with waiting_lock(OLD / "model-load-lock", status):
                        producer.query_cache(NAME, model, "reformulated", questions)
                release_memory()
            status.update(stage="quality-campaign")
            display(root, status, campaign, selected)
            run_campaign(campaign, bindings, dataset=NAME, method_ids={r["id"] for r in selected})
            results = new_successes(campaign, selected)
            if len(results) != 211:
                raise ValueError("remaining matrix is incomplete")
            status.update(stage="final-artifact-validation")
            reference = FrozenSearch(bindings[NAME])
            expected = reference.queries("reformulated")
            for i, (row, path) in enumerate(results, 1):
                artifact, _, _ = validate_result(path, row, manifest)
                if artifact.questions != expected or artifact.original_questions != reference.dataset.questions:
                    raise ValueError("result uses a different shared query artifact")
                if artifact.metadata["query_reformulation"] != reference.reformulation:
                    raise ValueError("result omitted mixed recovery provenance")
                if any(getattr(artifact, field) != getattr(reference.dataset, field)
                       for field in ("contexts", "doc_ids", "gold_lists", "qids")):
                    raise ValueError("result corpus/qrels/IDs differ")
                status.update(validated_new_artifacts=i)
            status.update(stage="preserved-artifact-hash-validation")
            for i, ref in enumerate(refs, 1):
                path = Path(ref["attempt"])
                if sha256(path / "artifacts.sha256.json") != ref["hash_manifest_sha256"]:
                    raise ValueError("preserved result hash manifest changed")
                for name in REQUIRED:
                    if sha256(path / name) != ref["artifact_hashes"][name]:
                        raise ValueError(f"preserved artifact changed: {path / name}")
                status.update(validated_preserved_artifacts=i)
            atomic_json(root / "completion.json", {"status": "SUCCEEDED", "unique_quality_cases": 4231,
                "preserved_cases": 4020, "new_cases": 211, "completed_at": now(),
                "classification": "COMPOSITE_SAMPLED_OBSERVATIONAL_RETRIEVAL_ONLY_WITH_ONE_QUERY_RECOVERY",
                "query_reformulation_sha256": status.state["query_reformulation_sha256"],
                "references_sha256": sha256(root / "references.json"),
                "selected_methods_sha256": sha256(root / "selected-methods.json"),
                "campaign_spec_sha256": manifest["spec_sha256"], "timings_pooled": False,
                "provenance": "4020 preserved required-file hashes; 211 new artifacts/metrics/query/corpus/qrels audited",
                "generation_policy": reference.reformulation["technical_recovery"],
                "monitor_errors": monitor_errors, "implementation_sha256": fingerprint(
                    json.loads((campaign / "implementation.json").read_text()))})
            status.update(status="SUCCEEDED", stage="all-quality-cases-finished")
        except KeyboardInterrupt:
            status.update(status="INTERRUPTED")
            raise
        except Exception as exc:
            status.update(status="BLOCKED", error=str(exc), error_type=type(exc).__name__)
            raise
        finally:
            stop.set()
            if thread is not None:
                thread.join()
            if campaign is not None:
                display(root, status, campaign, selected)


if __name__ == "__main__":
    main()
