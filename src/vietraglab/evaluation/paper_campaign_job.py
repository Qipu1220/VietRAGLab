"""Resumable asset preparation and detached paper-subset quality execution.

This producer never substitutes historical full-corpus assets for sampled ones.
Its heartbeat is separate from the frozen campaign's query-level process log.
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import resource
import signal
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from ..commands.common import _dotenv_value
from ..data import dataset_fingerprints, load_prepared_dataset
from ..query_formula.reformulation import (
    BATCH_INSTRUCTIONS,
    BATCH_PROMPT_VERSION,
    OpenAIQueryReformulator,
    load_reformulations,
    reformulate_query_batches,
)
from ..retrieval.openai import token_count
from ..retrieval.presets import resolve_embedding_contract
from ..retrieval.store import _cache_key, encode_texts
from ..transformations.encoder_budget import EncoderBudget
from ..transformations.factuality import VALIDATION_VERSION, FactualAuditor
from ..transformations.models import (
    ExtractionUnit,
    GroundedAnchor,
    SourceDocument,
    SourceReference,
    TransformationResult,
    stable_hash,
)
from ..transformations.profiles import get_profile
from ..transformations.retrieval import TransformationIndex, save_transformation_index
from ..transformations.runner import OpenAIJSONClient, TransformationConfig, TransformationRunner
from ..transformations.serialization import build_index_records, build_raw_records, write_transformation_artifacts
from ..transformations.tokenizer import TiktokenTokenCounter
from ..transformations.validation import canonicalize_payload
from .campaign_progress import ProcessLog, WriterLock, atomic_json, process_status
from .experiment_campaign import implementation, read_manifest, run_campaign
from .experiment_matrix import DATASETS, MODELS
from .experiment_search import MODEL_IDS, FrozenSearch, sha256


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical_threadpools(pools):
    """Library enumeration order can vary across otherwise identical processes."""
    return sorted(pools, key=lambda pool: tuple(pool.get(key) or "" for key in
                  ("filepath", "internal_api", "prefix")))


def audited_profile(dataset):
    profile = get_profile("UIT-ViQuAD2" if dataset == "UIT-ViQuAD" else dataset)
    rules = {**profile.validation_rules, "require_parent_anchor": True}
    if dataset == "VlogQA":
        from ..transformations.factuality import PARENT_NUMERIC_POLICY
        rules["numeric_coverage_policy"] = PARENT_NUMERIC_POLICY
    return replace(profile, validation_rules=rules)


def canonical_payload(source, units, anchors):
    def refs(values):
        return [{"field": r.field, "start": r.start_char, "end": r.end_char} for r in values]
    result = []
    for unit in units:
        context_refs = [SourceReference(**r) for r in unit.metadata.get("context_refs", [])]
        for ref in (*unit.source_refs, *context_refs):
            ref.validate(source)
        questions = []
        for anchor in anchors:
            if anchor.retrieval_unit_id != unit.retrieval_unit_id:
                continue
            for ref in anchor.source_refs:
                ref.validate(source)
            questions.append({"text": anchor.text, "evidence": refs(anchor.source_refs)})
        result.append({"text": unit.text, "context": unit.context, "evidence": refs(unit.source_refs),
                       "context_evidence": refs(context_refs), "anchors": questions})
    if {a.retrieval_unit_id for a in anchors} - {u.retrieval_unit_id for u in units}:
        raise ValueError("anchor refers to a missing extraction unit")
    return {"source_id": source.parent_doc_id, "units": result}


def encode_configuration(texts, contract, role, cpu_attention=None):
    settings = contract.for_role(role)
    return _cache_key(texts, backend=contract.backend, model_name=contract.model_id,
        prefix=settings["prefix"], dimension=contract.dimension,
        max_input_tokens=contract.max_length or 8192, long_input_strategy=contract.long_input_strategy,
        revision=contract.revision, code_revision=contract.code_revision,
        code_repository=contract.code_repository, role=role, task=settings["task"],
        prompt_name=settings["prompt_name"], max_length=contract.max_length,
        trust_remote_code=contract.trust_remote_code, cpu_attention_backend=cpu_attention)[1]


def matching_configuration(left, right):
    """Only text ordering may differ; every encoding option must match."""
    ignored = {"text_sha256"}
    # This batch-wide flag changes only oversized OpenAI inputs. rows()
    # separately validates it for each oversized row before reuse.
    if left.get("backend") == right.get("backend") == "openai":
        if left.get("truncation_revision") not in {None, "utf8-prefix-v2"} or right.get("truncation_revision") not in {None, "utf8-prefix-v2"}:
            return False
        ignored.add("truncation_revision")
    return {k: v for k, v in left.items() if k not in ignored} == {
        k: v for k, v in right.items() if k not in ignored}


class EmbeddingReuse:
    def __init__(self, cache_dir):
        self.cache_dir = Path(cache_dir)
        self.catalog = []
        for path in sorted(self.cache_dir.glob("*.json")):
            value = json.loads(path.read_text())
            config = value.get("configuration", {})
            if config.get("role") in {"query", "document"} and path.with_suffix(".npy").exists():
                self.catalog.append((path, config))

    def rows(self, texts, configuration):
        required = {h: [] for h in configuration["text_sha256"]}
        for i, value in enumerate(configuration["text_sha256"]):
            required[value].append(i)
        found = {}
        for path, config in self.catalog:
            if not matching_configuration(config, configuration):
                continue
            relevant = [(j, h) for j, h in enumerate(config["text_sha256"]) if h in required]
            if not relevant:
                continue
            vectors = np.load(path.with_suffix(".npy"), mmap_mode="r", allow_pickle=False)
            if vectors.ndim != 2 or len(vectors) != len(config["text_sha256"]):
                raise ValueError(f"corrupt reusable embedding cache: {path}")
            for j, h in relevant:
                i = required[h][0]
                if configuration.get("backend") == "openai" and configuration.get("long_input_strategy") == "right_truncate":
                    oversized = token_count(configuration["prefix"] + texts[i], configuration["model"]) > configuration["max_input_tokens"]
                    if oversized and config.get("truncation_revision") != configuration.get("truncation_revision"):
                        continue
                vector = np.asarray(vectors[j], dtype=np.float32)
                if not np.isfinite(vector).all() or not np.isclose(np.linalg.norm(vector), 1, atol=1e-4):
                    raise ValueError(f"invalid reusable embedding row: {path}")
                for i in required[h]:
                    found.setdefault(i, (vector.copy(), str(path)))
        return found


class Heartbeat:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.state = {"status": "RUNNING", "pid": os.getpid(), "started_at": now(),
            "stage": "preflight", "classification": "SAMPLED_RETRIEVAL_ONLY",
            "measurement_kind": "cached-score-fusion", "full_campaign_eta": None,
            "eta_note": "Full ETA awaits measured encoding/transformation and method throughput; quality-fusion time is not retrieval latency."}
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def update(self, **fields):
        with self.lock:
            self.state.update(fields)
            self.write()

    def write(self):
        if self.state.get("stage") in {"quality-campaign", "search-campaign"}:
            campaign = Path(self.state["active_campaign"])
            child = campaign / "process.json"
            if child.exists():
                value = json.loads(child.read_text())
                self.state.update(dataset=value.get("dataset"), method=value.get("method"),
                    campaign_stage=value.get("stage"), query_completed=value.get("completed_samples"),
                    query_total=value.get("total_samples"))
            log = campaign / "execution.log.jsonl"
            if log.exists():
                finished = {}
                for line in log.read_text().splitlines():
                    event = json.loads(line)
                    if event.get("event") in {"method-succeeded", "method-reused"}:
                        finished[event["dataset"], event["method"]] = event
                self.state["completed"] = len(finished)
                durations = []
                for event in list(finished.values())[-20:]:
                    if event.get("event") != "method-succeeded":
                        continue
                    status = Path(event["attempt"]) / "execution.status.json"
                    if status.exists():
                        value = json.loads(status.read_text()).get("attempt_wall_seconds")
                        if value:
                            durations.append(value)
                if durations:
                    remaining = (4231 - len(finished)) * sum(durations) / len(durations)
                    self.state["stage_eta"] = (datetime.now(timezone.utc) + timedelta(seconds=remaining)).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat()
                    self.state["stage_eta_note"] = "Rough extrapolation from recent method attempts; heavier combinations can change this estimate."
        self.state["updated_at"] = now()
        self.state["peak_process_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        atomic_json(self.root / "process.json", self.state)
        local = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m-%d %H:%M:%S UTC+07")
        content = "# Paper subset background job\n\n" + "\n".join([
            f"Updated: {local}", f"Status: **{self.state['status']}**",
            f"Stage: `{self.state.get('stage')}`", f"Dataset: `{self.state.get('dataset', '')}`",
            f"Branch: `{self.state.get('branch', '')}`",
            f"Method: `{self.state.get('method', '')}`",
            f"Query progress: {self.state.get('query_completed', 0)}/{self.state.get('query_total', 'unknown')}",
            f"Progress: {self.state.get('completed', 0)}/{self.state.get('total', 'unknown')}",
            f"Stage ETA: {self.state.get('stage_eta') or 'calibrating / unavailable'}",
            f"Campaign ETA: {self.state.get('full_campaign_eta') or 'not yet reliable'}",
            f"Error: {self.state.get('error') or 'none'}",
            "", "This job prepares sampled assets and runs the complete quality matrix.",
            "Online retrieval request timing remains pending; cached quality does not measure it.",
            "Inspect pipeline.log and execution.log.jsonl; campaign has its own process.json.",
        ]) + "\n"
        temporary = self.root / f"STATUS.md.{os.getpid()}.tmp"
        temporary.write_text(content)
        temporary.replace(self.root / "STATUS.md")

    def loop(self):
        while not self.stop.wait(5):
            with self.lock:
                self.write()

    def __enter__(self):
        self.update()
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()


class Job:
    def __init__(self, campaign, bindings, root, batch_size=64, search_campaign=None):
        self.campaign, self.root = Path(campaign), Path(root)
        self.bindings = bindings
        self.batch_size = batch_size
        self.search_campaign = Path(search_campaign) if search_campaign else None
        self.model = _dotenv_value("OPENAI_LLM_MODEL", ".env")
        self.cache_dir = Path(".cache/vietraglab/embeddings")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.reuse = EmbeddingReuse(self.cache_dir)
        self.ledger = self.root / "preparation.jsonl"
        self.budget = EncoderBudget()
        self.auditor = FactualAuditor(OpenAIJSONClient(self.model, env_file=".env", timeout=180),
                                     Path(".cache/vietraglab/factual-audit") / "source-entailment-v1")
        # Discovery supplies reuse candidates only; experiment scope is explicit.
        self.transform_candidates = []
        self.rewrite_candidates = {}
        for path in sorted(Path("eval/outputs").rglob("units.jsonl")):
            manifest = path.parent / "manifest.json"
            if not manifest.exists():
                continue
            metadata = json.loads(manifest.read_text())
            if metadata.get("dataset") in DATASETS and not metadata.get("failures"):
                self.transform_candidates.append((path.parent, metadata))
        for path in sorted(Path("eval/outputs").rglob("query_reformulations.json")):
            payload = json.loads(path.read_text())
            meta = payload.get("metadata", {})
            if meta.get("model") != self.model or meta.get("prompt_version") != BATCH_PROMPT_VERSION:
                continue
            records = payload.get("queries", [])
            if not records:
                continue
            try:
                load_reformulations(str(path), [r["original_query"] for r in records],
                    [r["qid"] for r in records], dataset_identity=meta.get("dataset_identity"), expected_model=self.model)
            except ValueError:
                continue
            source_digest = sha256(path)
            for record in records:
                self.rewrite_candidates.setdefault(" ".join(record["original_query"].split()),
                    (record["vietnamese_query"], str(path), source_digest))

    def record(self, **value):
        with self.ledger.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"at": now(), **value}) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def encode(self, texts, contract, role, branch):
        cpu_attention = "torch-sdpa-v1" if contract.preset == "jina" else None
        configuration = encode_configuration(texts, contract, role, cpu_attention)
        found = self.reuse.rows(texts, configuration)
        results = {i: value[0] for i, value in found.items()}
        missing = [i for i in range(len(texts)) if i not in results]
        if missing and contract.backend == "sentence-transformers":
            from huggingface_hub import snapshot_download
            from huggingface_hub.errors import LocalEntryNotFoundError
            try:
                snapshot_download(contract.model_id, revision=contract.revision, local_files_only=True)
            except LocalEntryNotFoundError:
                self.heartbeat.update(stage="model-download", branch=contract.model_id, completed=0, total=None, stage_eta=None)
                env = dict(os.environ, HF_HUB_OFFLINE="0", TRANSFORMERS_OFFLINE="0")
                token = _dotenv_value("HF_TOKEN", ".env")
                if token:
                    env["HF_TOKEN"] = token
                download = subprocess.run([sys.executable, "-c",
                    "from huggingface_hub import snapshot_download; import sys; snapshot_download(sys.argv[1], revision=sys.argv[2] or None)",
                    contract.model_id, contract.revision or ""], env=env, capture_output=True, text=True)
                if download.returncode:
                    detail = re.sub(r"(?:hf_|sk-)[A-Za-z0-9_.*-]+", "[redacted]", download.stderr[-2000:])
                    raise ValueError(f"model download failed for {contract.model_id}: {detail}")
        started = time.perf_counter()
        encoded = 0
        self.heartbeat.update(stage="embedding", branch=branch, completed=len(found), total=len(texts),
                              stage_eta=None, reused_rows=len(found))
        for offset in range(0, len(missing), self.batch_size):
            positions = missing[offset:offset + self.batch_size]
            telemetry = {}
            vectors = encode_texts([texts[i] for i in positions], model_name=contract.model_id,
                backend=contract.backend, contract=contract, role=role, batch_size=8,
                device="cpu", cache_dir=str(self.cache_dir), env_file=".env",
                telemetry=telemetry, cpu_attention_backend=cpu_attention)
            for i, vector in zip(positions, vectors):
                results[i] = vector
            encoded += len(positions)
            elapsed = time.perf_counter() - started
            remaining = (len(missing) - encoded) * elapsed / encoded
            eta = (datetime.now(timezone.utc) + timedelta(seconds=remaining)).astimezone(
                ZoneInfo("Asia/Ho_Chi_Minh")).isoformat()
            self.heartbeat.update(completed=len(results), stage_eta=eta,
                encoding_rows_per_second=encoded / elapsed, branch_elapsed_seconds=elapsed)
            self.record(stage="embedding-batch", branch=branch, rows=len(positions),
                        elapsed_seconds=elapsed, telemetry=telemetry)
        matrix = np.stack([results[i] for i in range(len(texts))]).astype(np.float32)
        self.record(stage="embedding-complete", branch=branch, rows=len(texts),
                    reused_rows=len(found), elapsed_seconds=time.perf_counter() - started)
        # Include newly written chunks in the next branch's row-reuse catalog.
        self.reuse = EmbeddingReuse(self.cache_dir)
        return matrix, configuration

    def make_index(self, dataset, model, arm, sources, records, base):
        destination = Path(self.bindings[dataset]["indexes"][model][arm])
        token_validation = self.budget.validate(records, model) if arm != "raw" else None
        if (destination / "manifest.json").exists():
            FrozenSearch(self.bindings[dataset]).index(model, arm)
            return
        if destination.exists() and any(destination.iterdir()):
            raise ValueError(f"incomplete index evidence preserved; inspect before rebuilding: {destination}")
        strategy = "error" if arm != "raw" else "right_truncate"
        if token_validation is not None:
            base = {**base, "token_budget_validation": token_validation}
        contract = resolve_embedding_contract(preset=model, long_input_strategy=strategy) if model in MODELS else (
            resolve_embedding_contract(model_id=MODEL_IDS[model], long_input_strategy="right_truncate"))
        if not records and self.bindings[dataset].get("corpus_output_policy"):
            dimension = json.loads((Path(self.bindings[dataset]["indexes"][model]["raw"]) / "manifest.json").read_text())["dimension"]
            vectors = np.empty((0, dimension), dtype=np.float32)
            config = encode_configuration([], contract, "document")
        else:
            vectors, config = self.encode([r.embedding_text for r in records], contract, "document", f"{model}/{arm}")
        if arm != "raw":
            asset_root = Path(self.bindings[dataset]["prepared_dataset"]).parent / "assets"
            validation_name = "model-output-validation.json" if self.bindings[dataset].get("corpus_output_policy") else "factual-audit.json"
            audit_path = Path(self.bindings[dataset].get("transformation_directory", asset_root / "transform-audited-v2")) / validation_name
            base = {**base, "factual_audit_path": str(audit_path), "factual_audit_sha256": sha256(audit_path)}
        index = TransformationIndex(tuple(records), vectors, {s.parent_doc_id: s for s in sources}, {
            **base, "dataset": dataset, "arm": arm, "embedding_contract": contract.to_dict(),
            "model_name": contract.model_id, "dense_backend": contract.backend,
            "dimension": int(vectors.shape[1]), "query_prefix": contract.query_prefix,
            "embedding_prefix": contract.document_prefix, "normalization": "none",
            "producer": "paper_campaign_job", "document_encoding_configuration": config,
            "created_at": now()})
        # Install only a fully validated directory, retaining an interrupted stage.
        staging = destination.with_name(destination.name + ".staging")
        if staging.exists():
            raise ValueError(f"incomplete staging index preserved: {staging}")
        save_transformation_index(index, staging)
        staging.rename(destination)

    def query_cache(self, dataset, model, mode, questions):
        entry = self.bindings[dataset]["query_vectors"][mode][model]
        search = FrozenSearch(self.bindings[dataset])
        index = search.index(model, "raw")
        contract = resolve_embedding_contract(preset=model, long_input_strategy="right_truncate") if model in MODELS else (
            resolve_embedding_contract(model_id=MODEL_IDS[model], long_input_strategy="right_truncate"))
        if all(Path(p).exists() for p in entry.values()):
            search.query_vectors(model, mode, contract.to_dict(), index[0].shape[1])
            return
        vectors, config = self.encode(questions, contract, "query", f"{model}/query-{mode}")
        path = Path(entry["vectors"])
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            if not np.array_equal(np.load(path, allow_pickle=False), vectors):
                raise ValueError("partial query-vector evidence differs; preserve for inspection")
        else:
            temporary = path.with_name(path.name + ".tmp")
            with temporary.open("wb") as stream:
                np.save(stream, vectors)
            temporary.replace(path)
        atomic_json(Path(entry["metadata"]), {"configuration": config, "shape": list(vectors.shape),
            "vectors_sha256": sha256(path), "producer": "paper_campaign_job"})
        search.query_vectors(model, mode, contract.to_dict(), index[0].shape[1])

    def transform(self, dataset, sources, asset_root):
        asset_root.mkdir(parents=True, exist_ok=True)
        directory = Path(self.bindings[dataset].get("transformation_directory", asset_root / "transform-audited-v2"))
        if (directory / "manifest.json").exists():
            from ..commands.transformation import _read_transformation_records
            records, old_sources, metadata = _read_transformation_records(directory, "extraction")
            if metadata.get("failures") or {s.parent_doc_id: s.text for s in sources} != {
                    p: s.text for p, s in old_sources.items()}:
                raise ValueError("existing sampled transformation differs or has failed parents")
            audit = json.loads((directory / "factual-audit.json").read_text())
            if audit["contract"] != self.auditor.contract or audit["parents"] != len(sources):
                raise ValueError("existing transformation lacks the current complete factual audit")
            if metadata.get("tokenizer_revision") != self.budget.revision:
                raise ValueError("existing transformation encoder budget differs")
            units = []
            anchors = []
            for name, cls, target in [("units.jsonl", ExtractionUnit, units), ("anchors.jsonl", GroundedAnchor, anchors)]:
                for line in (directory / name).read_text().splitlines():
                    value = json.loads(line)
                    value["source_refs"] = tuple(SourceReference(**r) for r in value["source_refs"])
                    target.append(cls(**value))
            for source in sources:
                us = [u for u in units if u.parent_doc_id == source.parent_doc_id]
                qs = [a for a in anchors if a.parent_doc_id == source.parent_doc_id]
                payload = canonical_payload(source, us, qs)
                identity = audit["identities"].get(source.parent_doc_id, {})
                if identity.get("source_hash") != source.source_hash or identity.get("payload_hash") != stable_hash(payload):
                    raise ValueError("saved transformed units differ from factual-audit evidence")
                canonicalize_payload(payload, source, profile=audited_profile(dataset), auditor=self.auditor)
                if not us or not qs:
                    raise ValueError("saved transformation has missing parent representation")
            result = TransformationResult(sources, units, anchors, {}, manifest=metadata["serialization_identity"])
            expected = build_index_records(result, arm="extraction-anchors", counter=self.budget)
            for arm in ("extraction", "anchors"):
                from ..commands.transformation import _read_transformation_records
                saved, _, _ = _read_transformation_records(directory, arm)
                if [r.to_dict() for r in saved] != [r.to_dict() for r in expected[arm]]:
                    raise ValueError("saved transformed serialization differs from canonical lossless records")
            return directory
        profile = audited_profile(dataset)
        counter = TiktokenTokenCounter("text-embedding-3-large")
        source_map = {s.parent_doc_id: s for s in sources}
        units, anchors, reused = {}, {}, {}
        for path, meta in self.transform_candidates:
            if meta.get("dataset") != dataset or meta.get("model") != self.model or (
                    meta.get("prompt_version"), meta.get("schema_version")) != (profile.prompt_version, profile.schema_version):
                continue
            with gzip.open(path / "source_catalog.json.gz", "rt") as stream:
                old = {s["parent_doc_id"]: SourceDocument(**s) for s in json.load(stream)}
            match = {p for p, s in old.items() if p in source_map and s.to_dict() == source_map[p].to_dict()}
            # Source file/row provenance changes across samples, but text and
            # all LLM-visible fields must match before evidence can be reused.
            match |= {p for p, s in old.items() if p in source_map and
                (s.dataset, s.text, s.title, dict(s.metadata), s.source_hash) ==
                (source_map[p].dataset, source_map[p].text, source_map[p].title,
                 dict(source_map[p].metadata), source_map[p].source_hash)}
            for name, cls, destination in [("units.jsonl", ExtractionUnit, units), ("anchors.jsonl", GroundedAnchor, anchors)]:
                for line in (path / name).read_text().splitlines():
                    value = json.loads(line)
                    parent = value["parent_doc_id"]
                    if parent not in match or parent in reused:
                        continue
                    value["source_refs"] = tuple(SourceReference(**v) for v in value["source_refs"])
                    for ref in value["source_refs"]:
                        ref.validate(source_map[parent])
                    destination.setdefault(parent, []).append(cls(**value))
            for parent in match:
                if units.get(parent):
                    self.heartbeat.update(stage="historical-transform-audit", branch="extraction+anchors",
                        parent=parent, completed=len(reused), total=len(sources), stage_eta=None)
                    try:
                        payload = canonical_payload(source_map[parent], units[parent], anchors.get(parent, []))
                        checked_units, checked_anchors = canonicalize_payload(payload, source_map[parent], profile, auditor=self.auditor)
                        self.auditor.validate(source_map[parent], payload)
                    except (TypeError, ValueError) as exc:
                        self.record(stage="historical-transform-rejected", dataset=dataset, parent=parent, reason=str(exc), source=str(path))
                        units.pop(parent, None)
                        anchors.pop(parent, None)
                    else:
                        units[parent], anchors[parent] = checked_units, checked_anchors
                        reused[parent] = str(path)
        missing = [s for s in sources if s.parent_doc_id not in reused]
        self.heartbeat.update(stage="grounded-transformation", branch="extraction+anchors",
                              completed=len(reused), total=len(sources), stage_eta=None)
        self.record(stage="transform-reuse", dataset=dataset, reused_parents=reused, missing_parents=len(missing))
        if missing:
            config = TransformationConfig(dataset=profile.name, model=self.model, embedding_limit=512,
                transform_version="corpus-transform-parent-coverage-v1" if dataset == "VlogQA" else "corpus-transform-v1",
                checkpoint_path=str(asset_root / "checkpoints/transform.sqlite"),
                cache_dir=str(Path(".cache/vietraglab/transformations") / dataset),
                tokenizer_revision=counter.revision, workers=4, max_validation_retries=2)
            def progress(done, total, extractions, questions, failures):
                self.heartbeat.update(stage="grounded-transformation", branch="extraction+anchors",
                    completed=len(reused) + done, total=len(sources), stage_eta=None,
                    extraction_units=extractions, anchor_questions=questions, failures=failures)
            result = TransformationRunner(profile, config, OpenAIJSONClient(self.model, env_file=".env"), counter,
                                          auditor=self.auditor, progress=progress).transform(missing)
            if result.failures:
                raise ValueError(f"grounded transformation failed for {len(result.failures)} parents")
        else:
            result = TransformationResult([], [], [], {})
        result.sources = sources
        result.extractions = [u for s in sources for u in units.get(s.parent_doc_id, [])] + result.extractions
        result.anchors = [a for s in sources for a in anchors.get(s.parent_doc_id, [])] + result.anchors
        result.manifest.update(embedding_limit=512, embedding_prefix="", query_prefix="",
            embedding_tokenizer_model="text-embedding-3-large", llm_tokenizer_model=self.model,
            llm_tokenizer_revision="unspecified", llm_context_limit=32000, normalization="none")
        audited = {}
        for source in sources:
            source_units = [u for u in result.extractions if u.parent_doc_id == source.parent_doc_id]
            source_anchors = [a for a in result.anchors if a.parent_doc_id == source.parent_doc_id]
            if not source_units or not source_anchors:
                raise ValueError(f"missing required transformed representation for parent {source.parent_doc_id}; no raw fallback")
            payload = canonical_payload(source, source_units, source_anchors)
            canonicalize_payload(payload, source, profile, auditor=self.auditor)
            audited[source.parent_doc_id] = self.auditor.validate(source, payload)
        result.manifest.update(factual_validation_version=VALIDATION_VERSION,
            encoder_budget=self.budget.contract, tokenizer_revision=self.budget.revision)
        if dataset == "VlogQA":
            result.manifest["numeric_coverage_policy"] = profile.validation_rules["numeric_coverage_policy"]
        build_index_records(result, arm="extraction-anchors", counter=self.budget)
        for model in MODELS:
            for arm in ("extraction", "anchors"):
                self.budget.validate(result.records[arm], model)
        staging = Path(tempfile.mkdtemp(prefix=directory.name + ".staging-", dir=asset_root))
        write_transformation_artifacts(result, staging, dataset=dataset,
            transform_version="paper-sample-grounded-audited-v2", profile_version=profile.prompt_version,
            schema_version=profile.schema_version, model=self.model, model_settings={},
            tokenizer_revision=self.budget.revision, source_metadata={"reused_parent_transforms": reused,
                "factual_validation_version": VALIDATION_VERSION, "encoder_budget": self.budget.contract,
                **({"numeric_coverage_policy": profile.validation_rules["numeric_coverage_policy"]} if dataset == "VlogQA" else {})})
        atomic_json(staging / "factual-audit.json", {"contract": self.auditor.contract,
            "parents": len(sources), "identities": audited,
            "usage_this_process": self.auditor.usage})
        staging.rename(directory)
        self.record(stage="transform-complete", dataset=dataset, usage=result.usage)
        return directory

    def reformulations(self, dataset, ds, asset_root):
        output = Path(self.bindings[dataset]["reformulations"])
        identity = dataset_fingerprints(ds)
        if output.exists():
            return load_reformulations(str(output), ds.questions, ds.qids, dataset_identity=identity,
                                      expected_model=self.model)
        batches = asset_root / "rewrite-batches"
        batches.mkdir(parents=True, exist_ok=True)
        rewriter = OpenAIQueryReformulator(self.model, env_file=".env", timeout_seconds=180, max_retries=3)
        self.heartbeat.update(stage="query-reformulation", branch="shared", completed=0, total=len(ds.qids), stage_eta=None)

        def rewrite(questions):
            key = stable_hash({"questions": questions, "model": self.model,
                "prompt": hashlib.sha256(BATCH_INSTRUCTIONS.encode()).hexdigest()})
            path = batches / f"{key}.json"
            if path.exists():
                value = json.loads(path.read_text())
                if value["questions"] != list(questions):
                    raise ValueError("rewrite checkpoint text mismatch")
                return value["rewrites"]
            result = [None] * len(questions)
            missing = []
            for i, question in enumerate(questions):
                previous = self.rewrite_candidates.get(question)
                if previous:
                    result[i] = {"vietnamese_query": previous[0]}
                else:
                    missing.append(i)
            if missing:
                generated = rewriter.reformulate_batch([questions[i] for i in missing])
                if len(generated) != len(missing):
                    raise ValueError("rewrite generation count mismatch")
                for i, value in zip(missing, generated):
                    result[i] = value
            atomic_json(path, {"questions": list(questions), "rewrites": result, "usage": dict(rewriter.usage)})
            return result

        payload = reformulate_query_batches(ds.questions, ds.qids, rewrite, model=self.model,
            dataset_identity=identity, batch_size=50, usage=rewriter.usage,
            on_progress=lambda done, total, batch, batches: self.heartbeat.update(completed=done, total=total))
        payload["metadata"]["reused_queries"] = {
            hashlib.sha256(" ".join(q.split()).encode()).hexdigest(): {"path": self.rewrite_candidates[" ".join(q.split())][1],
            "sha256": self.rewrite_candidates[" ".join(q.split())][2]} for q in ds.questions if " ".join(q.split()) in self.rewrite_candidates}
        output.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(output, payload)
        self.record(stage="rewrite-complete", dataset=dataset, usage=rewriter.usage)
        return load_reformulations(str(output), ds.questions, ds.qids, dataset_identity=identity, expected_model=self.model)

    def prepare_dataset(self, dataset):
        binding = self.bindings[dataset]
        ds, _ = load_prepared_dataset(binding["prepared_dataset"])
        if dataset_fingerprints(ds) != binding["dataset_identity"]:
            raise ValueError("sampled dataset identity changed")
        self.heartbeat.update(dataset=dataset, stage="dataset-preflight", completed=0, total=len(ds.doc_ids), stage_eta=None)
        asset_root = Path(binding["prepared_dataset"]).parent / "assets"
        asset_root.mkdir(parents=True, exist_ok=True)
        sources = [SourceDocument(dataset, parent, text, source_file=binding["prepared_dataset"], source_record=str(i))
                   for i, (parent, text) in enumerate(zip(ds.doc_ids, ds.contexts))]
        base = {"source_fingerprint": stable_hash([s.to_dict() for s in sources]),
                "transform_fingerprint": stable_hash({"raw": binding["dataset_identity"]}),
                "serialization_version": "raw-one-parent-v1", "dataset_identity": binding["dataset_identity"]}
        for model in MODELS:
            self.make_index(dataset, model, "raw", sources, build_raw_records(sources), base)
            self.query_cache(dataset, model, "original", ds.questions)
        transform = self.transform(dataset, sources, asset_root)
        from ..commands.transformation import _read_transformation_records
        for arm in ("extraction", "anchors"):
            records, catalog, meta = _read_transformation_records(transform, arm)
            if not records and not binding.get("corpus_output_policy"):
                raise ValueError(f"{dataset}/{arm} has no grounded records")
            for model in MODELS:
                self.make_index(dataset, model, arm, list(catalog.values()), records, meta)
        rewrite = self.reformulations(dataset, ds, asset_root)
        questions = [q["vietnamese_query"] for q in rewrite["queries"]]
        for model in MODELS:
            self.query_cache(dataset, model, "reformulated", questions)
        # Targeted Plan 1 encoders have separate, explicit assets.
        extra = {m for row in read_manifest(self.campaign)["methods"] if row["dataset"] == dataset
                 for m in row["models"] if m not in MODELS}
        for model in sorted(extra):
            self.make_index(dataset, model, "raw", sources, build_raw_records(sources), base)
            self.query_cache(dataset, model, "original", ds.questions)
        search = FrozenSearch(binding)
        manifest = read_manifest(self.campaign)
        for row in manifest["methods"]:
            if row["dataset"] == dataset:
                search.prepare(row, manifest["protocol"])
        self.record(stage="dataset-ready", dataset=dataset)

    def run(self):
        event_root = self.root / "events"
        event_root.mkdir(parents=True, exist_ok=True)
        with WriterLock(self.root), Heartbeat(self.root) as heartbeat, ProcessLog(event_root) as events:
            self.heartbeat = heartbeat
            try:
                frozen = {"producer_sha256": sha256(Path(__file__)), "implementation": implementation(),
                    "bindings": self.bindings, "batch_size": self.batch_size, "llm_model": self.model,
                    "protocol": "paper sampled pairs; original/reformulated; four models; raw/E/A; no rerank; NumPy; candidate100; equal model/arm weights; dense/BM25=.7/.3",
                    "output_root": str(self.campaign), "seed": 42,
                    "search_campaign": str(self.search_campaign) if self.search_campaign else None,
                    "online_efficiency_stage": "PENDING: online request timing must include live reformulation and query encoding"}
                code_root = Path(__file__).resolve().parents[1]
                frozen["producer_dependencies"] = {name: sha256(code_root / name) for name in (
                    "transformations/factuality.py", "transformations/validation.py", "transformations/runner.py",
                    "transformations/encoder_budget.py", "transformations/tokenizer.py", "transformations/serialization.py",
                    "transformations/models.py", "transformations/profiles.py", "retrieval/store.py",
                    "retrieval/e5.py", "retrieval/openai.py", "retrieval/presets.py")}
                frozen["encoder_budget"] = self.budget.contract
                frozen["factual_audit"] = self.auditor.contract
                frozen["corpus_validation_policies"] = {"VlogQA": audited_profile("VlogQA").validation_rules["numeric_coverage_policy"]}
                if getattr(self, "corpus_output_policy", None):
                    frozen["corpus_output_policy"] = self.corpus_output_policy
                    frozen["corpus_validation_policies"] = {d: self.corpus_output_policy for d in self.bindings}
                    frozen["producer_dependencies"]["evaluation/model_output_campaign_job.py"] = sha256(code_root / "evaluation/model_output_campaign_job.py")
                import torch
                from threadpoolctl import threadpool_info
                frozen["hardware"] = {"device": "cpu", "torch_version": torch.__version__,
                    "torch_threads": torch.get_num_threads(),
                    "blas_threadpools": canonical_threadpools(threadpool_info()),
                    "memory_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")}
                path = self.root / "job.json"
                if path.exists() and json.loads(path.read_text()) != frozen:
                    raise ValueError("job source/configuration changed; preserve evidence and choose a new job root")
                atomic_json(path, frozen)
                if not self.model or not _dotenv_value("OPENAI_API_KEY", ".env"):
                    raise ValueError("OPENAI_LLM_MODEL and OPENAI_API_KEY required before paid producer stages")
                if process_status(self.campaign)["writer_active"]:
                    raise ValueError("campaign already has an active writer")
                for dataset in DATASETS:
                    events.event("dataset-preparation-started", dataset=dataset)
                    self.prepare_dataset(dataset)
                    events.event("dataset-preparation-finished", dataset=dataset)
                heartbeat.update(stage="quality-campaign", active_campaign=str(self.campaign),
                                 dataset=None, branch=None, completed=0, total=4231, stage_eta=None)
                rc = run_campaign(self.campaign, self.bindings)
                if rc:
                    raise ValueError(f"quality campaign stopped with exit status {rc}; inspect its process.json")
                status = json.loads((self.campaign / "campaign.status.json").read_text())
                if status["status"] != "SUCCEEDED":
                    raise ValueError("quality campaign remains partial")
                if self.search_campaign:
                    heartbeat.update(stage="search-campaign", active_campaign=str(self.search_campaign),
                                     completed=0, total=4231, stage_eta=None)
                    rc = run_campaign(self.search_campaign, self.bindings)
                    if rc:
                        raise ValueError(f"actual-search campaign stopped with exit status {rc}")
                    if json.loads((self.search_campaign / "campaign.status.json").read_text())["status"] != "SUCCEEDED":
                        raise ValueError("actual-search campaign remains partial")
                heartbeat.update(status="PARTIAL", stage="quality-finished-online-retrieval-pending", completed=4231, total=4231)
                events.update(status="PARTIAL")
                events.event("quality-completed", classification="RETRIEVAL_ONLY", online_efficiency="PENDING")
                return 0
            except BaseException as exc:
                interrupted = isinstance(exc, KeyboardInterrupt)
                status = "INTERRUPTED" if interrupted else "BLOCKED"
                message = re.sub(r"sk-[A-Za-z0-9_.*-]+", "[redacted API key]", str(exc))
                for name in ("OPENAI_API_KEY", "HF_TOKEN"):
                    key = _dotenv_value(name, ".env")
                    if key:
                        message = message.replace(key, "[redacted]")
                heartbeat.update(status=status, error=f"{type(exc).__name__}: {message}", stage_eta=None)
                events.update(status=status, error=message)
                events.event("job-stopped", status=status, error=message)
                if interrupted:
                    raise KeyboardInterrupt(message) from None
                raise RuntimeError(f"{type(exc).__name__}: {message}") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--job-root", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--search-campaign", type=Path)
    args = parser.parse_args()
    if args.batch_size <= 0:
        parser.error("batch-size must be positive")
    args.job_root.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGTERM, lambda sig, frame: (_ for _ in ()).throw(KeyboardInterrupt("SIGTERM")))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        Job(args.campaign, json.loads(args.assets.read_text()), args.job_root, args.batch_size,
            args.search_campaign).run()


if __name__ == "__main__":
    main()
