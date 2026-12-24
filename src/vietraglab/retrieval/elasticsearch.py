"""Elasticsearch BM25 index and scoring for the lexical retrieval backend."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from ..data import RetrievalDataset

_INDEX_NAME = re.compile(r"[a-z0-9][a-z0-9._-]*$")


def _read_env_value(env_name: str, env_file: Optional[str]) -> Optional[str]:
    value = os.environ.get(env_name)
    if value:
        return value.strip()
    if env_file:
        source = Path(env_file)
        if source.exists():
            for raw_line in source.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[7:].lstrip()
                if "=" not in line:
                    continue
                name, candidate = line.split("=", 1)
                if name.strip() == env_name:
                    return candidate.strip().strip('"').strip("'")
    return None


def _client(url: str, *, api_key_env: Optional[str], env_file: Optional[str]):
    try:
        from elasticsearch import Elasticsearch
    except ImportError as exc:
        raise RuntimeError("Elasticsearch BM25 requires: uv sync --extra elasticsearch") from exc
    api_key = _read_env_value(api_key_env, env_file) if api_key_env else None
    client = Elasticsearch(url, api_key=api_key) if api_key else Elasticsearch(url)
    if not client.ping():
        raise RuntimeError(f"could not reach Elasticsearch at {url!r}")
    return client


def build_bm25_index(
    dataset: RetrievalDataset,
    *,
    url: str,
    index_name: str,
    k1: float,
    b: float,
    api_key_env: Optional[str] = "ELASTICSEARCH_API_KEY",
    env_file: Optional[str] = ".env",
) -> Dict[str, object]:
    """Create or reuse one Elasticsearch index for the frozen benchmark corpus."""
    if not _INDEX_NAME.fullmatch(index_name) or index_name[0] in "_-+":
        raise ValueError("Elasticsearch index name must be lowercase and contain only a-z, 0-9, ., _ or -")
    if k1 <= 0 or not 0 <= b <= 1:
        raise ValueError("BM25 requires k1 > 0 and 0 <= b <= 1")
    client = _client(url, api_key_env=api_key_env, env_file=env_file)
    if client.indices.exists(index=index_name):
        count = int(client.count(index=index_name)["count"])
        if count != len(dataset.contexts):
            raise RuntimeError(
                f"Elasticsearch index {index_name!r} already has {count} documents, expected {len(dataset.contexts)}. "
                "Choose a new index name instead of overwriting an existing corpus."
            )
        _validate_existing_index(client, dataset, index_name=index_name, k1=k1, b=b)
    else:
        client.indices.create(
            index=index_name,
            settings={"similarity": {"vietraglab_bm25": {"type": "BM25", "k1": k1, "b": b}}},
            mappings={
                "properties": {
                    "doc_id": {"type": "keyword"},
                    "text": {"type": "text", "analyzer": "standard", "similarity": "vietraglab_bm25"},
                }
            },
        )
        from elasticsearch.helpers import bulk

        bulk(
            client,
            (
                {
                    "_index": index_name,
                    "_id": str(position),
                    "_source": {"doc_id": doc_id, "text": text},
                }
                for position, (doc_id, text) in enumerate(zip(dataset.doc_ids, dataset.contexts))
            ),
        )
        client.indices.refresh(index=index_name)
    return {"url": url, "index_name": index_name, "k1": k1, "b": b, "analyzer": "standard"}


def validate_bm25_index(
    dataset: RetrievalDataset,
    *,
    url: str,
    index_name: str,
    k1: float,
    b: float,
    api_key_env: Optional[str] = "ELASTICSEARCH_API_KEY",
    env_file: Optional[str] = ".env",
) -> None:
    """Read-only verification before a benchmark reuses an existing BM25 index."""
    client = _client(url, api_key_env=api_key_env, env_file=env_file)
    if not client.indices.exists(index=index_name):
        raise RuntimeError(f"Elasticsearch index {index_name!r} does not exist; create it before retrieval")
    count = int(client.count(index=index_name)["count"])
    if count != len(dataset.contexts):
        raise RuntimeError(f"Elasticsearch index {index_name!r} has {count} documents, expected {len(dataset.contexts)}")
    _validate_existing_index(client, dataset, index_name=index_name, k1=k1, b=b)


def _validate_existing_index(client, dataset: RetrievalDataset, *, index_name: str, k1: float, b: float) -> None:
    """Verify actual configuration and position-to-document mapping before reuse."""
    message = (
        f"Elasticsearch index {index_name!r} does not match the requested corpus or BM25 configuration. "
        "Choose a new index name instead of overwriting an existing corpus."
    )
    mappings = client.indices.get_mapping(index=index_name)
    settings = client.indices.get_settings(index=index_name)
    # Require one concrete index: aliases spanning indexes cannot preserve our integer IDs.
    if len(mappings) != 1 or set(mappings) != set(settings):
        raise RuntimeError(message)
    concrete = next(iter(mappings))
    text_field = mappings[concrete].get("mappings", {}).get("properties", {}).get("text", {})
    similarity = settings[concrete].get("settings", {}).get("index", {}).get("similarity", {}).get("vietraglab_bm25", {})
    try:
        matches = (
            text_field.get("type") == "text"
            and text_field.get("analyzer") == "standard"
            and text_field.get("similarity") == "vietraglab_bm25"
            and similarity.get("type") == "BM25"
            and float(similarity.get("k1", "nan")) == k1
            and float(similarity.get("b", "nan")) == b
        )
    except (TypeError, ValueError):
        matches = False
    if not matches:
        raise RuntimeError(message)
    # Read stored documents, not just a declared fingerprint: this also detects edits
    # made outside VietRAGLab and supports verifying older indexes without metadata.
    for start in range(0, len(dataset.contexts), 256):
        positions = range(start, min(start + 256, len(dataset.contexts)))
        ids = [str(position) for position in positions]
        documents = client.mget(index=concrete, body={"ids": ids}).get("docs", [])
        if len(documents) != len(ids):
            raise RuntimeError(message)
        for position, document in zip(positions, documents):
            source = document.get("_source", {})
            if (
                document.get("found") is not True
                or document.get("_id") != str(position)
                or source.get("doc_id") != dataset.doc_ids[position]
                or source.get("text") != dataset.contexts[position]
            ):
                raise RuntimeError(message)


def bm25_scores(
    questions: List[str],
    contexts: List[str],
    *,
    url: str,
    index_name: str,
    api_key_env: Optional[str] = "ELASTICSEARCH_API_KEY",
    env_file: Optional[str] = ".env",
) -> np.ndarray:
    """Return an all-document score matrix with Elasticsearch BM25 scores."""
    client = _client(url, api_key_env=api_key_env, env_file=env_file)
    scores = np.zeros((len(questions), len(contexts)), dtype=np.float64)
    for query_index, question in enumerate(questions):
        response = client.search(
            index=index_name,
            size=len(contexts),
            track_total_hits=False,
            query={"match": {"text": {"query": question}}},
        )
        for hit in response["hits"]["hits"]:
            scores[query_index, int(hit["_id"])] = float(hit["_score"])
    return scores
