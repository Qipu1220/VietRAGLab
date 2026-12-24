"""Independent numeric/source checks for the full paired HTML benchmark."""

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

METRICS = {"P@1": "Precision@1", "R@10": "Recall@10", "MRR@10": "MRR@10",
           "nDCG@10": "nDCG@10", "R@20": "Recall@20", "R@50": "Recall@50", "R@100": "Recall@100"}


def close(a, b):
    if not math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-9):
        raise ValueError(f"numeric mismatch: {a} != {b}")


def validate(root):
    data = json.loads((root / "report.json").read_text())
    rows = data["rows"]
    index = {(r["dataset"], r["method"]): r for r in rows}
    if len(index) != len(rows) or len(rows) != 4231 or len(data["datasets"]) != 10:
        raise ValueError("row coverage mismatch")
    cells = 0
    for r in rows:
        for mode in ("accented", "unaccented"):
            path = Path(r[f"{mode}_attempt"])
            if path.parent.name != r["method"] or path.parents[1].name != r["plan"] or path.parents[2].name != r["dataset"]:
                raise ValueError("source path belongs to a different row")
            metrics = json.loads((path / "metrics.json").read_text())
            for label, source in METRICS.items():
                close(r[mode][label], metrics[source] * 100)
                cells += 1
        baseline = index[r["dataset"], data["datasets"][r["dataset"]]["baseline"][0]]
        for m in METRICS:
            close(r["delta_accent"][m], r["unaccented"][m] - r["accented"][m])
            close(r["delta_baseline"][m], r["unaccented"][m] - baseline["unaccented"][m])
    for ds, s in data["datasets"].items():
        group = [r for r in rows if r["dataset"] == ds]
        if len(group) != s["methods"] or dict(Counter(r["plan"] for r in group)) != s["plans"]:
            raise ValueError("dataset plan counts mismatch")
        for key, candidates in (("baseline", [r for r in group if r["plan"] == "paper"]),
                                ("best", [r for r in group if r["plan"] != "paper"]),
                                ("best_qwen", [r for r in group if r["plan"] != "paper" and r["spec"]["query_mode"] == "reformulated"])):
            best = max(r["unaccented"]["MRR@10"] for r in candidates)
            expected = sorted(r["method"] for r in candidates if abs(r["unaccented"]["MRR@10"] - best) < 1e-10)
            if expected != s[key]:
                raise ValueError("MRR winner/tie mismatch")
        for comparison in s["query_comparisons"].values():
            if comparison["wins"] + comparison["ties"] + comparison["losses"] != s["queries"]:
                raise ValueError("query outcome counts differ")
    pairs = data["ablation_pairs"]
    if len(pairs) != 8920:
        raise ValueError("ablation pair count mismatch")
    for p in pairs:
        a, b = index[p["dataset"], p["control"]], index[p["dataset"], p["treatment"]]
        sa, sb = a["spec"], b["spec"]
        if p["family"] == "Qwen rewrite":
            if (sa["query_mode"], sb["query_mode"]) != ("original", "reformulated"):
                raise ValueError("wrong query pair")
            fields = ("models", "representations", "lexical", "fusion")
        elif p["family"] == "Thêm BM25":
            if sa["lexical"] is not None or sb["lexical"] != "bm25":
                raise ValueError("wrong BM25 pair")
            fields = ("models", "representations", "query_mode")
        elif p["family"] == "Thêm model thứ tư":
            if len(sa["models"]) != 3 or len(sb["models"]) != 4 or not set(sa["models"]) < set(sb["models"]):
                raise ValueError("wrong model-subset pair")
            fields = ("representations", "query_mode", "lexical", "fusion")
        else:
            if sa["representations"] == sb["representations"]:
                raise ValueError("representation intervention did not change representation")
            fields = ("models", "query_mode", "lexical", "fusion")
        if any(sa[f] != sb[f] for f in fields):
            raise ValueError("ablation changed a confounding field")
        for m, delta in p["delta"].items():
            close(delta, b["unaccented"][m] - a["unaccented"][m])
    with (root / "paired-metrics.csv").open(encoding="utf-8-sig") as stream:
        csv_rows = list(csv.DictReader(stream))
    if len(csv_rows) != 4231:
        raise ValueError("CSV row count mismatch")
    for r in csv_rows:
        source = index[r["dataset"], r["method"]]
        for group in ("accented", "unaccented", "delta_accent", "delta_baseline"):
            for metric in METRICS:
                close(r[f"{group}_{metric}"], source[group][metric])
    doc = (root / "index.html").read_text()
    embedded = re.search(r'id="report-data">([\s\S]*?)</script>', doc)
    if embedded is None or json.loads(embedded.group(1)) != data:
        raise ValueError("standalone HTML data differs from JSON")
    if re.search(r'<(?:script|link|img)[^>]+(?:src|href)=["\']https?://', doc, re.I):
        raise ValueError("HTML depends on remote assets")
    result = {"status": "PASS", "rows": 4231, "datasets": 10, "source_metric_cells": cells,
              "checked_delta_cells": 4231 * 14, "controlled_pairs": len(pairs),
              "checked_ablation_delta_cells": len(pairs) * 5, "csv_rows": len(csv_rows),
              "standalone_embedded_data_matches": True, "external_assets": False,
              "report_sha256": hashlib.sha256((root / "report.json").read_bytes()).hexdigest(),
              "html_sha256": hashlib.sha256((root / "index.html").read_bytes()).hexdigest()}
    (root / "independent-validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    validate(parser.parse_args().root)
