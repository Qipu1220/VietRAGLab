import csv
import os
import tempfile
import unittest

import numpy as np

from vietraglab.artifacts import RunArtifact, load_artifact, save_artifact
from vietraglab.data import load_dataset, load_prepared_dataset, load_qa_corpus_dataset, save_dataset
from vietraglab.metrics import evaluate
from vietraglab.rerank import load_api_key, rerank, rerank_by_query
from vietraglab.retrieval import (
    VectorStore,
    bm25_scores,
    bm25_top_scores,
    load_vector_store,
    rankings_from_scores,
    save_vector_store,
)


class VietRAGLabTests(unittest.TestCase):
    def test_csv_loader_deduplicates_and_preserves_multi_gold(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "pairs.csv")
            with open(path, "w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=("qid", "question", "context"))
                writer.writeheader()
                writer.writerows([
                    {"qid": "q1", "question": "hoi a", "context": "tai lieu A"},
                    {"qid": "q1", "question": "hoi a", "context": "tai lieu B"},
                    {"qid": "q2", "question": "hoi b", "context": "tai lieu B"},
                ])
            dataset = load_dataset(path)
        self.assertEqual(dataset.qids, ["q1", "q2"])
        self.assertEqual(dataset.gold_lists, [[0, 1], [1]])
        self.assertEqual(len(dataset.contexts), 2)

    def test_bm25_and_metrics(self):
        scores = bm25_scores(["mua hang"], ["gia mua hang", "tin tuc"])
        rankings, _ = rankings_from_scores(scores, 2)
        result = evaluate(rankings, [[0]], ks=[1, 10], num_docs=2)
        self.assertEqual(rankings, [[0, 1]])
        self.assertEqual(result["MRR@1"], 1.0)
        self.assertEqual(result["Recall@10"], 1.0)

    def test_sparse_bm25_top_scores_match_dense_order(self):
        questions = ["mua hang", "tin tuc"]
        contexts = ["gia mua hang", "tin tuc", "hang moi"]
        dense = bm25_scores(questions, contexts)
        rankings, _ = rankings_from_scores(dense, 2)
        sparse = bm25_top_scores(questions, contexts, ["d0", "d1", "d2"], limit=2)
        self.assertEqual([list(row) for row in sparse], [
            [f"d{position}" for position in ranking if dense[index, position] > 0]
            for index, ranking in enumerate(rankings)
        ])

    def test_artifact_round_trip_and_rerank(self):
        artifact = RunArtifact(
            questions=["query"],
            contexts=["wrong", "right answer", "tail"],
            gold_lists=[[1]],
            qids=["q0"],
            rankings=[[0, 1, 2]],
            scores=[[3.0, 2.0, 1.0]],
            metadata={},
        )
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "artifact.json.gz")
            save_artifact(artifact, path)
            loaded = load_artifact(path)
        rankings, _, count = rerank(
            loaded,
            lambda pairs: [1.0 if document == "right answer" else 0.0 for _, document in pairs],
            top_k=2,
        )
        self.assertEqual(rankings, [[1, 0, 2]])
        self.assertEqual(count, 2)

    def test_prepared_dataset_sampling_and_vector_store_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = os.path.join(directory, "pairs.csv")
            with open(csv_path, "w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=("qid", "doc_id", "question", "context"))
                writer.writeheader()
                writer.writerows([
                    {"qid": "q0", "doc_id": "d0", "question": "one", "context": "first"},
                    {"qid": "q1", "doc_id": "d0", "question": "two", "context": "first"},
                    {"qid": "q2", "doc_id": "d2", "question": "three", "context": "third"},
                ])
            dataset = load_dataset(csv_path, max_queries=2, prefer_unique_docs=True, sample_seed=42)
            self.assertEqual(len(dataset.questions), 2)
            self.assertEqual(len(dataset.contexts), 2)
            self.assertEqual(len(dataset.doc_ids), 2)

            retained = load_dataset(
                csv_path, max_queries=1, prefer_unique_docs=True,
                sample_seed=42, retain_corpus=True,
            )
            self.assertEqual(len(retained.questions), 1)
            self.assertEqual(retained.contexts, ["first", "third"])
            self.assertEqual(retained.doc_ids, ["d0", "d2"])

            prepared_path = os.path.join(directory, "prepared.json.gz")
            save_dataset(dataset, prepared_path, metadata={"seed": 42})
            prepared, metadata = load_prepared_dataset(prepared_path)
            self.assertEqual(prepared, dataset)
            self.assertEqual(metadata, {"seed": 42})

            store = VectorStore(
                dataset=dataset,
                embeddings=np.array([[1.0, 0.0], [0.0, 1.0]], dtype="float32"),
                metadata={"backend": "numpy-cosine", "model_name": "fake", "dimension": 2},
            )
            index_dir = os.path.join(directory, "index")
            save_vector_store(store, index_dir, dataset_metadata=metadata)
            loaded = load_vector_store(index_dir)
            self.assertEqual(loaded.dataset, dataset)
            self.assertEqual(loaded.embeddings.shape, (2, 2))

    def test_qa_corpus_loader_preserves_full_corpus_and_multi_gold(self):
        with tempfile.TemporaryDirectory() as directory:
            qa_path = os.path.join(directory, "qa.csv")
            contexts_path = os.path.join(directory, "contexts.csv")
            with open(contexts_path, "w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=("context_id", "title", "text"))
                writer.writeheader()
                writer.writerows([
                    {"context_id": "d1", "title": "One", "text": "first"},
                    {"context_id": "d2", "title": "Two", "text": "second"},
                    {"context_id": "d3", "title": "Three", "text": "negative"},
                ])
            with open(qa_path, "w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=("id", "question", "gold_context_ids"))
                writer.writeheader()
                writer.writerows([
                    {"id": "q1", "question": "one", "gold_context_ids": '["d1", "d2"]'},
                    {"id": "q2", "question": "two", "gold_context_ids": "d2 | d3"},
                ])
            dataset = load_qa_corpus_dataset(
                qa_path, contexts_path, qid_col="id", max_queries=1,
                prefer_unique_docs=True, sample_seed=42,
            )
        self.assertEqual(len(dataset.questions), 1)
        self.assertEqual(dataset.doc_ids, ["d1", "d2", "d3"])
        self.assertEqual(len(dataset.contexts), 3)
        self.assertIn(dataset.gold_lists[0], ([0, 1], [1, 2]))
        self.assertTrue(dataset.contexts[0].startswith("One\n\n"))

    def test_query_scoped_rerank_and_named_dotenv_key(self):
        artifact = RunArtifact(
            questions=["query"], contexts=["wrong", "right"], gold_lists=[[1]], qids=["q0"],
            rankings=[[0, 1]], scores=[[2.0, 1.0]], metadata={},
        )
        rankings, _, windows = rerank_by_query(
            artifact,
            lambda query, documents: [1.0 if document == "right" else 0.0 for document in documents],
            top_k=2,
        )
        self.assertEqual(rankings, [[1, 0]])
        self.assertEqual(windows, 2)
        with tempfile.TemporaryDirectory() as directory:
            dotenv = os.path.join(directory, ".env")
            with open(dotenv, "w", encoding="utf-8") as stream:
                stream.write("VIETRAGLAB_TEST_KEY=test-value\n")
            self.assertEqual(load_api_key(env_name="VIETRAGLAB_TEST_KEY", env_file=dotenv), "test-value")

    def test_query_scoped_rerank_emits_auditable_events(self):
        artifact = RunArtifact(
            questions=["query"], contexts=["wrong", "right"], gold_lists=[[1]], qids=["q0"],
            rankings=[[0, 1]], scores=[[2.0, 1.0]], metadata={}, doc_ids=["d0", "d1"],
        )
        events = []
        rerank_by_query(
            artifact,
            lambda query, documents: [1.0 if document == "right" else 0.0 for document in documents],
            top_k=2,
            on_query_event=lambda phase, fields: events.append((phase, fields)),
        )
        self.assertEqual([phase for phase, _ in events], ["started", "succeeded"])
        succeeded = events[1][1]
        self.assertTrue(succeeded["rerank_applied"])
        self.assertTrue(succeeded["ranking_changed"])
        self.assertEqual(succeeded["qid"], "q0")
        self.assertEqual(succeeded["query"], "query")
        self.assertEqual(succeeded["top_doc_before"], "d0")
        self.assertEqual(succeeded["top_doc_after"], "d1")

    def test_query_scoped_rerank_resumes_checkpoint_prefix(self):
        artifact = RunArtifact(
            questions=["first", "second"], contexts=["wrong", "right"],
            gold_lists=[[1], [1]], qids=["q0", "q1"],
            rankings=[[0, 1], [0, 1]], scores=[[2.0, 1.0], [2.0, 1.0]],
            metadata={}, doc_ids=["d0", "d1"],
        )
        calls = []
        saved = []
        rankings, scores, windows = rerank_by_query(
            artifact,
            lambda query, documents: calls.append(query) or [0.0, 1.0],
            top_k=2,
            resume_rankings=[[1, 0]], resume_scores=[[1.0, 0.0]],
            resume_window_count=2,
            on_query_result=lambda *values: saved.append(values),
        )
        self.assertEqual(calls, ["second"])
        self.assertEqual(rankings, [[1, 0], [1, 0]])
        self.assertEqual(scores, [[1.0, 0.0], [1.0, 0.0]])
        self.assertEqual(windows, 4)
        self.assertEqual(saved[0][0:2], (1, "q1"))


if __name__ == "__main__":
    unittest.main()
