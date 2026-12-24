"""Read-only paired quality export; run with the frozen continuation PYTHONPATH."""

import argparse
import csv
import html
import json
from datetime import datetime, timezone
from pathlib import Path

from vietraglab.evaluation.experiment_campaign import read_manifest, validate_result
from vietraglab.evaluation.experiment_matrix import DATASETS
from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
from vietraglab.evaluation.unaccented_campaign import remove_accents

BASE = Path("eval/outputs/campaigns")
ORIGINAL = BASE / "retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality"
INITIAL = BASE / "retrieval-ablation-paper-q1000-pyvi-unaccented-2026-11-12"
CONTINUATION = BASE / "retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13"
JOB = Path("eval/outputs/jobs/pyvi-unaccented-kernel-continuation-2026-11-13")
PRIMARY = "p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25"
METRICS = {"Precision@1": "P@1", "Recall@10": "R@10", "MRR@10": "MRR@10",
           "nDCG@10": "nDCG@10", "Recall@20": "R@20", "Recall@50": "R@50", "Recall@100": "R@100"}


def attempt(root, row):
    paths = sorted((root / "datasets" / row["dataset"] / row["plan"] / row["id"]).glob("attempt-*"))
    if paths and json.loads((paths[-1] / "execution.status.json").read_text())["status"] == "SUCCEEDED":
        return paths[-1]
    raise ValueError(f"missing successful result: {root} {row['dataset']} {row['id']}")


def table(headers, rows):
    return "<table><thead><tr>" + "".join(f"<th>{html.escape(str(c))}</th>" for c in headers) + \
        "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>"


def export(output, datasets=("CSConDa", "EduCoQA")):
    output.mkdir(parents=True, exist_ok=False)
    manifests = {root: read_manifest(root) for root in (ORIGINAL, INITIAL, CONTINUATION)}
    source = manifests[ORIGINAL]
    for manifest in manifests.values():
        if manifest["methods"] != source["methods"] or manifest["protocol"] != source["protocol"]:
            raise ValueError("source matrix/protocol differs")
    references = {(r["dataset"], r["method"]): r for r in json.loads((JOB / "previous-results.json").read_text())}
    old_bindings = json.loads((ORIGINAL / "inputs.json").read_text())
    new_bindings = json.loads((JOB / "assets.json").read_text())
    rows, summaries, checked, audit = [], {}, {}, []
    for dataset in datasets:
        old_search, new_search = FrozenSearch(old_bindings[dataset]), FrozenSearch(new_bindings[dataset])
        if new_search.dataset.questions != [remove_accents(q) for q in old_search.dataset.questions]:
            raise ValueError("query perturbation differs")
        for field in ("contexts", "doc_ids", "gold_lists", "qids"):
            if getattr(old_search.dataset, field) != getattr(new_search.dataset, field):
                raise ValueError(f"paired {field} changed")
        dataset_rows = []
        for spec in source["methods"]:
            if spec["dataset"] != dataset:
                continue
            ref = references.get((dataset, spec["id"]))
            root = INITIAL if ref else CONTINUATION
            paths = [attempt(ORIGINAL, spec), attempt(root, spec)]
            values, hashes = [], []
            for path in paths:
                manifest_hashes = json.loads((path / "artifacts.sha256.json").read_text())
                for name in ("artifact.json.gz", "metrics.json", "timing.json"):
                    if sha256(path / name) != manifest_hashes[name]:
                        raise ValueError(f"hash mismatch: {path / name}")
                hashes.append(manifest_hashes["artifact.json.gz"])
                values.append(json.loads((path / "metrics.json").read_text()))
            if ref and hashes[1] != ref["artifact_sha256"]:
                raise ValueError("prior reference hash differs")
            row = {"dataset": dataset, "plan": spec["plan"], "method": spec["id"],
                   "query_mode": spec["query_mode"], "models": "+".join(spec["models"]),
                   "representations": "+".join(spec["representations"]),
                   "lexical": spec["lexical"] or "none", "queries": len(new_search.dataset.qids),
                   "accented_attempt": str(paths[0].resolve()), "unaccented_attempt": str(paths[1].resolve()),
                   "accented_artifact_sha256": hashes[0], "unaccented_artifact_sha256": hashes[1]}
            for key, label in METRICS.items():
                row[f"accented_{label}_percent"] = values[0][key] * 100
                row[f"unaccented_{label}_percent"] = values[1][key] * 100
                row[f"delta_{label}_pp"] = (values[1][key] - values[0][key]) * 100
            dataset_rows.append(row)
        expected = sum(s["dataset"] == dataset for s in source["methods"])
        if len(dataset_rows) != expected:
            raise ValueError(f"incomplete dataset: {dataset}")
        selected = {r["method"] for r in dataset_rows if r["plan"] == "paper"} | {PRIMARY}
        winners = {}
        for group in ("paper", "system"):
            group_rows = [r for r in dataset_rows if (r["plan"] == "paper") == (group == "paper")]
            for mode in ("accented", "unaccented"):
                key = f"{mode}_MRR@10_percent"
                best = max(r[key] for r in group_rows)
                tied = [r["method"] for r in group_rows if abs(r[key] - best) < 1e-10]
                winners[f"{group}_{mode}"] = {"MRR@10_percent": best, "methods": tied}
                selected.update(tied)
        for row in dataset_rows:
            if row["method"] not in selected:
                continue
            spec = next(s for s in source["methods"] if s["dataset"] == dataset and s["id"] == row["method"])
            for mode, search in (("accented", old_search), ("unaccented", new_search)):
                path = Path(row[f"{mode}_attempt"])
                root = ORIGINAL if mode == "accented" else INITIAL if (dataset, row["method"]) in references else CONTINUATION
                artifact, _, _ = validate_result(path, spec, manifests[root])
                if artifact.questions != search.queries(spec["query_mode"]):
                    raise ValueError("artifact query text differs from validated shared query")
                if artifact.metadata["dataset_identity"] != search.identity:
                    raise ValueError("artifact dataset/corpus identity differs")
                if spec["query_mode"] == "reformulated" and artifact.original_questions != search.dataset.questions:
                    raise ValueError("artifact rewrite input differs")
                for field in ("contexts", "doc_ids", "gold_lists", "qids"):
                    if getattr(artifact, field) != getattr(search.dataset, field):
                        raise ValueError(f"artifact {field} differs")
                for filename, expected in artifact.metadata["input_file_hashes"].items():
                    if filename not in checked:
                        checked[filename] = sha256(filename)
                    if checked[filename] != expected:
                        raise ValueError(f"input changed: {filename}")
                audit.append({"dataset": dataset, "method": row["method"], "mode": mode,
                              "attempt": str(path), "status": "PASS", "metrics_recomputed": True})
        summaries[dataset] = {"successful_methods": len(dataset_rows), "queries": len(new_search.dataset.qids),
                              "parents": len(new_search.dataset.doc_ids), "winners": winners}
        rows.extend(dataset_rows)
        print(dataset, "PASS", len(dataset_rows), "paired methods; selected artifact/metric/provenance validation complete", flush=True)
    with (output / "paired-metrics.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "scope": "sampled observational retrieval-only; no rerank",
              "units": "percent and percentage points", "paired_methods": len(rows), "datasets": summaries,
              "selection": "inclusive MRR@10 winners, exploratory test-set selection; not significance testing",
              "validation": {"all_pairs": "successful status; artifact/metrics/timing SHA256",
                             "selected_table_rows": "metrics recomputed; corpus/qrels/query identities; current source file hashes; validated Qwen queries",
                             "audited_artifacts": audit, "input_hashes": checked}, "rows": rows}
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    body = [f"<h1>Unaccented query benchmark: {html.escape(', '.join(datasets))}</h1>",
            "<p>Every case of each selected dataset is complete. PyVi removes accents from the input before Qwen; corpus, qrels, sample and configurations are unchanged. "
            "Sampled, observational, retrieval-only; no reranking. Scores in %, deltas in percentage points. "
            "Compared with the local accented rerun, not the published numbers of the paper. Timing is not merged across the two kernels.</p>",
            f'<p><a href="paired-metrics.csv">Download all {len(rows)} configuration pairs (CSV)</a> · <a href="report.json">Provenance and checks</a></p>']
    for dataset in summaries:
        rr = [r for r in rows if r["dataset"] == dataset]
        body.append(f"<h2>{dataset}: {summaries[dataset]['queries']} query, {summaries[dataset]['parents']} parent</h2>")
        body.append("<h3>Baseline: MRR@10, same configuration with and without accents</h3>")
        body.append(table(["Method", "Accented", "Unaccented", "Delta (pp)"],
                          [[r["method"], *[f"{r[k]:.2f}" for k in ("accented_MRR@10_percent", "unaccented_MRR@10_percent", "delta_MRR@10_pp")]]
                           for r in rr if r["plan"] == "paper"]))
        chosen = {PRIMARY} | set(summaries[dataset]["winners"]["system_accented"]["methods"]) | set(summaries[dataset]["winners"]["system_unaccented"]["methods"])
        body.append("<h3>System: fixed configuration and MRR winners (winners are exploratory)</h3>")
        body.append(table(["Method", "MRR accented", "MRR unaccented", "Delta (pp)", "P@1 unaccented", "R@10 unaccented", "nDCG@10 unaccented", "R@20 unaccented"],
            [[r["method"], *[f"{r[k]:.2f}" for k in ("accented_MRR@10_percent", "unaccented_MRR@10_percent", "delta_MRR@10_pp", "unaccented_P@1_percent", "unaccented_R@10_percent", "unaccented_nDCG@10_percent", "unaccented_R@20_percent")]] for r in rr if r["method"] in chosen]))
        body.append(f'<details><summary>All {len(rr)} cases, sorted by unaccented MRR@10</summary>')
        body.append(table(["Method", "P@1", "R@10", "MRR@10", "nDCG@10", "R@20", "Delta MRR (pp)"],
            [[r["method"], *[f"{r[f'unaccented_{m}_percent']:.2f}" for m in ("P@1", "R@10", "MRR@10", "nDCG@10", "R@20")], f"{r['delta_MRR@10_pp']:.2f}"] for r in sorted(rr, key=lambda r: -r["unaccented_MRR@10_percent"])]))
        body.append("</details>")
    document = '<!doctype html><html lang="vi"><meta charset="utf-8"><title>PyVi benchmark</title><style>body{font:15px system-ui;margin:32px;color:#172033}table{border-collapse:collapse;margin:16px 0;width:100%}th,td{padding:9px;border-bottom:1px solid #ddd;text-align:right}th:first-child,td:first-child{text-align:left;overflow-wrap:anywhere}th{background:#edf2fa}p{max-width:1100px;line-height:1.6}summary{cursor:pointer}h2{margin-top:36px}</style>' + "\n".join(body) + "</html>"
    (output / "index.html").write_text(document)
    print("Report:", output.resolve(), "audited_artifacts:", len(audit), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--datasets", nargs="+", choices=DATASETS, default=["CSConDa", "EduCoQA"])
    args = parser.parse_args()
    if len(set(args.datasets)) != len(args.datasets):
        parser.error("duplicate dataset")
    export(args.output, args.datasets)
