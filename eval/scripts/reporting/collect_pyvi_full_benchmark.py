"""Audit and collect all paired PyVi cases across explicit frozen segments."""

import argparse
import csv
import gc
import itertools
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

import numpy as np

from vietraglab.evaluation.experiment_campaign import read_manifest, validate_result
from vietraglab.evaluation.experiment_matrix import DATASETS
from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
from vietraglab.evaluation.unaccented_campaign import remove_accents
from vietraglab.metrics import per_query_metric

ORIGINAL = Path("eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality")
FINAL = Path("eval/outputs/jobs/pyvi-uit-query-recovery-v2-2026-11-24")
PRIMARY = "p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25"
METRICS = {"P@1": "Precision@1", "R@10": "Recall@10", "MRR@10": "MRR@10",
           "nDCG@10": "nDCG@10", "R@20": "Recall@20", "R@50": "Recall@50", "R@100": "Recall@100"}
KEY_METRICS = list(METRICS)[:5]
MODELS = ("e5", "openai", "aiteamvn", "jina")
REPS = ("raw", "extraction", "anchors")


def load(path):
    return json.loads(Path(path).read_text())


def latest(root, row):
    paths = sorted((root / "datasets" / row["dataset"] / row["plan"] / row["id"]).glob("attempt-*"))
    if not paths or load(paths[-1] / "execution.status.json")["status"] != "SUCCEEDED":
        raise ValueError(f"missing successful attempt: {row['dataset']} {row['id']}")
    return paths[-1]


def winners(rows, mode, metric="MRR@10"):
    best = max(r[mode][metric] for r in rows)
    return sorted((r for r in rows if abs(r[mode][metric] - best) < 1e-10), key=lambda r: r["method"])


def core_pairs(rows):
    core = {}
    for r in rows:
        s = r["spec"]
        if not s["models"] or not set(s["models"]).issubset(MODELS) or s["lexical"] not in (None, "bm25"):
            continue
        if s["fusion"] != ("none" if s["lexical"] is None else "alpha"):
            continue
        key = (r["dataset"], tuple(s["models"]), tuple(s["representations"]), s["query_mode"], s["lexical"])
        if key in core:
            raise ValueError("duplicate core matrix cell")
        core[key] = r
    def subsets(items):
        return [t for n in range(1, len(items) + 1) for t in itertools.combinations(items, n)]
    expected = set(itertools.product(DATASETS, subsets(MODELS), subsets(REPS),
                                     ("original", "reformulated"), (None, "bm25")))
    if set(core) != expected or len(core) != 4200:
        raise ValueError("dense matrix is incomplete")
    pairs = []

    def add(family, a, b):
        pairs.append({"dataset": a["dataset"], "family": family, "control": a["method"],
                      "treatment": b["method"], "delta": {m: b["unaccented"][m] - a["unaccented"][m]
                                                             for m in KEY_METRICS}})

    for (ds, models, reps, mode, lexical), row in core.items():
        if mode == "original":
            add("Qwen rewrite", row, core[ds, models, reps, "reformulated", lexical])
        if lexical is None:
            add("Thêm BM25", row, core[ds, models, reps, mode, "bm25"])
        if len(models) == 3:
            add("Thêm model thứ tư", row, core[ds, MODELS, reps, mode, lexical])
        target = {("raw",): [("Extraction thay raw", ("extraction",)),
                              ("Anchors thay raw", ("anchors",)),
                              ("Raw + extraction thay raw", ("raw", "extraction"))],
                  ("extraction",): [("Giữ thêm raw", ("raw", "extraction"))],
                  ("raw", "extraction"): [("Thêm anchors vào raw + extraction", REPS)],
                  ("extraction", "anchors"): [("Thêm raw vào extraction + anchors", REPS)]}
        for family, new_reps in target.get(reps, []):
            add(family, row, core[ds, models, new_reps, mode, lexical])
    summaries = []
    for ds in DATASETS:
        for family in dict.fromkeys(p["family"] for p in pairs):
            group = [p for p in pairs if p["dataset"] == ds and p["family"] == family]
            values = [p["delta"]["MRR@10"] for p in group]
            summaries.append({"dataset": ds, "family": family, "pairs": len(values),
                              "improved": sum(v > 1e-10 for v in values),
                              "tied": sum(abs(v) <= 1e-10 for v in values),
                              "harmed": sum(v < -1e-10 for v in values),
                              "median_delta": median(values), "min_delta": min(values), "max_delta": max(values)})
    return pairs, summaries


def collect(output):
    output.mkdir(parents=True, exist_ok=True)
    if (output / "report.json").exists():
        raise ValueError("completed report already exists; choose a new output")
    completion = load(FINAL / "completion.json")
    if completion["status"] != "SUCCEEDED" or completion["unique_quality_cases"] != 4231:
        raise ValueError("final campaign incomplete")
    for name, key in (("references.json", "references_sha256"), ("selected-methods.json", "selected_methods_sha256")):
        if sha256(FINAL / name) != completion[key]:
            raise ValueError("completion binding changed")
    paths = {(r["dataset"], r["method"]): Path(r["attempt"]) for r in load(FINAL / "references.json")}
    final_campaign = Path(load(FINAL / "process.json")["campaign"])
    for spec in load(FINAL / "selected-methods.json"):
        key = spec["dataset"], spec["id"]
        if key in paths:
            raise ValueError("overlapping completion segments")
        paths[key] = latest(final_campaign, spec)
    source = read_manifest(ORIGINAL)
    if set(paths) != {(s["dataset"], s["id"]) for s in source["methods"]}:
        raise ValueError("source and completed matrix differ")
    manifests, bindings, searches, input_hashes = {}, {}, {}, {}
    rows, summaries, audit = [], {}, []
    file_hash_checks = 0

    def context(path, ds):
        root = path.parents[4]
        if root not in manifests:
            manifests[root] = read_manifest(root)
            bindings[root] = load(root / "inputs.json")
            if manifests[root]["protocol"] != source["protocol"]:
                raise ValueError("segment search protocol differs")
        if (root, ds) not in searches:
            searches[root, ds] = FrozenSearch(bindings[root][ds])
        return root, searches[root, ds]

    for dataset in DATASETS:
        dataset_rows = []
        for spec in (s for s in source["methods"] if s["dataset"] == dataset):
            a, b = latest(ORIGINAL, spec), paths[dataset, spec["id"]]
            r = {"dataset": dataset, "method": spec["id"], "plan": spec["plan"], "spec": spec}
            for mode, path in (("accented", a), ("unaccented", b)):
                root, search = context(path, dataset)
                bound_spec = next(s for s in manifests[root]["methods"] if s["dataset"] == dataset and s["id"] == spec["id"])
                if bound_spec != spec or load(path / "execution.status.json")["status"] != "SUCCEEDED":
                    raise ValueError("method or status differs")
                hashes = load(path / "artifacts.sha256.json")
                for name in ("artifact.json.gz", "metrics.json", "timing.json"):
                    if sha256(path / name) != hashes[name]:
                        raise ValueError(f"artifact hash changed: {path / name}")
                    file_hash_checks += 1
                metrics = load(path / "metrics.json")
                r[mode] = {m: metrics[k] * 100 for m, k in METRICS.items()}
                if any(not 0 <= v <= 100 + 1e-9 for v in r[mode].values()):
                    raise ValueError("metric outside [0,100]")
                r[f"{mode}_attempt"] = str(path.resolve())
                r[f"{mode}_artifact_sha256"] = hashes["artifact.json.gz"]
            _, old = context(a, dataset)
            _, new = context(b, dataset)
            if new.dataset.questions != [remove_accents(q) for q in old.dataset.questions]:
                raise ValueError("query input perturbation differs")
            for field in ("contexts", "doc_ids", "gold_lists", "qids"):
                if getattr(old.dataset, field) != getattr(new.dataset, field):
                    raise ValueError(f"paired {field} changed")
            r["delta_accent"] = {m: r["unaccented"][m] - r["accented"][m] for m in METRICS}
            r["queries"] = len(new.dataset.qids)
            r["recovery"] = dataset == "UIT-ViQuAD" and spec["query_mode"] == "reformulated"
            dataset_rows.append(r)
        baseline = winners([r for r in dataset_rows if r["plan"] == "paper"], "unaccented")
        system = [r for r in dataset_rows if r["plan"] != "paper"]
        best = winners(system, "unaccented")
        best_qwen = winners([r for r in system if r["spec"]["query_mode"] == "reformulated"], "unaccented")
        if not any(r["method"] == PRIMARY for r in dataset_rows):
            raise ValueError("fixed system method missing")
        byid = {r["method"]: r for r in dataset_rows}
        selection = {r["method"] for r in dataset_rows if r["plan"] == "paper"} | {PRIMARY}
        envelopes = {}
        for mode in ("accented", "unaccented"):
            for group, candidates in (("baseline", [r for r in dataset_rows if r["plan"] == "paper"]), ("system", system)):
                for metric in KEY_METRICS:
                    ww = winners(candidates, mode, metric)
                    if metric == "MRR@10":
                        selection.update(r["method"] for r in ww)
                    envelopes[f"{mode}_{group}_{metric}"] = {"value": ww[0][mode][metric], "methods": [r["method"] for r in ww]}
        selection.update(r["method"] for r in best_qwen)
        rr_values, selected_artifacts = {}, {}
        for method in sorted(selection):
            row = byid[method]
            for mode in ("accented", "unaccented"):
                path = Path(row[f"{mode}_attempt"])
                root, search = context(path, dataset)
                artifact, _, _ = validate_result(path, row["spec"], manifests[root])
                query_mode = row["spec"]["query_mode"]
                if artifact.questions != search.queries(query_mode) or artifact.metadata["dataset_identity"] != search.identity:
                    raise ValueError("artifact queries/dataset differ")
                for field in ("contexts", "doc_ids", "gold_lists", "qids"):
                    if getattr(artifact, field) != getattr(search.dataset, field):
                        raise ValueError(f"artifact {field} differs")
                if query_mode == "reformulated" and (
                        artifact.original_questions != search.dataset.questions or
                        artifact.metadata["query_reformulation"] != search.reformulation):
                    raise ValueError("shared rewrite provenance differs")
                for filename, expected in artifact.metadata["input_file_hashes"].items():
                    if filename not in input_hashes:
                        input_hashes[filename] = sha256(filename)
                    if input_hashes[filename] != expected:
                        raise ValueError(f"source input changed: {filename}")
                audit.append({"dataset": dataset, "method": method, "mode": mode, "status": "PASS",
                              "attempt": str(path), "metrics_recomputed": True})
                if mode == "unaccented" and method in {baseline[0]["method"], PRIMARY, best[0]["method"]}:
                    rr_values[method] = per_query_metric(artifact.rankings, artifact.gold_lists, "MRR@10", num_docs=len(artifact.contexts))
                    selected_artifacts[method] = artifact
        comparisons = {}
        base_rr = rr_values[baseline[0]["method"]]
        for label, method in (("fixed", PRIMARY), ("best", best[0]["method"])):
            delta = rr_values[method] - base_rr
            art = selected_artifacts[method]
            positions = list(np.argsort(-delta, kind="stable")[:3]) + list(np.argsort(delta, kind="stable")[:3])
            comparisons[label] = {"method": method, "baseline": baseline[0]["method"],
                "wins": int(np.sum(delta > 1e-12)), "ties": int(np.sum(np.abs(delta) <= 1e-12)),
                "losses": int(np.sum(delta < -1e-12)), "examples": [
                    {"qid": art.qids[i], "input": new.dataset.questions[i],
                     "retrieval_query": art.questions[i], "baseline_rr10": float(base_rr[i]),
                     "system_rr10": float(rr_values[method][i]), "delta_pp": float(delta[i] * 100)}
                    for i in dict.fromkeys(int(v) for v in positions) if abs(delta[i]) > 1e-12]}
            if abs(float(delta.mean() * 100) - (byid[method]["unaccented"]["MRR@10"] - baseline[0]["unaccented"]["MRR@10"])) > 1e-8:
                raise ValueError("query-level and aggregate delta disagree")
        for r in dataset_rows:
            r["delta_baseline"] = {m: r["unaccented"][m] - baseline[0]["unaccented"][m] for m in METRICS}
        summaries[dataset] = {"queries": len(new.dataset.qids), "parents": len(new.dataset.doc_ids),
            "qrels_relevant_pairs": sum(len(set(g)) for g in new.dataset.gold_lists),
            "methods": len(dataset_rows), "plans": dict(Counter(r["plan"] for r in dataset_rows)),
            "baseline": [r["method"] for r in baseline], "fixed": PRIMARY,
            "best": [r["method"] for r in best], "best_qwen": [r["method"] for r in best_qwen],
            "envelopes": envelopes, "query_comparisons": comparisons,
            "accented_identity": old.identity, "unaccented_identity": new.identity}
        rows.extend(dataset_rows)
        checkpoint = {"rows": dataset_rows, "summary": summaries[dataset],
                      "audit": [a for a in audit if a["dataset"] == dataset],
                      "current_input_hashes": input_hashes}
        checkpoint_root = output / "collection-checkpoints"
        checkpoint_root.mkdir(exist_ok=True)
        (checkpoint_root / f"{dataset}.json").write_text(json.dumps(checkpoint, ensure_ascii=False))
        atomic_progress = {"last_dataset": dataset, "paired_methods": len(rows), "audited_artifacts": len(audit)}
        (output / "progress.json").write_text(json.dumps(atomic_progress, indent=2))
        print(dataset, len(dataset_rows), "paired methods PASS; audited:", len(selection) * 2, flush=True)
        selected_artifacts.clear()
        gc.collect()
    if len(rows) != 4231:
        raise ValueError("paired matrix count mismatch")
    pairs, effects = core_pairs(rows)
    paper_path = Path('.memory/papers/eacl-2026-110-v2/comparison-subset.csv')
    with paper_path.open(encoding="utf-8-sig") as stream:
        published = list(csv.DictReader(stream))
    report = {"created_at": datetime.now(timezone.utc).isoformat(),
        "classification": completion["classification"], "units": "percent; deltas in percentage points",
        "selection": "Inclusive MRR@10 winners; ties sorted by method ID for representative rows. Best-system/envelopes are exploratory test-selected, without significance claims.",
        "paired_methods": len(rows), "datasets": summaries, "rows": rows,
        "ablation_pairs": pairs, "ablation_summary": effects, "published_context": published,
        "protocol": source["protocol"], "sampling": source["config"]["sampling"],
        "query_recovery": load(FINAL / "query-recovery/recovery-policy.json"),
        "completion": {k: v for k, v in completion.items() if k != "generation_policy"},
        "source_files": {str(p.resolve()): sha256(p) for p in (FINAL / "completion.json", FINAL / "references.json",
                          FINAL / "selected-methods.json", paper_path)},
        "validation": {"all_pairs": "SUCCEEDED + exact method/protocol + artifact/metrics/timing SHA256 + paired inputs",
            "file_hash_checks": file_hash_checks, "selected_artifacts": audit, "current_input_hashes": input_hashes,
            "selected_checks": "recomputed metrics; exact query/shared rewrite metadata; corpus/qrels/qids; current input hashes",
            "dense_core_cells": 4200, "controlled_ablation_pairs": len(pairs)}}
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    flat = []
    for r in rows:
        s = r["spec"]
        v = {"dataset": r["dataset"], "method": r["method"], "plan": r["plan"],
             "query_mode": s["query_mode"], "models": "+".join(s["models"]),
             "representations": "+".join(s["representations"]), "lexical": s["lexical"] or "none",
             "queries": r["queries"], "recovery": r["recovery"]}
        for group in ("accented", "unaccented", "delta_accent", "delta_baseline"):
            v.update({f"{group}_{m}": value for m, value in r[group].items()})
        v.update({k: r[k] for k in ("accented_attempt", "unaccented_attempt", "accented_artifact_sha256", "unaccented_artifact_sha256")})
        flat.append(v)
    with (output / "paired-metrics.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    print("COMPLETE", len(rows), "pairs", len(audit), "audited artifacts", len(pairs), "controlled pairs", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    collect(parser.parse_args().output)
