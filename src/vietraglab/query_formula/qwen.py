"""Local, revision-pinned query rewriting; corpus generation remains independent."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from ..evaluation.campaign_progress import WriterLock, atomic_json
from .numeric_preservation import VERSION as NUMERIC_VERSION
from .numeric_preservation import canonicalize_cardinals, counted_values, numbers_preserved, numeric_tokens
from .reformulation import INSTRUCTIONS as BASE_INSTRUCTIONS
from .reformulation import PROMPT_VERSION as BASE_PROMPT_VERSION
from .reformulation import _query_text, _reformulated_query
from .reformulation import load_reformulations as load_openai_reformulations

PROMPT_VERSION = "vietnamese-query-qwen-digits-v1"
LAST_CANDIDATE_POLICY = "accept-last-schema-valid-candidate-after-three-attempts-v1"
INSTRUCTIONS = BASE_INSTRUCTIONS + """Preserve every explicit digit string exactly
as written in the input, including separators. Never spell a digit as a number
word (for example, keep '1 công ty', not 'một công ty'), change a digit, or introduce
a new digit. Preserve numbers in names, dates, amounts and technical identifiers.
"""


class QueryValidationFailure(ValueError):
    def __init__(self, reason, evidence):
        super().__init__(reason)
        self.evidence = evidence


class QueryDatasetIncomplete(ValueError):
    """All distinct queries were attempted; unresolved candidates remain unaccepted."""


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def validate_config(config):
    fields = {"provider", "model", "revision", "device", "dtype", "threads",
              "max_input_tokens", "max_new_tokens", "do_sample", "batch_size"}
    if set(config) != fields or config["provider"] != "huggingface-transformers":
        raise ValueError("invalid local query rewriter configuration")
    if config["model"] != "Qwen/Qwen3-4B-Instruct-2507" or not re.fullmatch(r"[a-f0-9]{40}", config["revision"]):
        raise ValueError("Qwen query rewriter requires the selected model and pinned revision")
    if config["device"] != "cpu" or config["dtype"] != "float32" or config["do_sample"] is not False or config["batch_size"] != 1:
        raise ValueError("this query profile requires CPU float32 greedy single-query inference")
    for key in ("threads", "max_input_tokens", "max_new_tokens"):
        if type(config[key]) is not int or config[key] <= 0:
            raise ValueError(f"invalid query rewriter {key}")


def contract(config):
    validate_config(config)
    return {**config, "prompt_version": PROMPT_VERSION,
            "prompt_sha256": hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
            "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "numeric_postprocessing": {"version": NUMERIC_VERSION,
                "source_sha256": hashlib.sha256(Path(__file__).with_name("numeric_preservation.py").read_bytes()).hexdigest(),
                "scope": "equivalent 1-10 cardinal/ordinal in source-aligned contexts; preserve original spelling; no partial compound repair"},
            "torch_version": importlib.metadata.version("torch"),
            "transformers_version": importlib.metadata.version("transformers"),
            "timer_boundary": "all query attempts, correction feedback, tokenization, CPU generate, decode, source-aligned numeric formatting and validation; excludes model load and persistence",
            "warmup_requests": 1, "concurrency": 1,
            "retry_policy": "at most two Qwen corrections with validation feedback; no GPT or original-query fallback",
            "quality_failure_policy": LAST_CANDIDATE_POLICY,
            "failure_policy": "quality disagreements become warnings after three attempts; only absence of usable query text blocks the dataset"}


class QwenQueryReformulator:
    def __init__(self, config):
        self.contract = contract(config)
        self.model = None
        self.tokenizer = None

    def _load(self):
        if self.model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        torch.set_num_threads(self.contract["threads"])
        kwargs = {"revision": self.contract["revision"], "local_files_only": True, "trust_remote_code": False}
        self.tokenizer = AutoTokenizer.from_pretrained(self.contract["model"], **kwargs)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.contract["model"], torch_dtype=torch.float32, low_cpu_mem_usage=False,
            attn_implementation="sdpa", **kwargs).eval()
        # Resident-model single-query timing; warmup never enters the benchmark cache.
        self._generate("Học phí UIT năm 2025 là bao nhiêu?")

    def _generate(self, query, feedback=None):
        import torch
        start = time.perf_counter()
        messages = [{"role": "system", "content": INSTRUCTIONS}, {"role": "user", "content": query}]
        if feedback is not None:
            messages[0]["content"] += "\nThe previous candidate failed validation. Correct it against the original query. Preserve the original digit spellings and every numeric value/unit/ordinal. Return one complete JSON query; do not describe the correction."
            messages[1]["content"] = json.dumps({"original_query": query, "validation_feedback": feedback}, ensure_ascii=False)
        inputs = self.tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt")
        input_tokens = inputs["input_ids"].shape[-1]
        if input_tokens > self.contract["max_input_tokens"]:
            raise QueryValidationFailure("query exceeds Qwen input budget; truncation is forbidden",
                                         {"input_tokens": input_tokens, "duration_seconds": time.perf_counter() - start})
        with torch.inference_mode():
            output = self.model.generate(**inputs, do_sample=False,
                max_new_tokens=self.contract["max_new_tokens"],
                pad_token_id=self.tokenizer.eos_token_id)
        tokens = output[0][input_tokens:]
        eos = self.model.generation_config.eos_token_id
        eos_ids = eos if isinstance(eos, list) else [eos]
        if len(tokens) == 0 or int(tokens[-1]) not in eos_ids:
            raise QueryValidationFailure("Qwen output did not terminate; truncation is forbidden",
                {"raw_model_output": self.tokenizer.decode(tokens, skip_special_tokens=True),
                 "input_tokens": input_tokens, "output_tokens": len(tokens), "duration_seconds": time.perf_counter() - start})
        decoded = self.tokenizer.decode(tokens, skip_special_tokens=True)
        evidence = {"raw_model_output": decoded, "input_tokens": input_tokens, "output_tokens": len(tokens)}
        try:
            rewritten = _reformulated_query(json.loads(decoded))
        except (ValueError, TypeError) as exc:
            evidence["duration_seconds"] = time.perf_counter() - start
            raise QueryValidationFailure("Qwen output is not exactly one valid query", evidence) from exc
        raw_rewrite = rewritten["vietnamese_query"]
        normalized, corrections = canonicalize_cardinals(query, raw_rewrite)
        rewritten = {"vietnamese_query": normalized}
        evidence["numeric_canonicalizations"] = corrections
        if not numbers_preserved(query, normalized):
            evidence["duration_seconds"] = time.perf_counter() - start
            evidence["numeric_diagnostics"] = {"original_literals": dict(numeric_tokens(query)),
                "candidate_literals": dict(numeric_tokens(normalized)),
                "original_contexts": [list(k) + [v] for k, v in counted_values(query).items()],
                "candidate_contexts": [list(k) + [v] for k, v in counted_values(normalized).items()]}
            raise QueryValidationFailure("Qwen changed explicit numbers or counted units; manual review required", evidence)
        return {"rewrite": rewritten, "duration_seconds": time.perf_counter() - start,
                "input_tokens": input_tokens, "output_tokens": len(tokens),
                "raw_model_output": decoded, "numeric_canonicalizations": corrections}

    def reformulate(self, query):
        query = _query_text(query)
        self._load()
        start = time.perf_counter()
        attempts, feedback = [], None
        for attempt in range(3):
            try:
                sample = self._generate(query, feedback)
            except QueryValidationFailure as exc:
                attempts.append({"status": "REJECTED", "error": str(exc), **exc.evidence})
                feedback = {"error": str(exc), "rejected_candidate": exc.evidence.get("raw_model_output"),
                            "numeric_diagnostics": exc.evidence.get("numeric_diagnostics")}
                if attempt == 2 or "input budget" in str(exc):
                    evidence = {**exc.evidence, "attempts": attempts,
                                "duration_seconds": time.perf_counter() - start}
                    try:
                        sample = accept_last_candidate(query, attempts, evidence["duration_seconds"])
                    except ValueError:
                        pass
                    else:
                        sample["duration_seconds"] = time.perf_counter() - start
                        return sample
                    raise QueryValidationFailure(str(exc), evidence) from exc
            else:
                attempts.append({"status": "ACCEPTED", **sample})
                sample["duration_seconds"] = time.perf_counter() - start
                sample["request_count"] = len(attempts)
                sample["input_tokens"] = sum(a["input_tokens"] for a in attempts)
                sample["output_tokens"] = sum(a["output_tokens"] for a in attempts)
                sample["attempts"] = attempts
                sample["acceptance_status"] = "VALIDATED"
                return sample


def accept_last_candidate(query, attempts, duration_seconds):
    """User-authorized quality fallback; preserve raw attempts and measured time."""
    if not attempts or len(attempts) > 3:
        raise ValueError("last-candidate acceptance requires one to three recorded attempts")
    for index in range(len(attempts) - 1, -1, -1):
        attempt = attempts[index]
        if "did not terminate" in attempt.get("error", ""):
            continue
        try:
            raw = _reformulated_query(json.loads(attempt["raw_model_output"]))["vietnamese_query"]
        except (ValueError, TypeError, KeyError):
            continue
        final, corrections = canonicalize_cardinals(query, raw)
        return {"rewrite": {"vietnamese_query": final}, "duration_seconds": duration_seconds,
                "input_tokens": sum(a.get("input_tokens", 0) for a in attempts),
                "output_tokens": sum(a.get("output_tokens", 0) for a in attempts),
                "raw_model_output": attempt["raw_model_output"], "numeric_canonicalizations": corrections,
                "request_count": len(attempts), "attempts": attempts,
                "acceptance_status": "ACCEPTED_LAST_CANDIDATE", "selected_attempt": index + 1,
                "validation_warnings": [{"attempt": i + 1, "reason": a.get("error", "quality validation failed"),
                    "numeric_diagnostics": a.get("numeric_diagnostics")} for i, a in enumerate(attempts)
                    if a.get("status") == "REJECTED"]}
    raise ValueError("no schema-valid terminated query candidate exists")


def _validate_sample(sample, query=None, *, allow_last_candidate=False):
    _reformulated_query(sample["rewrite"])
    if query is not None:
        final = sample["rewrite"]["vietnamese_query"]
        last_accepted = allow_last_candidate and sample.get("acceptance_status") == "ACCEPTED_LAST_CANDIDATE"
        if last_accepted:
            expected = accept_last_candidate(query, sample["attempts"], sample["duration_seconds"])
            if any(sample.get(k) != expected[k] for k in expected):
                raise ValueError("cached last candidate differs from recorded attempts/provenance")
        if not last_accepted and not numbers_preserved(query, final):
            raise ValueError("cached query changes numeric values or source contexts")
        if "raw_model_output" in sample:
            raw = _reformulated_query(json.loads(sample["raw_model_output"]))["vietnamese_query"]
            normalized, corrections = canonicalize_cardinals(query, raw)
            if normalized != final or corrections != sample.get("numeric_canonicalizations"):
                raise ValueError("cached query differs from raw output/formatting provenance")
    duration = sample.get("duration_seconds")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("query timing is missing or invalid")
    for key in ("input_tokens", "output_tokens"):
        if type(sample.get(key)) is not int or sample[key] <= 0:
            raise ValueError("query token evidence is invalid")


def reformulate_dataset(questions, qids, identity, rewriter, output, cache_dir, on_progress=None, on_event=None):
    """One durable entry per distinct query; recover after kill without refreshing."""
    if not questions or len(questions) != len(qids) or len(set(qids)) != len(qids):
        raise ValueError("query IDs must be non-empty, unique and aligned")
    cleaned = [_query_text(q) for q in questions]
    output, cache_dir = Path(output), Path(cache_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    with WriterLock(cache_dir):
        if output.exists():
            payload = load_shared_reformulations(str(output), questions, qids, dataset_identity=identity,
                                                 expected_model=rewriter.contract["model"])
            if payload["metadata"]["rewriter_contract"] != rewriter.contract:
                raise ValueError("existing Qwen artifact uses a different execution contract")
            return payload
        samples = {}
        generated = 0
        failures = []
        unique = list(dict.fromkeys(cleaned))
        allow_last = rewriter.contract.get("quality_failure_policy") == LAST_CANDIDATE_POLICY
        for number, query in enumerate(unique, 1):
            spec = {"dataset_identity": identity, "rewriter_contract": rewriter.contract, "query": query}
            path = cache_dir / f"{digest(spec)}.json"
            if path.exists():
                saved = json.loads(path.read_text())
                if saved["specification"] != spec:
                    raise ValueError("Qwen query cache identity mismatch")
                sample = saved["sample"]
            else:
                try:
                    sample = rewriter.reformulate(query)
                except QueryValidationFailure as exc:
                    rejected = cache_dir / "rejected"
                    rejected.mkdir(exist_ok=True)
                    failure = {"specification": spec, "cacheable": False, "error": str(exc),
                               "evidence": exc.evidence, "created_at": datetime.now(timezone.utc).isoformat()}
                    rejected_path = rejected / f"{digest(failure)}.json"
                    atomic_json(rejected_path, failure)
                    failures.append({"query_sha256": hashlib.sha256(query.encode()).hexdigest(),
                                     "evidence": str(rejected_path), "error": str(exc)})
                    atomic_json(cache_dir / "failure-manifest.json", {"status": "IN_PROGRESS",
                        "rewriter_contract": rewriter.contract, "dataset_identity": identity,
                        "attempted": number, "total": len(unique), "failures": failures})
                    if on_event:
                        on_event({"event": "query-rejected", "attempted": number, "total": len(unique),
                                  "accepted": len(samples), "failed": len(failures), **failures[-1]})
                    if on_progress:
                        on_progress(number, len(unique))
                    continue
                _validate_sample(sample, query, allow_last_candidate=allow_last)
                atomic_json(path, {"specification": spec, "sample": sample})
                generated += 1
            _validate_sample(sample, query, allow_last_candidate=allow_last)
            samples[query] = sample
            if on_event:
                on_event({"event": "query-ready", "attempted": number, "total": len(unique),
                          "accepted": len(samples), "failed": len(failures),
                          "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
                          "duration_seconds": sample["duration_seconds"], "checkpoint": str(path),
                          "acceptance_status": sample.get("acceptance_status", "VALIDATED"),
                          "request_count": sample.get("request_count", 1)})
            if on_progress:
                on_progress(number, len(unique))
        atomic_json(cache_dir / "failure-manifest.json", {"status": "BLOCKED" if failures else "SUCCEEDED",
            "rewriter_contract": rewriter.contract, "dataset_identity": identity,
            "attempted": len(unique), "accepted": len(samples), "total": len(unique), "failures": failures})
        if failures:
            raise QueryDatasetIncomplete(f"{len(failures)}/{len(unique)} distinct queries failed after all queries were attempted; inspect {cache_dir / 'failure-manifest.json'}")
        records = [{"qid": qid, "original_query": original, **samples[q]["rewrite"]}
                   for qid, original, q in zip(qids, questions, cleaned)]
        estimated = sum(s.get("timing_kind") == "measured-components-composed-estimate" for s in samples.values())
        timing = {"measurement_kind": "measured-components-composed-estimate" if estimated else "measured-single-query-component", "batch_size": 1, "concurrency": 1,
                  "estimated_distinct_queries": estimated,
                  "distinct_queries": len(unique), "query_count": len(qids), "generated_this_process": generated,
                  "reused_this_process": len(unique) - generated,
                  "mean_seconds_per_query": sum(samples[q]["duration_seconds"] for q in cleaned) / len(cleaned),
                  "mean_seconds_per_distinct_query": sum(s["duration_seconds"] for s in samples.values()) / len(samples),
                  "samples": [{"query_sha256": hashlib.sha256(q.encode()).hexdigest(), **{k: v for k, v in s.items() if k != "rewrite"}}
                              for q, s in samples.items()],
                  "timer_boundary": rewriter.contract["timer_boundary"],
                  "composition": "add dataset query-weighted mean only to measured post-rewrite mean; label estimated; no percentile/QPS composition"}
        payload = {"version": 4, "metadata": {
            "provider": rewriter.contract["provider"], "model": rewriter.contract["model"],
            "prompt_version": PROMPT_VERSION, "prompt_sha256": rewriter.contract["prompt_sha256"],
            "dataset_identity": identity, "dense_language": "vi", "bm25_language": "vi", "rerank_language": "vi",
            "shared_query": True, "created_at": datetime.now(timezone.utc).isoformat(),
            "rewriter_contract": rewriter.contract, "rewrite_timing": timing,
            "rewritten_queries_sha256": digest(records),
            "query_acceptance": {"quality_failure_policy": rewriter.contract.get("quality_failure_policy", "strict"),
                "accepted_last_candidate_distinct_queries": sum(s.get("acceptance_status") == "ACCEPTED_LAST_CANDIDATE" for s in samples.values()),
                "accepted_last_candidate_qids": [qid for qid, q in zip(qids, cleaned)
                    if samples[q].get("acceptance_status") == "ACCEPTED_LAST_CANDIDATE"]},
        }, "queries": records}
        atomic_json(output, payload)
        return load_shared_reformulations(str(output), questions, qids, dataset_identity=identity,
                                         expected_model=rewriter.contract["model"])


def load_shared_reformulations(path, questions, qids, *, dataset_identity=None, expected_model=None):
    """Preserve legacy validation while accepting explicitly provenanced Qwen files."""
    payload = json.loads(Path(path).read_text())
    meta = payload.get("metadata", {}) if isinstance(payload, dict) else {}
    if meta.get("provider") != "huggingface-transformers":
        return load_openai_reformulations(path, questions, qids, dataset_identity=dataset_identity, expected_model=expected_model)
    if payload.get("version") != 4 or not questions or len(questions) != len(qids) or len(set(qids)) != len(qids):
        raise ValueError("invalid Qwen query artifact or query IDs")
    cfg = meta.get("rewriter_contract", {})
    fields = {"provider", "model", "revision", "device", "dtype", "threads", "max_input_tokens", "max_new_tokens", "do_sample", "batch_size"}
    validate_config({k: cfg[k] for k in fields if k in cfg})
    known_prompts = {PROMPT_VERSION: hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
                     BASE_PROMPT_VERSION: hashlib.sha256(BASE_INSTRUCTIONS.encode()).hexdigest()}
    expected_prompt = known_prompts.get(meta.get("prompt_version"))
    if meta.get("model") != cfg["model"] or (expected_model is not None and meta["model"] != expected_model):
        raise ValueError("query artifact was generated by a different model")
    if expected_prompt is None or meta.get("prompt_sha256") != expected_prompt or cfg.get("prompt_sha256") != expected_prompt:
        raise ValueError("query artifact prompt differs")
    if dataset_identity is not None and meta.get("dataset_identity") != dict(dataset_identity):
        raise ValueError("query artifact dataset/corpus differs")
    if meta.get("shared_query") is not True or any(meta.get(k) != "vi" for k in ("dense_language", "bm25_language", "rerank_language")):
        raise ValueError("query artifact must share one Vietnamese query")
    rows = payload.get("queries")
    if not isinstance(rows, list) or len(rows) != len(questions):
        raise ValueError("query artifact count differs")
    permissive = cfg.get("quality_failure_policy") == LAST_CANDIDATE_POLICY
    if permissive and meta.get("rewritten_queries_sha256") != digest(rows):
        raise ValueError("query artifact content hash differs")
    for row, qid, original in zip(rows, qids, questions):
        if not isinstance(row, dict) or set(row) != {"qid", "original_query", "vietnamese_query"} or row["qid"] != qid or row["original_query"] != original:
            raise ValueError("query artifact text/order/IDs differ")
        _reformulated_query({"vietnamese_query": row["vietnamese_query"]})
        if not permissive and cfg.get("numeric_postprocessing", {}).get("version") == NUMERIC_VERSION:
            if not numbers_preserved(_query_text(original), row["vietnamese_query"]):
                raise ValueError("query artifact changes numeric values or source contexts")
    return payload
