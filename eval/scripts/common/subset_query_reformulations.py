#!/usr/bin/env python3
"""Derive a validated reformulation artifact for a prepared query subset."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.query_formula import load_reformulations, reformulation_cache_key


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    dataset, _ = load_prepared_dataset(str(args.dataset_dir / "dataset.json.gz"))
    source = json.loads(args.source.read_text(encoding="utf-8"))
    records = source.get("queries")
    metadata = source.get("metadata")
    if source.get("version") != 4 or not isinstance(records, list) or not isinstance(metadata, dict):
        raise SystemExit("source is not a supported reformulation artifact")

    by_qid = {record.get("qid"): record for record in records if isinstance(record, dict)}
    selected = []
    for qid, question in zip(dataset.qids, dataset.questions):
        record = by_qid.get(qid)
        if record is None or record.get("original_query") != question:
            raise SystemExit(f"source reformulation does not match prepared query {qid!r}")
        selected.append(dict(record))

    identity = dataset_fingerprints(dataset)
    derived_metadata = dict(metadata)
    derived_metadata.update({
        "dataset_identity": identity,
        "cache_key": reformulation_cache_key(identity, str(metadata.get("model") or "")),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "api_usage_current": {},
        "derived_from": str(args.source),
        "derived_query_count": len(selected),
    })
    payload = {"version": 4, "metadata": derived_metadata, "queries": selected}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    load_reformulations(
        str(args.output), dataset.questions, dataset.qids,
        dataset_identity=identity, expected_model=str(metadata.get("model") or ""),
    )
    print(f"derived {len(selected)} reformulations from {args.source} -> {args.output}")


if __name__ == "__main__":
    main()
