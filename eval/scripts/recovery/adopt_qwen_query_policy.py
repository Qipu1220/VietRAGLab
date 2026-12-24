#!/usr/bin/env python3
"""Derive new acceptance-policy caches from unchanged Qwen generation evidence."""

import argparse
import ast
import copy
import json
import time
from pathlib import Path

from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.query_formula.qwen import (
    LAST_CANDIDATE_POLICY,
    _validate_sample,
    accept_last_candidate,
    contract,
    digest,
)
from vietraglab.query_formula.reformulation import _query_text


def generation_functions(path):
    tree = ast.parse(path.read_text())
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "QwenQueryReformulator")
    return {node.name: ast.dump(node, include_attributes=False) for node in cls.body
            if isinstance(node, ast.FunctionDef) and node.name in ("_generate", "_load")}


def compatible_contracts(old, new):
    changed = {"implementation_sha256", "failure_policy", "quality_failure_policy"}
    if {k: v for k, v in old.items() if k not in changed} != {k: v for k, v in new.items() if k not in changed}:
        raise ValueError("generation/model/prompt/decoding/runtime/numeric/timer contract changed")
    if new.get("quality_failure_policy") != LAST_CANDIDATE_POLICY:
        raise ValueError("new contract is not the user-authorized last-candidate policy")


def provenance(path, old_contract):
    return {"source_path": str(path), "source_sha256": sha256(path),
            "source_rewriter_contract": old_contract,
            "derivation_script": str(Path(__file__)), "derivation_implementation_sha256": sha256(Path(__file__)),
            "derivation": "same generation/model/prompt/decoding; new explicit final acceptance policy"}


def install(path, value):
    if path.exists():
        previous = json.loads(path.read_text())
        if previous != value:
            raise ValueError(f"derived evidence already exists with different bytes: {path}")
        return
    atomic_json(path, value)


def run(args):
    new_contract = contract(json.loads(args.config.read_text()))
    old_manifest = json.loads((args.old_snapshot / "manifest.json").read_text())
    old_contract = old_manifest["query_rewriter_contract"]
    compatible_contracts(old_contract, new_contract)
    for name, expected in old_manifest["source_hashes"].items():
        if sha256(args.old_snapshot / "src" / name) != expected:
            raise ValueError("historical source snapshot changed")
    old_code = args.old_snapshot / "src/vietraglab/query_formula/qwen.py"
    if generation_functions(old_code) != generation_functions(Path("src/vietraglab/query_formula/qwen.py")):
        raise ValueError("Qwen generation or model loading implementation changed")
    old_assets = json.loads(args.old_assets.read_text())
    new_assets = json.loads(args.new_assets.read_text())
    counts, sources = {"validated_reused": 0, "accepted_last": 0}, []
    for dataset, binding in new_assets.items():
        old = old_assets[dataset]
        for key in ("prepared_dataset", "dataset_identity", "indexes", "scope", "query_encoding_contracts"):
            if binding[key] != old[key]:
                raise ValueError(f"offline binding changed: {dataset}/{key}")
        if binding["query_vectors"]["original"] != old["query_vectors"]["original"]:
            raise ValueError("original query vectors changed")
        if old["query_rewriter_contract"] != old_contract or binding["query_rewriter_contract"] != new_contract:
            raise ValueError("binding query contracts differ from verified source")
        old_cache = Path(old["reformulations"]).parent / "checkpoints"
        new_cache = Path(binding["reformulations"]).parent / "checkpoints"
        if not old_cache.exists():
            continue
        ds, _ = load_prepared_dataset(binding["prepared_dataset"])
        if dataset_fingerprints(ds) != binding["dataset_identity"]:
            raise ValueError("prepared dataset identity changed")
        valid_queries = {_query_text(q) for q in ds.questions}
        new_cache.mkdir(parents=True, exist_ok=True)
        with WriterLock(old_cache), WriterLock(new_cache):
            for path in old_cache.glob("*.json"):
                if path.name == "failure-manifest.json":
                    continue
                saved = json.loads(path.read_text())
                spec, sample = saved["specification"], copy.deepcopy(saved["sample"])
                if spec["rewriter_contract"] != old_contract or spec["dataset_identity"] != binding["dataset_identity"] or path.stem != digest(spec) or spec["query"] not in valid_queries:
                    raise ValueError("historical checkpoint identity mismatch")
                _validate_sample(sample, spec["query"])
                sample["acceptance_status"] = "VALIDATED"
                sample["reuse_provenance"] = provenance(path, old_contract)
                new_spec = {**spec, "rewriter_contract": new_contract}
                destination = new_cache / f"{digest(new_spec)}.json"
                install(destination, {"specification": new_spec, "sample": sample})
                counts["validated_reused"] += 1
                sources.append({"source": str(path), "destination": str(destination), "status": "VALIDATED"})
            failed = old_cache / "failure-manifest.json"
            if failed.exists():
                manifest = json.loads(failed.read_text())
                if manifest["rewriter_contract"] != old_contract or manifest["dataset_identity"] != binding["dataset_identity"]:
                    raise ValueError("historical failure manifest identity changed")
                for failure in manifest["failures"]:
                    path = Path(failure["evidence"])
                    saved = json.loads(path.read_text())
                    spec, evidence = saved["specification"], saved["evidence"]
                    if spec["query"] not in valid_queries or spec["dataset_identity"] != binding["dataset_identity"] or spec["rewriter_contract"] != old_contract or len(evidence["attempts"]) != 3:
                        raise ValueError("failed query identity/attempts mismatch")
                    new_spec = {**spec, "rewriter_contract": new_contract}
                    destination = new_cache / f"{digest(new_spec)}.json"
                    if destination.exists():
                        previous = json.loads(destination.read_text())
                        sample = previous["sample"]
                        if previous["specification"] != new_spec or sample.get("reuse_provenance") != provenance(path, old_contract) or sample.get("attempts") != evidence["attempts"]:
                            raise ValueError("existing derived recovery evidence differs")
                        _validate_sample(sample, spec["query"], allow_last_candidate=True)
                        counts["accepted_last"] += 1
                        sources.append({"source": str(path), "destination": str(destination), "status": "ACCEPTED_LAST_CANDIDATE"})
                        continue
                    start = time.perf_counter()
                    sample = accept_last_candidate(spec["query"], evidence["attempts"], evidence["duration_seconds"])
                    elapsed = time.perf_counter() - start
                    sample["duration_seconds"] += elapsed
                    sample["acceptance_processing_seconds"] = elapsed
                    sample["timing_kind"] = "measured-components-composed-estimate"
                    sample["reuse_provenance"] = provenance(path, old_contract)
                    _validate_sample(sample, spec["query"], allow_last_candidate=True)
                    install(destination, {"specification": new_spec, "sample": sample})
                    counts["accepted_last"] += 1
                    sources.append({"source": str(path), "destination": str(destination), "status": "ACCEPTED_LAST_CANDIDATE"})
    args.output.mkdir(parents=True, exist_ok=True)
    atomic_json(args.output / "report.json", {"status": "SUCCEEDED", "counts": counts,
        "derivation_implementation_sha256": sha256(Path(__file__)),
        "generation_functions_identical": True, "old_contract": old_contract, "new_contract": new_contract,
        "sources": sources, "model_requests": 0, "user_decision_date": "2026-10-12"})
    old_smoke_path = args.old_model_setup / "smoke.json"
    old_smoke = json.loads(old_smoke_path.read_text())
    if old_smoke["contract"] != old_contract or len(old_smoke["samples"]) != 8:
        raise ValueError("readiness evidence contract/count mismatch")
    args.new_model_setup.mkdir(parents=True, exist_ok=True)
    with WriterLock(args.new_model_setup), ProcessLog(args.new_model_setup, query_rewriter_contract=new_contract) as process:
        samples = []
        for row in old_smoke["samples"]:
            sample = copy.deepcopy(row)
            _validate_sample(sample, sample["original_query"])
            sample["acceptance_status"] = "VALIDATED"
            sample["reuse_provenance"] = provenance(old_smoke_path, old_contract)
            samples.append(sample)
        atomic_json(args.new_model_setup / "smoke.json", {"contract": new_contract, "samples": samples,
            "scope": "reused identical generation readiness; policy adaptation validated locally; no new inference",
            "source": provenance(old_smoke_path, old_contract)})
        process.update(status="SUCCEEDED", stage="validated-reused-model-readiness", completed=8, total=8, model_requests=0)
        process.event("acceptance-policy-ready", **counts)
    print(json.dumps(counts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("config", "old-snapshot", "old-assets", "new-assets", "old-model-setup", "new-model-setup", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
