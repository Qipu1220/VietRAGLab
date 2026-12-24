#!/usr/bin/env python3
"""Bounded source-only candidate correction under a separate cache/provenance identity."""

import argparse
import importlib.util
import json
import threading
from dataclasses import replace
from pathlib import Path

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.transformations.encoder_budget import EncoderBudget
from vietraglab.transformations.factuality import FactualAuditor
from vietraglab.transformations.models import stable_hash
from vietraglab.transformations.runner import OpenAIJSONClient, TransformationRunner
from vietraglab.transformations.serialization import build_index_records, write_transformation_artifacts

POLICY = "source-backed-candidate-correction-v1"
CORRECTION = """Repair the rejected candidate against the immutable source; do not
answer benchmark questions or invent facts. Keep every supported substantive fact,
degree/modality qualifier, condition and exception. Each anchor's own evidence
must include the antecedents, actor names, numbers and conditions its question
presupposes, even if those spans already occur in extraction/context evidence.
Use additional exact source spans when necessary. Do not ask for unspecified
durations, feature details or causes absent from the source. Return a complete
replacement in the existing schema, not a patch or a raw-corpus fallback.
"""


def original_helper():
    path = Path(__file__).with_name("recover_transform_parents.py")
    spec = importlib.util.spec_from_file_location("original_targeted_recovery", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def latest_candidates(config, profile, counter, sources):
    runner = TransformationRunner(profile, config, None, counter)
    directory = Path(config.cache_dir) / "rejected"
    selected = {}
    for source in sources:
        key = runner._cache_key(source, 0)
        paths = list(directory.glob(f"{key}-attempt-*.json"))
        if not paths:
            raise ValueError(f"missing rejected candidate for {source.parent_doc_id}")
        path = max(paths, key=lambda p: p.stat().st_mtime_ns)
        value = json.loads(path.read_text())
        if value.get("response", {}).get("source_id") != source.parent_doc_id:
            raise ValueError("rejected candidate source identity differs")
        selected[source.parent_doc_id] = {"candidate": value["response"],
            "error": value["validation_error"], "path": str(path), "sha256": sha256(path)}
    return selected


class CandidateCorrectionClient:
    def __init__(self, client, candidates):
        self.client, self.model = client, client.model
        self.candidates = candidates
        self.latest = {p: v["candidate"] for p, v in candidates.items()}
        self.lock = threading.Lock()
        self.requests = []

    @property
    def last_usage(self):
        return self.client.last_usage

    def complete(self, *, system_prompt, user_input, schema):
        body = json.loads(user_input)
        parent = body["source"]["source_id"]
        with self.lock:
            candidate = self.latest[parent]
        correction = body.setdefault("correction", {})
        correction.setdefault("validation_error", self.candidates[parent]["error"])
        correction.update(policy=POLICY, instruction=CORRECTION, rejected_candidate=candidate)
        value = self.client.complete(system_prompt=system_prompt,
            user_input=json.dumps(body, ensure_ascii=False), schema=schema)
        parsed = json.loads(value) if isinstance(value, str) else value
        with self.lock:
            self.requests.append({"parent": parent, "request_sha256": stable_hash(body),
                                  "candidate_sha256": stable_hash(candidate)})
            if isinstance(parsed, dict):
                self.latest[parent] = parsed
        return parsed


def run(args):
    with WriterLock(args.job_root):
        frozen, config, profile, counter, sources = original_helper().prepare(args)
        candidates = latest_candidates(config, profile, counter, sources)
        specification = {"policy": POLICY, "policy_sha256": stable_hash(CORRECTION),
            "helper_sha256": sha256(Path(__file__)), "dataset": args.dataset,
            "parents": list(candidates), "model": config.model,
            "source_hashes": {s.parent_doc_id: s.source_hash for s in sources},
            "rejected_candidates": {p: {k: v for k, v in r.items() if k != "candidate"} for p, r in candidates.items()},
            "audit_contract": frozen["factual_audit"], "producer_sha256": frozen["producer_sha256"]}
        if args.check:
            print(json.dumps({**specification, "max_generation_requests": 3 * len(sources)}, indent=2))
            return 0
        if args.output.exists():
            raise ValueError("preserve prior candidate-repair evidence; choose a new output root")
        args.output.mkdir(parents=True)
        atomic_json(args.output / "specification.json", specification)
        with ProcessLog(args.output, dataset=args.dataset, parents=list(candidates)) as process:
            report = {**specification, "status": "RUNNING", "scope": "targeted corpus correction; not retrieval completion"}
            atomic_json(args.output / "report.json", report)
            try:
                auditor = FactualAuditor(OpenAIJSONClient(config.model, env_file=".env", timeout=180),
                                         Path(".cache/vietraglab/factual-audit/source-entailment-v1"))
                if auditor.contract != frozen["factual_audit"]:
                    raise ValueError("offline audit contract changed")
                client = CandidateCorrectionClient(OpenAIJSONClient(config.model, env_file=".env", timeout=180), candidates)
                changed = replace(config, transform_version=POLICY,
                    cache_dir=str(args.output / "generation-cache"), checkpoint_path=str(args.output / "checkpoint.sqlite"))
                runner = TransformationRunner(profile, changed, client, counter, auditor=auditor,
                    progress=lambda done, total, units, anchors, failures: process.update(
                        stage="source-backed-candidate-correction", completed=done, total=total,
                        extraction_units=units, anchor_questions=anchors, failures=failures))
                result = runner.transform(sources)
                provenance = {"policy": POLICY, "specification_path": str(args.output / "specification.json"),
                              "specification_sha256": sha256(args.output / "specification.json")}
                result.extractions = [replace(u, metadata={**u.metadata, "generation_repair": provenance}) for u in result.extractions]
                budget = EncoderBudget()
                result.manifest.update(encoder_budget=budget.contract, tokenizer_revision=budget.revision)
                build_index_records(result, arm="extraction-anchors", counter=budget)
                for model in ("e5", "openai", "aiteamvn", "jina"):
                    for arm in ("extraction", "anchors"):
                        budget.validate(result.records[arm], model)
                artifact = args.output / "transform"
                write_transformation_artifacts(result, artifact, dataset=args.dataset, transform_version=POLICY,
                    profile_version=profile.prompt_version, schema_version=profile.schema_version,
                    model=config.model, model_settings={}, tokenizer_revision=budget.revision,
                    source_metadata={"generation_repair": provenance, "audit_contract": auditor.contract})
                report.update(status="SUCCEEDED", artifact=str(artifact), generation_usage=result.usage,
                              audit_usage=auditor.usage, correction_requests=client.requests, failures=[])
                atomic_json(args.output / "report.json", report)
                process.update(status="SUCCEEDED", stage="validated-candidate-correction-artifact-ready")
                print("CANDIDATE_CORRECTION_SUCCEEDED", flush=True)
                return 0
            except Exception as exc:
                report.update(status="BLOCKED", error=str(exc))
                atomic_json(args.output / "report.json", report)
                process.update(status="BLOCKED", error=str(exc))
                return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--parents", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    args.list_failed = False
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
