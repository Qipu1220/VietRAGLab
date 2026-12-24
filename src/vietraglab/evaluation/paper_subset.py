"""Freeze paper-style pair subsets without encoding or generating any assets."""

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

from ..data import RetrievalDataset, _read_qrels, dataset_fingerprints, load_prepared_dataset, save_dataset
from .campaign_progress import atomic_json
from .experiment_matrix import DATASETS

UPSTREAM_COMMIT = "3b2b81b9ebf70556d432c4e48a92c49f0afaace8"
SOURCES = {
    "CSConDa": "CSConDa.csv", "EduCoQA": "EduCoQA.csv", "VlogQA": "VlogQA_2.csv",
    "ViRe4MRC": "ViRe4MRC_v2.csv", "ViRHE4QA": "ViRHE4QA_v2.csv", "ALQAC": "ALQAC.csv",
    "ZaloLegalQA": "ZaloLegalQA/dataset.csv", "ViNewsQA": "ViNewsQA.csv",
    "ViMedAQA": "ViMedAQA_v2.csv", "UIT-ViQuAD": "UIT-ViQuAD2.csv",
}


def normalization_key(text):
    """Upstream default dedup key, preserving case and emoji in actual text."""
    text = re.sub(r"[\x00-\x1f\x7f]", "", unicodedata.normalize("NFKC", text))
    for char in ("\u200b", "\u200c", "\u200d", "\ufeff"):
        text = text.replace(char, "")
    return re.sub(r"\s+", " ", text.strip())


def sample_pair_indices(contexts, maximum=1000, seed=42):
    """Pandas sample(frac=1, random_state=seed) uses RandomState.choice.

    Keep first row per normalized context in shuffled order, then fill from
    remaining shuffled rows when unique contexts do not meet the target.
    """
    if maximum <= 0 or not contexts:
        raise ValueError("positive sample size and non-empty contexts required")
    order = np.random.RandomState(seed).choice(len(contexts), len(contexts), replace=False).tolist()
    unique, remainder, seen = [], [], set()
    for i in order:
        key = normalization_key(contexts[i])
        if key in seen:
            remainder.append(i)
        else:
            seen.add(key)
            unique.append(i)
    return (unique + remainder)[:min(maximum, len(contexts))]


def freeze_subset(dataset, source_root, output_root, *, maximum=1000, seed=42):
    """Preserve source row IDs and native parent IDs, and never invent golds."""
    import tiktoken

    source_root, output_root = Path(source_root), Path(output_root)
    source = source_root / SOURCES[dataset]
    csv.field_size_limit(16 * 1024 * 1024)
    encoding = tiktoken.encoding_for_model("text-embedding-3-large")
    rows, parent_ids, raw_parent_keys = [], {}, {}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for source_row, value in enumerate(csv.DictReader(stream)):
            value = {k.lower().strip(): v for k, v in value.items()}
            query, text = value.get("question"), value.get("context")
            # Match the upstream dropna condition; retain whitespace in text.
            if query is None or text is None or query == "" or text == "":
                continue
            supplied = (value.get("doc_id") or "").strip()
            raw_key = supplied or text.strip()
            if raw_key not in parent_ids:
                parent_ids[raw_key] = supplied or f"doc-{len(parent_ids):06d}"
            tokens = encoding.encode(text)
            truncated = len(tokens) > 8192
            if truncated:
                text = encoding.decode(tokens[:8192])
            item = {"source_row": source_row, "source_qid": (value.get("qid") or str(source_row)).strip(),
                    "question": query, "context": text, "parent_id": parent_ids[raw_key],
                    "upstream_truncated": truncated}
            rows.append(item)
            raw_parent_keys[item["parent_id"]] = normalization_key(text)
    selected = sample_pair_indices([r["context"] for r in rows], maximum, seed)
    picked = [rows[i] for i in selected]
    parents, contexts, parent_positions, normalized_positions = [], [], {}, {}
    for row in picked:
        key = normalization_key(row["context"])
        if key not in normalized_positions:
            normalized_positions[key] = len(contexts)
            parents.append(row["parent_id"])
            contexts.append(row["context"])
        parent_positions[row["parent_id"]] = normalized_positions[key]
    qrels_path = source_root / "ZaloLegalQA/all.jsonl" if dataset == "ZaloLegalQA" else None
    qrels = _read_qrels(str(qrels_path), qid_col="query-id", docid_col="corpus-id", rel_col="score") if qrels_path else None
    golds, missing = [], []
    for row in picked:
        if qrels is None:
            golds.append([parent_positions[row["parent_id"]]])
        else:
            expected = qrels.get(row["source_qid"], [])
            gold = sorted({normalized_positions[raw_parent_keys[p]] for p in expected
                           if p in raw_parent_keys and raw_parent_keys[p] in normalized_positions})
            golds.append(gold)
            if not gold:
                missing.append({"source_row": row["source_row"], "source_qid": row["source_qid"],
                                "expected_positive_ids": expected})
    multiplicities = Counter(r["source_qid"] for r in picked)
    qids = [r["source_qid"] if multiplicities[r["source_qid"]] == 1 else
            f"{r['source_qid']}#source-row-{r['source_row']}" for r in picked]
    metadata = {"dataset": dataset, "source_csv": str(source), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "sampling_algorithm": "upstream-pandas-randomstate-prefer-unique", "upstream_commit": UPSTREAM_COMMIT,
                "max_pairs": maximum, "sample_seed": seed, "prefer_unique": True, "dedup": True,
                "corpus_scope": "sampled-pairs", "upstream_context_token_limit": 8192,
                "selected_source_rows": [r["source_row"] for r in picked], "source_qids": [r["source_qid"] for r in picked],
                "num_source_pairs": len(rows), "num_queries": len(picked), "num_documents": len(contexts),
                "truncated_selected_contexts": sum(r["upstream_truncated"] for r in picked),
                "paper_sample_identity_verified": False,
                "qrels_policy": "remap explicit positives; no identity fallback for missing external judgments"}
    if qrels_path is not None:
        metadata.update(source_qrels=str(qrels_path), source_qrels_sha256=hashlib.sha256(qrels_path.read_bytes()).hexdigest())
    output = output_root / dataset
    output.mkdir(parents=True, exist_ok=True)
    if missing:
        if (output / "manifest.json").exists() and json.loads((output / "manifest.json").read_text()) != metadata:
            raise ValueError("existing sample differs; preserve it and use a new output root")
        atomic_json(output / "execution.status.json", {"status": "BLOCKED", "stage": "sample-qrels-validation",
                    "missing_positive_queries": missing, "note": "upstream identity fallback is not applied"})
        atomic_json(output / "manifest.json", metadata)
        return metadata, "BLOCKED"
    prepared = RetrievalDataset([r["question"] for r in picked], contexts, golds, qids, parents)
    metadata.update(dataset_fingerprints(prepared))
    if (output / "manifest.json").exists() and json.loads((output / "manifest.json").read_text()) != metadata:
        raise ValueError("existing sample differs; preserve it and use a new output root")
    if (output / "dataset.json.gz").exists():
        existing, existing_meta = load_prepared_dataset(str(output / "dataset.json.gz"))
        if existing != prepared or existing_meta != metadata:
            raise ValueError("existing frozen sample was modified; preserve invalid evidence")
    else:
        save_dataset(prepared, str(output / "dataset.json.gz"), metadata=metadata)
    atomic_json(output / "manifest.json", metadata)
    atomic_json(output / "execution.status.json", {"status": "SUCCEEDED", "stage": "sample-freeze",
                "note": "sample prepared only; no retrieval/embedding execution"})
    return metadata, "SUCCEEDED"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path("eval/datasets"))
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--max-pairs", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dataset", choices=DATASETS)
    args = parser.parse_args(argv)
    failed = False
    for name in (args.dataset,) if args.dataset else DATASETS:
        meta, status = freeze_subset(name, args.source_root, args.output_root, maximum=args.max_pairs, seed=args.seed)
        print(json.dumps({"dataset": name, "status": status, "queries": meta["num_queries"], "documents": meta["num_documents"]}))
        failed |= status != "SUCCEEDED"
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
