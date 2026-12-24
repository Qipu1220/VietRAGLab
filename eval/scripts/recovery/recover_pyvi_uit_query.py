"""Recover one nonterminating Qwen query without mutating historical caches.

Run with the frozen accelerated campaign PYTHONPATH. The derived shared artifact
declares mixed generation: unchanged cached Qwen for 999 inputs, and an explicit
anti-repetition decoding exception for the one failed input. No manual rewrite.
"""

import argparse
import copy
import json
import signal
from pathlib import Path

from vietraglab.evaluation.campaign_progress import WriterLock, atomic_json
from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
from vietraglab.evaluation.parallel_query_campaign import Status, now, release_memory
from vietraglab.evaluation.unaccented_campaign import immutable_json
from vietraglab.query_formula.qwen import (
    LAST_CANDIDATE_POLICY,
    QwenQueryReformulator,
    _validate_sample,
    digest,
    load_shared_reformulations,
)
from vietraglab.query_formula.reformulation import _query_text

OLD = Path("eval/outputs/jobs/pyvi-accelerated-2026-11-18")
DATA = Path("eval/outputs/pyvi-unaccented-q1000-seed42-2026-11-12/UIT-ViQuAD")
SETTINGS = {"repetition_penalty": 1.1, "generated_only_no_repeat_ngram_size": 4}


class GeneratedOnlyNoRepeat:
    """Do not ban JSON field names merely because they appear in the prompt."""

    def __init__(self, prompt_length, size):
        from transformers import NoRepeatNGramLogitsProcessor
        self.prompt_length = prompt_length
        self.size = size
        self.processor = NoRepeatNGramLogitsProcessor(size)

    def __call__(self, input_ids, scores):
        generated = input_ids[:, self.prompt_length:]
        if generated.shape[-1] < self.size - 1:
            return scores
        return self.processor(generated, scores)


class GenerationOverride:
    """Keep the pinned model and prompt; explicitly override decoding only."""

    def __init__(self, model, settings):
        self.model = model
        self.settings = dict(settings)
        self.generation_config = model.generation_config

    def generate(self, **kwargs):
        if set(kwargs) & set(self.settings):
            raise ValueError("conflicting recovery decoding settings")
        settings = dict(self.settings)
        size = settings.pop("generated_only_no_repeat_ngram_size")
        if "logits_processor" in kwargs:
            raise ValueError("unexpected pre-existing logits processor")
        return self.model.generate(**kwargs, **settings, logits_processor=[
            GeneratedOnlyNoRepeat(kwargs["input_ids"].shape[-1], size)])


class RecoveryQwen(QwenQueryReformulator):
    def _load(self):
        if self.model is not None:
            return
        super()._load()
        self.model = GenerationOverride(self.model, SETTINGS)


def collect_samples(search, contract, cache, rejected_query):
    """Validate every existing sample; require exactly the declared failed input."""
    samples, inventory, missing = {}, [], []
    for query in dict.fromkeys(_query_text(q) for q in search.dataset.questions):
        spec = {"dataset_identity": search.identity, "rewriter_contract": contract, "query": query}
        path = cache / f"{digest(spec)}.json"
        if not path.exists():
            missing.append(query)
            continue
        saved = json.loads(path.read_text())
        if saved.get("specification") != spec:
            raise ValueError("existing Qwen cache identity differs")
        _validate_sample(saved["sample"], query, allow_last_candidate=True)
        samples[query] = saved["sample"]
        inventory.append({"path": str(path.resolve()), "sha256": sha256(path)})
    if missing != [rejected_query]:
        raise ValueError("recovery must cover exactly the recorded failed query")
    return samples, inventory


def assemble(search, base_contract, samples, query, recovery, policy, inventory):
    """Produce a derived version-4 artifact with explicit per-query provenance."""
    _validate_sample(recovery["sample"], query, allow_last_candidate=True)
    selected = {**samples, query: recovery["sample"]}
    records = [
        {"qid": qid, "original_query": original,
         **selected[_query_text(original)]["rewrite"]}
        for qid, original in zip(search.dataset.qids, search.dataset.questions)
    ]
    effective_contract = {**base_contract, "technical_recovery": policy}
    return {"version": 4, "metadata": {
        "provider": base_contract["provider"], "model": base_contract["model"],
        "prompt_version": base_contract["prompt_version"],
        "prompt_sha256": base_contract["prompt_sha256"],
        "dataset_identity": search.identity, "dense_language": "vi", "bm25_language": "vi",
        "rerank_language": "vi", "shared_query": True, "created_at": now(),
        "rewriter_contract": effective_contract, "rewritten_queries_sha256": digest(records),
        "generation_policy": "MIXED_QWEN_WITH_ONE_DECLARED_TECHNICAL_RECOVERY",
        "technical_recovery": {**policy, "source_cache_files": inventory,
            "recovery_sample_sha256": digest(recovery),
            "reused_distinct_queries": len(samples), "recovered_distinct_queries": 1},
        "query_acceptance": {"quality_failure_policy": LAST_CANDIDATE_POLICY,
            "accepted_last_candidate_distinct_queries": sum(
                s.get("acceptance_status") == "ACCEPTED_LAST_CANDIDATE" for s in selected.values()),
            "accepted_last_candidate_qids": [
                qid for qid, original in zip(search.dataset.qids, search.dataset.questions)
                if selected[_query_text(original)].get("acceptance_status") == "ACCEPTED_LAST_CANDIDATE"]},
        "rewrite_timing": {"measurement_kind": "mixed-policy-recovery-components",
            "historical_failed_generation_seconds": recovery["prior_failed_seconds"],
            "recovery_generation_seconds": recovery["sample"]["duration_seconds"],
            "online_latency_claim": False},
    }, "queries": records}


def recover(root, status):
    bindings = json.loads((OLD / "assets.json").read_text())
    binding = copy.deepcopy(bindings["UIT-ViQuAD"])
    search = FrozenSearch(binding)
    cache = DATA / "qwen-cache"
    failure = json.loads((cache / "failure-manifest.json").read_text())
    if failure["accepted"] != 999 or len(failure["failures"]) != 1:
        raise ValueError("unexpected source failure scope")
    rejection_path = Path(failure["failures"][0]["evidence"])
    rejection = json.loads(rejection_path.read_text())
    query = rejection["specification"]["query"]
    base_contract = binding["query_rewriter_contract"]
    if rejection["specification"]["rewriter_contract"] != base_contract:
        raise ValueError("rejected query uses a different base model/prompt")
    samples, inventory = collect_samples(search, base_contract, cache, query)
    qids = [qid for qid, text in zip(search.dataset.qids, search.dataset.questions)
            if _query_text(text) == query]
    policy = {"version": "single-query-generated-only-anti-repetition-v2", "scope_qids": qids,
        "query_sha256": failure["failures"][0]["query_sha256"],
        "source_rejection": str(rejection_path.resolve()), "source_rejection_sha256": sha256(rejection_path),
        "generation_overrides": SETTINGS, "max_new_tokens": base_contract["max_new_tokens"],
        "unchanged": ["model", "revision", "prompt", "input_query", "dtype", "greedy", "validation"],
        "recovery_script_sha256": sha256(__file__), "maximum_recovery_requests": 3,
        "authorization": "User requested handling the failed query on 2026-11-24"}
    immutable_json(root / "source-query-cache.json", inventory)
    immutable_json(root / "recovery-policy.json", policy)
    path = root / "recovered-query.json"
    if path.exists():
        recovered = json.loads(path.read_text())
        if recovered["policy"] != policy or recovered["query"] != query:
            raise ValueError("recovered query identity changed")
    else:
        status.update(stage="recovering-single-query", qids=qids, cached_queries=len(samples))
        config = json.loads(Path("eval/configs/query-rewriter.qwen3-4b.json").read_text())
        rewriter = RecoveryQwen(config)
        if rewriter.contract != base_contract:
            raise ValueError("recovery base contract changed")
        sample = rewriter.reformulate(query)
        recovered = {"policy": policy, "query": query, "sample": sample,
            "prior_failed_seconds": rejection["evidence"]["duration_seconds"]}
        atomic_json(path, recovered)
        del rewriter
        release_memory()
    artifact = assemble(search, base_contract, samples, query, recovered, policy, inventory)
    output = root / "query_reformulations.json"
    # created_at is the only volatile assembly field; preserve it on resume.
    if output.exists():
        artifact["metadata"]["created_at"] = json.loads(output.read_text())["metadata"]["created_at"]
    immutable_json(output, artifact)
    load_shared_reformulations(str(output), search.dataset.questions, search.dataset.qids,
                              dataset_identity=search.identity, expected_model=base_contract["model"])
    for entry in inventory:
        if sha256(entry["path"]) != entry["sha256"]:
            raise ValueError("source query cache changed during recovery")
    binding["reformulations"] = str(output.resolve())
    binding["query_rewriter_contract"] = artifact["metadata"]["rewriter_contract"]
    for model in binding["query_vectors"]["reformulated"]:
        folder = root / "query-vectors"
        binding["query_vectors"]["reformulated"][model] = {
            "vectors": str((folder / f"{model}.npy").resolve()),
            "metadata": str((folder / f"{model}.json").resolve())}
    immutable_json(root / "assets.json", {"UIT-ViQuAD": binding})
    status.update(stage="query-recovered", recovered_queries=1, reused_queries=len(samples),
                  query_artifact_sha256=sha256(output))
    return {"UIT-ViQuAD": binding}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    status = Status(args.root, stage="preflight")
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt("SIGTERM")))
    with WriterLock(args.root):
        try:
            recover(args.root, status)
            status.update(status="SUCCEEDED", stage="query-recovery-finished")
        except KeyboardInterrupt:
            status.update(status="INTERRUPTED")
            raise
        except Exception as exc:
            if hasattr(exc, "evidence"):
                atomic_json(args.root / "recovery-failure.json", {
                    "error": str(exc), "evidence": exc.evidence, "recorded_at": now()})
            status.update(status="BLOCKED", error=str(exc), error_type=type(exc).__name__)
            raise


if __name__ == "__main__":
    main()
