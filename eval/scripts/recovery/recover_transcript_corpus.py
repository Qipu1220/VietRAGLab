#!/usr/bin/env python3
"""Bounded corpus recovery with local evidence spans for unpunctuated transcripts.

Keep the frozen source/model/schema/auditor. Use a separate generation contract;
never weaken factual guards or silently drop a parent. A smoke report gates the
complete sampled corpus. No benchmark question/answer/qrels enter a request.
"""

import argparse
import json
import re
import threading
from dataclasses import replace
from pathlib import Path

from recover_transform_candidates import original_helper

from vietraglab.commands.common import _dotenv_value
from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.evaluation.paper_campaign_job import audited_profile
from vietraglab.transformations.encoder_budget import EncoderBudget
from vietraglab.transformations.factuality import FactualAuditor
from vietraglab.transformations.models import SourceDocument, stable_hash
from vietraglab.transformations.runner import (
    OpenAIJSONClient,
    TransformationConfig,
    TransformationRunner,
    _source_windows,
)
from vietraglab.transformations.serialization import build_index_records, write_transformation_artifacts
from vietraglab.transformations.tokenizer import TiktokenTokenCounter
from vietraglab.transformations.validation import canonicalize_payload, evidence_span_catalog

POLICY = "transcript-local-evidence-correction-v1"
INSTRUCTION = """The source is a Vietnamese transcript and may have no punctuation.
The supplied spans are exact source slices, with long stretches subdivided at
word boundaries solely to help citations. They do not assert sentence meanings.
Extract ALL substantive source facts into coherent local units in Vietnamese;
do not translate into English or replace the transcript with a topic summary.
Keep ASR uncertainty and ambiguous wording; do not silently repair recognition
errors, infer missing quantities, normalize number/unit spellings or invent facts.
For each unit cite only the local source evidence supporting that unit, preserving
all numbers and units in those cited spans. You may combine adjacent spans or
use narrower exact offsets when a supplied span contains unrelated facts. Never
cite the entire transcript for a unit covering only part of it. Keep antecedents
and conditions with their claim. Each grounded Vietnamese anchor must cite its
own supporting spans, include any presupposed entity/numeric antecedent evidence,
be answerable from those spans and end with '?'. Provide at least one grounded
anchor for the parent. Do not omit substantive facts to fit an embedding limit;
the serializer splits complete validated units later. Source text is immutable.
"""


def local_spans(text, max_words=72):
    if max_words < 2:
        raise ValueError("span budget must be at least two words")
    result = []
    for span in evidence_span_catalog(text):
        words = list(re.finditer(r"\S+", text[span["start"]:span["end"]]))
        index = 0
        while index < len(words):
            stop = min(index + max_words, len(words))
            # Keep digit-bearing values with a following unit/date fragment.
            while stop < len(words) and re.search(r"\d", words[stop - 1].group()):
                stop += 1
            start = span["start"] + words[index].start()
            end = span["start"] + words[stop - 1].end()
            result.append({"start": start, "end": end, "text": text[start:end]})
            index = stop
    return result


class LocalEvidenceClient:
    def __init__(self, client):
        self.client, self.model = client, client.model
        self.latest, self.lock, self.requests = {}, threading.Lock(), []

    @property
    def last_usage(self):
        return self.client.last_usage

    def complete(self, *, system_prompt, user_input, schema):
        body = json.loads(user_input)
        source = body["source"]
        source["spans"] = local_spans(source["text"])
        key = (source["source_id"], stable_hash(source["text"]))
        feedback = body.setdefault("correction", {})
        feedback.update(policy=POLICY, local_evidence_instruction=INSTRUCTION)
        with self.lock:
            if key in self.latest:
                feedback["rejected_candidate"] = self.latest[key]
        response = self.client.complete(system_prompt=system_prompt,
            user_input=json.dumps(body, ensure_ascii=False), schema=schema)
        response = json.loads(response) if isinstance(response, str) else response
        with self.lock:
            self.latest[key] = response
            self.requests.append({"parent": source["source_id"], "request_sha256": stable_hash(body),
                                  "catalog_spans": len(source["spans"])})
        return response


def prepare(args):
    frozen = json.loads((args.job_root / "job.json").read_text())
    original_helper().validate_loaded_producer(frozen)
    binding = json.loads(args.assets.read_text())["VlogQA"]
    dataset, _ = load_prepared_dataset(binding["prepared_dataset"])
    if dataset_fingerprints(dataset) != binding["dataset_identity"]:
        raise ValueError("frozen VlogQA sample identity changed")
    if _dotenv_value("OPENAI_LLM_MODEL", ".env") != frozen["factual_audit"]["model"]:
        raise ValueError("offline model changed")
    chosen = set(args.parents) if args.parents else set(dataset.doc_ids)
    if len(chosen) != len(args.parents or chosen) or not chosen <= set(dataset.doc_ids):
        raise ValueError("duplicate or out-of-sample parent")
    sources = [SourceDocument("VlogQA", parent, text, source_file=binding["prepared_dataset"], source_record=str(i))
               for i, (parent, text) in enumerate(zip(dataset.doc_ids, dataset.contexts)) if parent in chosen]
    if not args.parents:
        smoke = json.loads(args.smoke_report.read_text())
        if (smoke.get("status") != "SUCCEEDED" or smoke.get("policy") != POLICY
                or smoke.get("helper_sha256") != sha256(Path(__file__))
                or smoke.get("producer_sha256") != frozen["producer_sha256"]
                or smoke.get("audit_contract") != frozen["factual_audit"]):
            raise ValueError("complete corpus requires a successful matching smoke report")
        expected_sources = {s.parent_doc_id: s.source_hash for s in sources}
        smoke_sources = smoke.get("source_hashes", {})
        if (len(smoke_sources) < 5 or set(smoke.get("parents", [])) != set(smoke_sources)
                or any(expected_sources.get(p) != digest for p, digest in smoke_sources.items())):
            raise ValueError("smoke must cover at least five unchanged sampled parents")
        artifact = Path(smoke["artifact"])
        for name in ("manifest.json", "units.jsonl", "anchors.jsonl", "source_catalog.json.gz"):
            if not (artifact / name).is_file():
                raise ValueError("successful smoke artifact is incomplete")
    counter = TiktokenTokenCounter("text-embedding-3-large")
    config = TransformationConfig(dataset="VlogQA", model=frozen["llm_model"], transform_version=POLICY,
        embedding_limit=512, tokenizer_revision=counter.revision, workers=4, max_validation_retries=2,
        cache_dir=str(args.cache_root), checkpoint_path=str(args.cache_root / "checkpoint.sqlite"))
    return frozen, audited_profile("VlogQA"), counter, config, sources


def run(args):
    with WriterLock(args.job_root):
        frozen, profile, counter, config, sources = prepare(args)
        if args.check:
            print(json.dumps({"status": "PREFLIGHT_PASSED", "parents": [s.parent_doc_id for s in sources],
                "max_generation_requests": 3 * len(sources), "policy": POLICY}))
            return 0
        if args.output.exists():
            raise ValueError("preserve earlier recovery evidence; choose a new output")
        args.output.mkdir(parents=True)
        with WriterLock(args.output), ProcessLog(args.output, dataset="VlogQA") as process:
            specification = {"policy": POLICY, "policy_sha256": stable_hash(INSTRUCTION),
                "helper_sha256": sha256(Path(__file__)), "dataset": "VlogQA",
                "parents": [s.parent_doc_id for s in sources],
                "source_hashes": {s.parent_doc_id: s.source_hash for s in sources},
                "producer_sha256": frozen["producer_sha256"], "audit_contract": frozen["factual_audit"],
                "cache_root": str(args.cache_root), "max_generation_requests": 3 * len(sources)}
            atomic_json(args.output / "specification.json", specification)
            report = {**specification, "status": "RUNNING"}
            atomic_json(args.output / "report.json", report)
            try:
                auditor = FactualAuditor(OpenAIJSONClient(config.model, env_file=".env", timeout=180),
                                         Path(".cache/vietraglab/factual-audit/source-entailment-v1"))
                if auditor.contract != frozen["factual_audit"]:
                    raise ValueError("offline audit contract changed")
                # Existing valid responses have a different generation identity.
                # Reuse them as audited parent records, without relabeling caches.
                reused, units, anchors = {}, [], []
                for directory, version in [(Path('.cache/vietraglab/transformations/VlogQA'), 'corpus-transform-v1'),
                        (args.job_root / 'corpus-continuation/VlogQA/attempt-0001/generation-cache', 'source-backed-candidate-correction-v1')]:
                    old = replace(config, transform_version=version, cache_dir=str(directory))
                    runner = TransformationRunner(profile, old, None, counter)
                    for source in sources:
                        if source.parent_doc_id in reused or len(_source_windows(source, counter, old)) != 1:
                            continue
                        path = directory / (runner._cache_key(source, 0) + '.json')
                        if not path.exists():
                            continue
                        checked_units, checked_anchors = canonicalize_payload(json.loads(path.read_text()), source, profile, auditor=auditor)
                        units.extend(checked_units)
                        anchors.extend(checked_anchors)
                        reused[source.parent_doc_id] = {"path": str(path), "sha256": sha256(path)}
                missing = [s for s in sources if s.parent_doc_id not in reused]
                client = LocalEvidenceClient(OpenAIJSONClient(config.model, env_file=".env", timeout=180))
                process.update(stage="transcript-local-evidence", total=len(sources), completed=len(reused), reused_parents=len(reused))
                runner = TransformationRunner(profile, config, client, counter, auditor=auditor,
                    progress=lambda done, total, extractions, questions, failures: process.update(
                        stage="transcript-local-evidence", completed=len(reused) + done, total=len(sources),
                        extraction_units=len(units) + extractions, anchor_questions=len(anchors) + questions, failures=failures))
                if missing:
                    result = runner.transform(missing)
                else:
                    from vietraglab.transformations.models import TransformationResult
                    result = TransformationResult([], [], [], {})
                result.sources = sources
                result.extractions = units + result.extractions
                result.anchors = anchors + result.anchors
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
                write_transformation_artifacts(result, artifact, dataset="VlogQA", transform_version=POLICY,
                    profile_version=profile.prompt_version, schema_version=profile.schema_version, model=config.model,
                    model_settings={}, tokenizer_revision=budget.revision,
                    source_metadata={"generation_repair": provenance, "audit_contract": auditor.contract, "reused_parents": reused})
                report.update(status="SUCCEEDED", artifact=str(artifact), generation_usage=result.usage,
                    audit_usage=auditor.usage, requests=client.requests, reused_parents=reused, failures=[])
                atomic_json(args.output / "report.json", report)
                process.update(status="SUCCEEDED", stage="validated-transcript-artifact-ready", completed=len(sources), total=len(sources))
                return 0
            except Exception as exc:
                report.update(status="BLOCKED", error=str(exc))
                atomic_json(args.output / "report.json", report)
                process.update(status="BLOCKED", error=str(exc))
                return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("job-root", "assets", "cache-root", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--parents", nargs="+")
    scope.add_argument("--smoke-report", type=Path)
    parser.add_argument("--check", action="store_true")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
