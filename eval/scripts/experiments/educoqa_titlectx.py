"""EduCoQA parent-title-context variant of the v8 model-output transformation.

Plan: eval/plans/educoqa-titlectx-2026-11-26/README.md

Stages (each idempotent; existing outputs are verified, never overwritten):
  derive   copy v8 units/anchors, put a deterministic parent title into each
           unit/anchor ``context`` and re-serialize with the production encoder
           budget. No LLM calls.
  index    build extraction/anchors indexes for e5/openai/aiteamvn/jina with the
           campaign's own ``Job.make_index`` (OpenAI is a paid embedding call).
  assets   write accented and unaccented campaign asset bindings that swap only
           the extraction/anchors indexes and transformation directory.

Run from the repository root with the campaign implementation snapshot on
PYTHONPATH, e.g.
  PYTHONPATH=eval/outputs/implementations/<snapshot>/src .venv/bin/python \
      eval/scripts/experiments/educoqa_titlectx.py derive|index|assets
"""

from __future__ import annotations

import argparse
import dataclasses
import gzip
import hashlib
import json
import re
import shutil
from pathlib import Path

DATASET = "EduCoQA"
ROOT = Path("eval/outputs/paper-q1000-seed42-2026-10-10/EduCoQA")
V8 = ROOT / "assets/transform-model-output-v8"
DERIVED = ROOT / "assets/transform-model-output-v8-titlectx-v1"
POLICY = "parent-title-context-v1"
MODELS = ("e5", "openai", "aiteamvn", "jina")
ARMS = ("extraction", "anchors")
ACCENTED_ASSETS = Path("eval/configs/research-assets.paper-q1000-qwen-model-output-v8.json")
UNACCENTED_INPUTS = Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13/inputs.json")
OUT_CONFIGS = Path("eval/configs")
EXPERIMENT_ROOT = Path("eval/outputs/experiments/educoqa-titlectx-2026-11-26")

GENERIC = re.compile(r"^(giới thiệu|\d+[.)]?\s|[IVX]+\.\s)", re.I)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def title_for(text: str) -> str:
    """Frozen rule (identical to the 2026-11-26 E5 probe)."""
    lines = [line.strip(" :\t") for line in text.splitlines() if line.strip()]
    title = lines[0]
    if (GENERIC.match(title) or len(title.split()) <= 2) and len(lines) > 1:
        title = title + " – " + " ".join(lines[1].split()[:12])
    return title[:120]


def index_path(model: str, arm: str) -> Path:
    return ROOT / f"assets/{model}-{arm}-model-output-v8-titlectx-v1"


def load_v8():
    from vietraglab.transformations.models import ExtractionUnit, GroundedAnchor, SourceDocument, SourceReference

    with gzip.open(V8 / "source_catalog.json.gz", "rt", encoding="utf-8") as stream:
        sources = [SourceDocument(**value) for value in json.load(stream)]
    loaded = []
    for name, cls in (("units.jsonl", ExtractionUnit), ("anchors.jsonl", GroundedAnchor)):
        items = []
        for line in (V8 / name).read_text(encoding="utf-8").splitlines():
            value = json.loads(line)
            value["source_refs"] = tuple(SourceReference(**ref) for ref in value["source_refs"])
            items.append(cls(**value))
        loaded.append(items)
    manifest = json.loads((V8 / "manifest.json").read_text(encoding="utf-8"))
    return sources, loaded[0], loaded[1], manifest


def derive(_args) -> None:
    from vietraglab.transformations.encoder_budget import EncoderBudget
    from vietraglab.transformations.models import TransformationResult
    from vietraglab.transformations.serialization import build_index_records, write_transformation_artifacts

    if (DERIVED / "manifest.json").exists():
        print(f"exists: {DERIVED}")
        return
    sources, units, anchors, manifest = load_v8()
    if any(u.context for u in units) or any(a.context for a in anchors):
        raise ValueError("v8 already has non-empty context; the rule assumes empty context")
    titles = {s.parent_doc_id: title_for(s.text) for s in sources}

    def with_title(item):
        title = titles[item.parent_doc_id]
        return item if title.lower() in item.text.lower() else dataclasses.replace(item, context=title)

    new_units = [with_title(u) for u in units]
    new_anchors = [with_title(a) for a in anchors]
    identity = dict(manifest["serialization_identity"])
    identity.update(context_policy=POLICY,
                    titles_sha256=hashlib.sha256(json.dumps(titles, ensure_ascii=False, sort_keys=True).encode()).hexdigest())
    budget = EncoderBudget()
    if budget.revision != manifest["tokenizer_revision"]:
        raise ValueError(f"encoder budget changed: {budget.revision} != {manifest['tokenizer_revision']}")
    result = TransformationResult(sources, new_units, new_anchors, {}, manifest=identity)
    build_index_records(result, arm="extraction-anchors", counter=budget)
    for model in MODELS:
        for arm in ARMS:
            budget.validate(result.records[arm], model)
    source_metadata = dict(manifest["source_metadata"])
    source_metadata.update(context_policy=POLICY, derived_from=str(V8),
                           derived_from_manifest_sha256=sha256(V8 / "manifest.json"),
                           derived_from_units_sha256=sha256(V8 / "units.jsonl"),
                           derived_from_anchors_sha256=sha256(V8 / "anchors.jsonl"))
    staging = DERIVED.with_name(DERIVED.name + ".staging")
    if staging.exists():
        raise ValueError(f"staging preserved, inspect: {staging}")
    write_transformation_artifacts(
        result, staging, dataset=DATASET, transform_version=f"{manifest['transform_version']}+{POLICY}",
        profile_version=manifest["prompt_version"], schema_version=manifest["schema_version"],
        model=manifest["model"], model_settings=manifest.get("model_settings", {}),
        tokenizer_revision=manifest["tokenizer_revision"], source_metadata=source_metadata)
    # The observational validation describes the unchanged v8 model output;
    # the derivation only fills ``context`` from source text.
    shutil.copy2(V8 / "model-output-validation.json", staging / "model-output-validation.json")
    changed = {"units": sum(u.context != "" for u in new_units), "anchors": sum(a.context != "" for a in new_anchors)}
    (staging / "titles.json").write_text(json.dumps(titles, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    (staging / "derivation.json").write_text(json.dumps({
        "policy": POLICY, "rule": "first non-empty line; if generic (Giới thiệu/numbered heading/<=2 words) append first 12 words of line 2; cap 120 chars; skip when the item text already contains the title",
        "source": str(V8), "items_with_context": changed, "units": len(new_units), "anchors": len(new_anchors),
        "distinct_titles": len(set(titles.values())), "llm_calls": 0}, ensure_ascii=False, indent=2), encoding="utf-8")
    staging.rename(DERIVED)
    print(json.dumps({"derived": str(DERIVED), **changed, "records": {a: len(result.records[a]) for a in ARMS}}))


def index(args) -> None:
    from vietraglab.commands.transformation import _read_transformation_records
    from vietraglab.evaluation.paper_campaign_job import Heartbeat, Job

    bindings = json.loads(ACCENTED_ASSETS.read_text())
    binding = bindings[DATASET]
    binding["transformation_directory"] = str(DERIVED.resolve())
    for model in MODELS:
        for arm in ARMS:
            binding["indexes"][model][arm] = str(index_path(model, arm).resolve())
    EXPERIMENT_ROOT.mkdir(parents=True, exist_ok=True)
    job = Job(EXPERIMENT_ROOT / "no-campaign", {DATASET: binding}, EXPERIMENT_ROOT / "index-job")
    job.heartbeat = Heartbeat(EXPERIMENT_ROOT / "index-job")
    models = args.models or MODELS
    for arm in ARMS:
        records, catalog, meta = _read_transformation_records(DERIVED, arm)
        for model in models:
            print(f"index {model}/{arm}: {len(records)} records", flush=True)
            job.make_index(DATASET, model, arm, list(catalog.values()), records, meta)
            print(f"done {model}/{arm}", flush=True)


def assets(_args) -> None:
    accented = json.loads(ACCENTED_ASSETS.read_text())[DATASET]
    unaccented = json.loads(UNACCENTED_INPUTS.read_text())[DATASET]
    for name, binding in (("accented", accented), ("unaccented", unaccented)):
        binding = json.loads(json.dumps(binding))
        binding["transformation_directory"] = str(DERIVED.resolve())
        for model in MODELS:
            for arm in ARMS:
                path = index_path(model, arm)
                if not (path / "manifest.json").exists():
                    raise ValueError(f"missing index {path}")
                binding["indexes"][model][arm] = str(path.resolve())
        out = OUT_CONFIGS / f"research-assets.educoqa-titlectx-{name}-2026-11-26.json"
        out.write_text(json.dumps({DATASET: binding}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    sub.add_parser("derive")
    idx = sub.add_parser("index")
    idx.add_argument("--models", nargs="+", choices=MODELS)
    sub.add_parser("assets")
    args = parser.parse_args()
    {"derive": derive, "index": index, "assets": assets}[args.stage](args)


if __name__ == "__main__":
    main()
