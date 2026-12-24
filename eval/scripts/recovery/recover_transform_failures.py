#!/usr/bin/env python3
"""Promote newly valid quarantined transform responses back into the cache."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from vietraglab.data import load_prepared_dataset
from vietraglab.transformations.models import SourceDocument
from vietraglab.transformations.profiles import get_profile
from vietraglab.transformations.runner import ResponseCache
from vietraglab.transformations.validation import canonicalize_payload

_REJECTED_NAME = re.compile(r"^(?P<key>[0-9a-f]+)-attempt-(?P<attempt>\d+)\.json$")


def _failure_ids(path: Path) -> set[str]:
    if not path.is_file():
        raise FileNotFoundError(f"failure report does not exist: {path}")
    result: set[str] = set()
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON on {path}:{line_number}") from exc
            parent_doc_id = row.get("parent_doc_id")
            if not isinstance(parent_doc_id, str) or not parent_doc_id:
                raise ValueError(f"missing parent_doc_id on {path}:{line_number}")
            result.add(parent_doc_id)
    return result


def _latest_rejections(directory: Path, failure_ids: set[str]) -> dict[str, tuple[int, Path, dict[str, Any]]]:
    latest: dict[str, tuple[int, Path, dict[str, Any]]] = {}
    for path in sorted(directory.glob("*-attempt-*.json")):
        match = _REJECTED_NAME.fullmatch(path.name)
        if match is None:
            continue
        value = json.loads(path.read_text(encoding="utf-8"))
        response = value.get("response")
        if not isinstance(response, dict) or response.get("source_id") not in failure_ids:
            continue
        key = match.group("key")
        attempt = int(match.group("attempt"))
        previous = latest.get(key)
        if previous is None or attempt > previous[0]:
            latest[key] = (attempt, path, response)
    return latest


def recover_failures(
    *,
    dataset_name: str,
    prepared_dataset: Path,
    cache_dir: Path,
    failure_report: Path,
    dry_run: bool = False,
) -> dict[str, Any]:
    dataset, _ = load_prepared_dataset(str(prepared_dataset))
    sources = {
        doc_id: SourceDocument(dataset_name, doc_id, text, source_file=str(prepared_dataset.resolve()))
        for doc_id, text in zip(dataset.doc_ids, dataset.contexts)
    }
    failed_ids = _failure_ids(failure_report)
    unknown = failed_ids - sources.keys()
    if unknown:
        raise ValueError(f"failure report contains unknown source IDs: {sorted(unknown)[:5]}")

    rejected_dir = cache_dir / "rejected"
    latest = _latest_rejections(rejected_dir, failed_ids)
    cache = ResponseCache(cache_dir)
    promoted: set[str] = set()
    still_invalid: dict[str, str] = {}
    profile = get_profile(dataset_name)

    for key, (_, _, response) in sorted(latest.items()):
        source_id = str(response["source_id"])
        try:
            canonicalize_payload(response, sources[source_id], profile)
        except (TypeError, ValueError) as exc:
            still_invalid[source_id] = str(exc)
            continue
        if not dry_run:
            cache.put(key, response)
        promoted.add(source_id)

    missing_rejection = failed_ids - promoted - still_invalid.keys()
    retry_ids = sorted((failed_ids - promoted) | set(still_invalid))
    return {
        "dataset": dataset_name,
        "dry_run": dry_run,
        "failed_documents": len(failed_ids),
        "latest_quarantined_responses": len(latest),
        "promoted_documents": len(promoted),
        "retry_documents": len(retry_ids),
        "retry_parent_doc_ids": retry_ids,
        "still_invalid": dict(sorted(still_invalid.items())),
        "missing_quarantined_response": sorted(missing_rejection),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Revalidate the latest quarantined response for each failed transform document. "
            "Responses that now pass schema and evidence-offset validation are promoted to the normal cache; "
            "the next transform run retries only the remaining failures."
        ),
    )
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--prepared-dataset", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--failure-report", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    failure_report = args.failure_report or args.cache_dir / "last-failures.jsonl"
    result = recover_failures(
        dataset_name=args.dataset,
        prepared_dataset=args.prepared_dataset,
        cache_dir=args.cache_dir,
        failure_report=failure_report,
        dry_run=args.dry_run,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
