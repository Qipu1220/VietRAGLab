#!/usr/bin/env python3
"""Publish validated cached parents and an explicitly reviewed source correction.

No generation requests. Semantic validation may make audit requests for changed
payloads. Original caches and rejected attempts are never overwritten.
"""

import argparse
import json
from dataclasses import replace
from pathlib import Path

from recover_transform_candidates import POLICY, original_helper

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.transformations.encoder_budget import EncoderBudget
from vietraglab.transformations.factuality import FactualAuditor
from vietraglab.transformations.models import TransformationResult
from vietraglab.transformations.runner import OpenAIJSONClient, TransformationRunner, _source_windows
from vietraglab.transformations.serialization import build_index_records, write_transformation_artifacts
from vietraglab.transformations.validation import canonicalize_payload

REVIEW_POLICY = "source-backed-reviewed-boundary-correction-v1"


def prepare(args):
    prior = json.loads(args.prior_report.read_text())
    args.dataset, args.parents, args.list_failed = prior["dataset"], prior["parents"], False
    frozen, config, profile, counter, sources = original_helper().prepare(args)
    if (prior["policy"] != POLICY or prior["producer_sha256"] != frozen["producer_sha256"]
            or prior["audit_contract"] != frozen["factual_audit"]
            or prior["source_hashes"] != {s.parent_doc_id: s.source_hash for s in sources}):
        raise ValueError("prior repair provenance differs from the frozen producer")
    correction = json.loads(args.correction.read_text())
    path = Path(correction["rejected_path"])
    if sha256(path) != correction["rejected_sha256"] or json.loads(path.read_text())["response"] != correction["before"]:
        raise ValueError("reviewed rejected-candidate identity changed")
    changed = replace(config, transform_version=POLICY,
                      cache_dir=str(args.prior_report.parent / "generation-cache"),
                      checkpoint_path=str(args.prior_report.parent / "checkpoint.sqlite"))
    runner = TransformationRunner(profile, changed, None, counter)
    payloads = {}
    for source in sources:
        if len(_source_windows(source, counter, changed)) != 1:
            raise ValueError("review finalizer requires a single source window")
        if source.parent_doc_id == correction["parent"]:
            if source.source_hash != correction["source_hash"]:
                raise ValueError("reviewed source hash changed")
            payload = correction["after"]
        else:
            payload = json.loads((Path(changed.cache_dir) / (runner._cache_key(source, 0) + ".json")).read_text())
        # All schema/offset/numeric/coverage guards before any audit request.
        canonicalize_payload(payload, source, profile)
        payloads[source.parent_doc_id] = payload
    if correction["parent"] not in payloads:
        raise ValueError("reviewed parent outside prior repair scope")
    return frozen, config, profile, sources, payloads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("job-root", "assets", "prior-report", "correction", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with WriterLock(args.job_root):
        frozen, config, profile, sources, payloads = prepare(args)
        if args.check:
            print(json.dumps({"status": "PREFLIGHT_PASSED", "parents": args.parents, "generation_requests": 0}))
            return 0
        if args.output.exists():
            raise ValueError("preserve prior finalization evidence; choose a new output")
        args.output.mkdir(parents=True)
        with ProcessLog(args.output, dataset=args.dataset) as process:
            specification = {"policy": REVIEW_POLICY, "dataset": args.dataset, "parents": args.parents,
                "producer_sha256": frozen["producer_sha256"], "audit_contract": frozen["factual_audit"],
                "source_hashes": {s.parent_doc_id: s.source_hash for s in sources},
                "prior_report": str(args.prior_report), "prior_report_sha256": sha256(args.prior_report),
                "correction": str(args.correction), "correction_sha256": sha256(args.correction),
                "helper_sha256": sha256(Path(__file__))}
            atomic_json(args.output / "specification.json", specification)
            report = {**specification, "status": "RUNNING", "generation_requests": 0}
            atomic_json(args.output / "report.json", report)
            try:
                auditor = FactualAuditor(OpenAIJSONClient(config.model, env_file=".env", timeout=180),
                                         Path(".cache/vietraglab/factual-audit/source-entailment-v1"))
                if auditor.contract != frozen["factual_audit"]:
                    raise ValueError("offline audit contract changed")
                units, anchors = [], []
                provenance = {"policy": REVIEW_POLICY, "specification_path": str(args.output / "specification.json"),
                              "specification_sha256": sha256(args.output / "specification.json")}
                for i, source in enumerate(sources):
                    process.update(stage="validating-reviewed-correction", parent=source.parent_doc_id, completed=i, total=len(sources))
                    extracted, grounded = canonicalize_payload(payloads[source.parent_doc_id], source, profile, auditor=auditor)
                    units.extend(replace(u, metadata={**u.metadata, "generation_repair": provenance}) for u in extracted)
                    anchors.extend(grounded)
                budget = EncoderBudget()
                result = TransformationResult(sources, units, anchors, {},
                    manifest={"encoder_budget": budget.contract, "tokenizer_revision": budget.revision})
                build_index_records(result, arm="extraction-anchors", counter=budget)
                for model in ("e5", "openai", "aiteamvn", "jina"):
                    for arm in ("extraction", "anchors"):
                        budget.validate(result.records[arm], model)
                artifact = args.output / "transform"
                write_transformation_artifacts(result, artifact, dataset=args.dataset, transform_version=REVIEW_POLICY,
                    profile_version=profile.prompt_version, schema_version=profile.schema_version,
                    model=config.model, model_settings={}, tokenizer_revision=budget.revision,
                    source_metadata={"generation_repair": provenance, "audit_contract": auditor.contract})
                report.update(status="SUCCEEDED", artifact=str(artifact), audit_usage=auditor.usage,
                              extraction_units=len(units), anchor_questions=len(anchors), failures=[])
                atomic_json(args.output / "report.json", report)
                process.update(status="SUCCEEDED", stage="reviewed-artifact-ready", completed=len(sources), total=len(sources))
                return 0
            except Exception as exc:
                report.update(status="BLOCKED", error=str(exc))
                atomic_json(args.output / "report.json", report)
                process.update(status="BLOCKED", error=str(exc))
                return 1


if __name__ == "__main__":
    raise SystemExit(main())
