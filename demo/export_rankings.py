"""Write a compact, text-free copy of the saved data for release with the source code.

Usage: uv run python export_rankings.py     (needs the full export, source_data/ and cache/)
Output: rankings/<dataset>.json.gz (query IDs, row numbers in the ViRE file, relevant documents, the top 100
document IDs of each configuration and the target chunk length of each document).
"""
import collections
import gzip
import json
import os

import core
import server
from supplementary import chunk_targets

CONFIGS = [config for _, config in {**server.LIVE, **server.SAVED}.values() if config]


def source_rows(dataset, queries):
    """Row number of each query in the source file, matching IDs the way core.load_corpus does."""
    source = core.read_source(dataset)
    by_question = collections.defaultdict(list)
    for i, row in enumerate(source):
        by_question[row["question"].strip()].append(i)
    out = []
    for qid, p in queries.items():
        rows = by_question[p["input"].strip()]
        same_id = [i for i in rows
                   if qid in (str(i), source[i].get("qid"), source[i].get("id")) or qid.endswith(f"#source-row-{i}")]
        preferred = [i for i in same_id if source[i].get("doc_id") in p["gold"]] or same_id or rows
        out.append(preferred[0])
    return out


def main():
    os.makedirs(core.RANKINGS, exist_ok=True)
    runs = core.list_runs()
    for dataset in core.DATASETS:
        predictions = {c: core.load_predictions(runs[dataset, c]) for c in CONFIGS}
        queries = predictions["p1-bm25"]
        doc_ids = core.load_index(dataset)["doc_ids"].tolist()
        targets, _ = chunk_targets(core.Units.load(dataset, doc_ids))
        data = {"id": list(queries), "row": source_rows(dataset, queries), "gold": [p["gold"] for p in queries.values()],
                "rankings": {c: [predictions[c][qid]["pred"] for qid in queries] for c in CONFIGS},
                "chunk_target_length": dict(zip(doc_ids, targets))}
        path = os.path.join(core.RANKINGS, dataset + ".json.gz")
        with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
            f.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode())
        print(dataset, len(queries), os.path.getsize(path) // 1000, "KB", flush=True)


if __name__ == "__main__":
    main()
