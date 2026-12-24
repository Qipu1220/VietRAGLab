#!/usr/bin/env python3
"""Recover explicitly selected failed parents without changing a frozen producer.

Run only after the producer has stopped. Generation, validation, prompts, source
and cache keys are the producer's existing contracts. No query/qrels are sent.
"""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from vietraglab.commands.common import _dotenv_value
from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.evaluation import paper_campaign_job
from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.evaluation.experiment_matrix import DATASETS
from vietraglab.evaluation.paper_campaign_job import audited_profile
from vietraglab.transformations.factuality import FactualAuditor
from vietraglab.transformations.models import SourceDocument, stable_hash
from vietraglab.transformations.runner import OpenAIJSONClient, TransformationConfig, TransformationRunner
from vietraglab.transformations.tokenizer import TiktokenTokenCounter


def validate_loaded_producer(frozen):
    # Recovery can import an immutable snapshot through PYTHONPATH. Validate
    # the code actually loaded, rather than the unrelated live working tree.
    code = Path(paper_campaign_job.__file__).resolve().parents[1]
    expected = {**frozen["producer_dependencies"],
                "evaluation/paper_campaign_job.py": frozen["producer_sha256"]}
    for name, digest in expected.items():
        if hashlib.sha256((code / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"frozen producer dependency changed: {name}")
    return code


def prepare(args):
    frozen = json.loads((args.job_root / "job.json").read_text())
    validate_loaded_producer(frozen)
    binding = json.loads(args.assets.read_text())[args.dataset]
    ds, _ = load_prepared_dataset(binding["prepared_dataset"])
    if dataset_fingerprints(ds) != binding["dataset_identity"]:
        raise ValueError("frozen dataset identity changed")
    asset_root = Path(binding["prepared_dataset"]).parent / "assets"
    counter = TiktokenTokenCounter("text-embedding-3-large")
    profile = audited_profile(args.dataset)
    config = TransformationConfig(
        dataset=profile.name, model=_dotenv_value("OPENAI_LLM_MODEL", ".env"),
        embedding_limit=512, checkpoint_path=str(asset_root / "checkpoints/transform.sqlite"),
        cache_dir=str(Path(".cache/vietraglab/transformations") / args.dataset),
        tokenizer_revision=counter.revision, workers=4, max_validation_retries=2,
    )
    if config.model != frozen["factual_audit"]["model"]:
        raise ValueError("configured audit/generation model changed")
    requested = set(args.parents or [])
    if args.parents and len(requested) != len(args.parents):
        raise ValueError("duplicate requested parents")
    sources = [SourceDocument(args.dataset, parent, text,
                             source_file=binding["prepared_dataset"], source_record=str(i))
               for i, (parent, text) in enumerate(zip(ds.doc_ids, ds.contexts))
               if args.list_failed or parent in requested]
    if not args.list_failed and {s.parent_doc_id for s in sources} != requested:
        raise ValueError("requested parent is outside the frozen sample")
    connection = sqlite3.connect(f"file:{config.checkpoint_path}?mode=ro", uri=True)
    try:
        selected = []
        for source in sources:
            task = stable_hash({"source": source.source_hash, "parent": source.parent_doc_id,
                                "config": config.__dict__})
            row = connection.execute("SELECT status,error FROM tasks WHERE task_key=?", (task,)).fetchone()
            if args.list_failed:
                if row and row[0] == "failed":
                    selected.append(source)
                continue
            if row is None or row[0] != "failed":
                raise ValueError(f"parent lacks a failed task under this exact contract: {source.parent_doc_id}")
    finally:
        connection.close()
    return frozen, config, profile, counter, selected if args.list_failed else sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--dataset", choices=DATASETS, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--parents", nargs="+")
    selection.add_argument("--list-failed", action="store_true", help="List exact-contract failed parents without API calls")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Validate scope/contracts without API calls")
    args = parser.parse_args()
    # This same lock excludes the producer and any concurrent recovery writer.
    with WriterLock(args.job_root):
        frozen, config, profile, counter, sources = prepare(args)
        if args.check or args.list_failed:
            print(json.dumps({"status": "PREFLIGHT_PASSED", "dataset": args.dataset,
                              "parents": [s.parent_doc_id for s in sources],
                              "max_generation_requests": 3 * len(sources)}, indent=2))
            return 0
        if args.output.exists():
            raise ValueError("preserve prior recovery evidence; choose a new output directory")
        args.output.mkdir(parents=True)
        with ProcessLog(args.output, dataset=args.dataset, parents=args.parents) as process:
            auditor = FactualAuditor(OpenAIJSONClient(config.model, env_file=".env", timeout=180),
                                    Path(".cache/vietraglab/factual-audit/source-entailment-v1"))
            if auditor.contract != frozen["factual_audit"]:
                raise ValueError("frozen semantic audit contract changed")
            runner = TransformationRunner(
                profile, config, OpenAIJSONClient(config.model, env_file=".env", timeout=180), counter,
                auditor=auditor,
                progress=lambda done, total, units, anchors, failures: process.update(
                    stage="targeted-transformation-recovery", completed=done, total=total,
                    extraction_units=units, anchor_questions=anchors, failures=failures),
            )
            process.event("recovery-started", policy="existing bounded correction; no prompt/source changes")
            report = {
                "dataset": args.dataset, "parents": args.parents,
                "source_hashes": {s.parent_doc_id: s.source_hash for s in sources},
                "producer_sha256": frozen["producer_sha256"],
                "audit_contract": auditor.contract,
                "recovery_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "note": "Only failed parents retried; valid outputs enter existing validated cache. Not experiment completion.",
            }
            try:
                result = runner.transform(sources)
            except RuntimeError as exc:
                # The strict runner raises rather than returning a partial result.
                # Preserve terminal recovery evidence even in that case.
                report.update(status="BLOCKED", error=str(exc), audit_usage=auditor.usage)
                atomic_json(args.output / "report.json", report)
                process.update(status="BLOCKED", stage="targeted-recovery-incomplete", error=str(exc))
                process.event("recovery-blocked", error=str(exc))
                return 1
            report.update({
                "status": "BLOCKED" if result.failures else "SUCCEEDED",
                "extraction_units": len(result.extractions), "anchors": len(result.anchors),
                "failures": result.failures, "generation_usage": result.usage,
                "audit_usage": auditor.usage, "requests_log": result.request_log,
            })
            atomic_json(args.output / "report.json", report)
            if result.failures:
                process.update(status="BLOCKED", stage="targeted-recovery-incomplete")
                process.event("recovery-blocked", failures=result.failures)
                return 1
            process.update(status="SUCCEEDED", stage="targeted-recovery-finished")
            process.event("recovery-finished", parents=args.parents)
            print("TARGETED_RECOVERY_SUCCEEDED", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
