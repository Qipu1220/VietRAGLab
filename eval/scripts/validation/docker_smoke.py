"""Exercise real Elasticsearch and local artifacts, without model downloads/API calls."""

from __future__ import annotations

import argparse
import tempfile
import uuid
from dataclasses import replace
from pathlib import Path

import numpy as np

from vietraglab.artifacts import RunArtifact, load_artifact, save_artifact
from vietraglab.data import RetrievalDataset
from vietraglab.metrics import evaluate
from vietraglab.retrieval import VectorStore, load_vector_store, retrieve, save_vector_store
from vietraglab.retrieval.elasticsearch import _client, build_bm25_index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elasticsearch-url", default="http://elasticsearch:9200")
    args = parser.parse_args()
    name = "vietraglab-smoke-" + uuid.uuid4().hex
    client = _client(args.elasticsearch_url, api_key_env=None, env_file=None)
    dataset = RetrievalDataset(
        questions=["học phí UIT"], contexts=["học phí UIT năm 2025", "thời tiết hôm nay"],
        gold_lists=[[0]], qids=["q0"], doc_ids=["tuition", "weather"],
    )
    options = dict(url=args.elasticsearch_url, index_name=name, k1=1.5, b=0.75, api_key_env=None, env_file=None)
    try:
        config = build_bm25_index(dataset, **options)
        build_bm25_index(dataset, **options)
        changed = replace(dataset, contexts=["nội dung thay đổi", dataset.contexts[1]])
        try:
            build_bm25_index(changed, **options)
        except RuntimeError:
            pass
        else:
            raise AssertionError("same-size wrong corpus was accepted")
        with tempfile.TemporaryDirectory() as directory:
            store = VectorStore(dataset, np.eye(2, dtype=np.float32), {"elasticsearch": config, "model_name": "synthetic"})
            save_vector_store(store, directory)
            store = load_vector_store(directory)
            ranks, scores = retrieve(
                store, dataset.questions, method="bm25", candidate_k=2, batch_size=1,
                elasticsearch_api_key_env=None, env_file=None,
            )
            if ranks != [[0, 1]]:
                raise AssertionError(f"unexpected ranking {ranks}")
            metrics = evaluate(ranks, dataset.gold_lists, ks=[1, 2], num_docs=2)
            if metrics["Recall@1"] != 1.0:
                raise AssertionError("expected Recall@1=1")
            artifact = RunArtifact(dataset.questions, dataset.contexts, dataset.gold_lists, dataset.qids,
                                   ranks, scores, {"method": "bm25"}, doc_ids=dataset.doc_ids)
            artifact_path = str(Path(directory) / "artifact.json.gz")
            save_artifact(artifact, artifact_path)
            if load_artifact(artifact_path) != artifact:
                raise AssertionError("artifact round-trip mismatch")
        print("Smoke passed: ES create/reuse/mismatch rejection, BM25, metrics and artifact round-trip.")
    finally:
        # Delete only this invocation's UUID-named fixture index, never a benchmark index.
        if client.indices.exists(index=name):
            client.indices.delete(index=name)
        client.close()


if __name__ == "__main__":
    main()
