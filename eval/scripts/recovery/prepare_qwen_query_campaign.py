#!/usr/bin/env python3
"""Freeze a query-only source snapshot without editing the active producer files."""

import argparse
import json
import shutil
from pathlib import Path

from vietraglab.evaluation.campaign_progress import atomic_json
from vietraglab.evaluation.experiment_campaign import plan_campaign
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.query_formula.qwen import contract, digest


def replace_once(path, old, new):
    value = path.read_text()
    if value.count(old) != 1:
        raise ValueError(f"source integration anchor changed: {path}")
    path.write_text(value.replace(old, new))


def prepare(args):
    query_contract = contract(json.loads(args.query_config.read_text()))
    source = args.snapshot / "src"
    manifest_path = args.snapshot / "manifest.json"
    if args.snapshot.exists():
        raise ValueError("snapshot already exists; preserve it and choose a new identity")
    args.snapshot.mkdir(parents=True)
    shutil.copytree("src/vietraglab", source / "vietraglab", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    root = source / "vietraglab"
    replace_once(root / "evaluation/experiment_search.py",
        "from ..query_formula.reformulation import load_reformulations",
        "from ..query_formula.qwen import load_shared_reformulations as load_reformulations")
    replace_once(root / "evaluation/experiment_search.py",
        'self.dataset.qids, dataset_identity=self.identity)',
        'self.dataset.qids, dataset_identity=self.identity)\n            if self.binding.get("query_rewriter_contract") != payload["metadata"].get("rewriter_contract"):\n                raise ValueError("query rewriter binding/artifact contract mismatch")')
    replace_once(root / "evaluation/experiment_campaign.py", '"query_formula/reformulation.py",',
        '"query_formula/reformulation.py", "query_formula/qwen.py", "query_formula/numeric_preservation.py", "evaluation/qwen_campaign_job.py",')
    replace_once(root / "evaluation/paper_campaign_job.py",
        '"bindings": self.bindings, "batch_size": self.batch_size, "llm_model": self.model,',
        '"bindings": self.bindings, "batch_size": self.batch_size, "llm_model": self.model,\n                    "query_rewriter_contract": self.query_contract,')
    atomic_json(manifest_path, {"query_rewriter_contract": query_contract,
        "source_hashes": {str(p.relative_to(source)): sha256(p) for p in sorted(source.rglob("*.py"))},
        "purpose": "GPT extraction/anchors/audit unchanged; Qwen query-only; isolated from active frozen producer"})
    bindings = json.loads(args.old_assets.read_text())
    for binding in bindings.values():
        query_root = Path(binding["reformulations"]).parent / f"qwen-query-{digest(query_contract)[:16]}"
        binding["reformulations"] = str(query_root / "query_reformulations.json")
        binding["query_rewriter_contract"] = query_contract
        for model, vector in binding["query_vectors"]["reformulated"].items():
            vector["vectors"] = str(query_root / f"{model}.npy")
            vector["metadata"] = str(query_root / f"{model}.json")
    atomic_json(args.assets, bindings)
    config = json.loads(args.old_campaign.read_text())
    config["campaign_id"] = args.campaign_id
    atomic_json(args.campaign_config, config)
    campaign = plan_campaign(config, "eval/outputs/campaigns")
    print(json.dumps({"campaign": str(campaign), "snapshot": str(args.snapshot), "methods": 4231}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query-config", type=Path, required=True)
    parser.add_argument("--old-assets", type=Path, required=True)
    parser.add_argument("--old-campaign", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--campaign-config", type=Path, required=True)
    parser.add_argument("--campaign-id", default="retrieval-ablation-paper-q1000-2026-10-11-v7-qwen-quality")
    prepare(parser.parse_args())


if __name__ == "__main__":
    main()
