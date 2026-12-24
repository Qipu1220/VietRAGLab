import argparse
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from vietraglab.artifacts import RunArtifact, save_artifact
from vietraglab.cli import _rerank
from vietraglab.data import RetrievalDataset
from vietraglab.metrics import evaluate, per_query_metric
from vietraglab.retrieval.elasticsearch import build_bm25_index


class EvaluationRegressionTests(unittest.TestCase):
    def test_metric_query_counts_rejected_in_both_directions(self):
        for rankings, gold in (([[0], [1]], [[0]]), ([[0]], [[0], [1]]), ([], [])):
            with self.subTest(rankings=rankings, gold=gold):
                with self.assertRaises(ValueError):
                    per_query_metric(rankings, gold, "Recall@1", num_docs=2)
                # Even an empty cutoff list must not silently accept malformed inputs.
                for ks in ([1], []):
                    with self.assertRaises(ValueError):
                        evaluate(rankings, gold, ks=ks, num_docs=2)

    def test_valid_multi_gold_metrics_unchanged(self):
        result = evaluate([[0, 1, 2, 3, 4]], [[1, 3]], ks=[3], num_docs=5)
        self.assertEqual(result["Recall@3"], 0.5)
        self.assertEqual(result["MRR@3"], 0.5)
        self.assertEqual(result["MAP@3"], 0.25)
        self.assertAlmostEqual(result["nDCG@3"], 0.38685280723454163)

    def test_nonempty_rerank_output_rejected_before_credentials_or_api(self):
        artifact = RunArtifact(
            questions=["q"], contexts=["a", "b"], gold_lists=[[0]],
            qids=["q0"], rankings=[[0, 1]], scores=[[1.0, 0.0]], metadata={},
        )
        for explicit in (True, False):
            with self.subTest(explicit=explicit), tempfile.TemporaryDirectory() as directory:
                source = Path(directory)
                save_artifact(artifact, str(source / "artifact.json.gz"))
                output = source / "custom" if explicit else source / "rerank" / "test-model-top2"
                output.mkdir(parents=True)
                sentinel = output / "existing.json"
                sentinel.write_text("preserve me", encoding="utf-8")
                args = argparse.Namespace(
                    run_dir=str(source), model="test-model", top_k=2, ks=[1],
                    output_dir=str(output) if explicit else None, force=False,
                )
                with patch("vietraglab.commands.rerank.load_api_key") as key, \
                     patch("vietraglab.commands.rerank.RoundRobinCohereReranker") as client, \
                     patch("vietraglab.commands.rerank.rerank_by_query") as score:
                    with self.assertRaisesRegex(ValueError, "not empty"):
                        _rerank(args)
                    key.assert_not_called()
                    client.assert_not_called()
                    score.assert_not_called()
                self.assertEqual(sentinel.read_text(encoding="utf-8"), "preserve me")

    def test_rerank_resumes_query_checkpoint_after_failure(self):
        artifact = RunArtifact(
            questions=["q0", "q1"], contexts=["a", "b"], gold_lists=[[1], [1]],
            qids=["q0", "q1"], rankings=[[0, 1], [0, 1]],
            scores=[[1.0, 0.0], [1.0, 0.0]], metadata={}, doc_ids=["d0", "d1"],
        )
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            save_artifact(artifact, str(source / "artifact.json.gz"))
            args = argparse.Namespace(
                run_dir=str(source), backend="cohere", model="test-model", top_k=2,
                ks=[1, 2], output_dir=None, force=False, window_words=0,
                window_overlap=1, max_windows=2, api_key_env=None,
                api_keys_file="unused", env_file=".env", bootstrap_samples=10, seed=42,
                max_rate_limit_retries=2, max_transient_retries=2,
                rate_limit_backoff_seconds=1.0, rate_limit_max_backoff_seconds=2.0,
            )
            first = MagicMock()
            first.score_documents.side_effect = [[0.0, 1.0], RuntimeError("stop")]
            with patch("vietraglab.commands.rerank.load_api_keys", return_value=["fake"]), \
                 patch("vietraglab.commands.rerank.RoundRobinCohereReranker", return_value=first), \
                 patch("builtins.print"):
                with self.assertRaisesRegex(RuntimeError, "stop"):
                    _rerank(args)
            checkpoint = source / "rerank" / "test-model-top2" / "checkpoint.jsonl"
            self.assertEqual(len(checkpoint.read_text(encoding="utf-8").splitlines()), 2)

            second = MagicMock()
            second.score_documents.return_value = [0.0, 1.0]
            args.force = True
            with patch("vietraglab.commands.rerank.load_api_keys", return_value=["fake"]), \
                 patch("vietraglab.commands.rerank.RoundRobinCohereReranker", return_value=second), \
                 patch("builtins.print"):
                _rerank(args)
            second.score_documents.assert_called_once()
            self.assertTrue((source / "rerank" / "test-model-top2" / "metrics.json").exists())


class ElasticsearchReuseTests(unittest.TestCase):
    def setUp(self):
        self.dataset = RetrievalDataset(["q"], ["text A", "text B"], [[0]], ["q0"], ["a", "b"])
        self.client = MagicMock()
        self.client.indices.exists.return_value = True
        self.client.count.return_value = {"count": 2}
        self.mapping = {"test-index": {"mappings": {"properties": {"text": {
            "type": "text", "analyzer": "standard", "similarity": "vietraglab_bm25",
        }}}}}
        self.settings = {"test-index": {"settings": {"index": {"similarity": {
            "vietraglab_bm25": {"type": "BM25", "k1": "1.5", "b": "0.75"},
        }}}}}
        self.client.indices.get_mapping.return_value = self.mapping
        self.client.indices.get_settings.return_value = self.settings
        self.documents = [
            {"_id": str(i), "found": True, "_source": {"doc_id": doc_id, "text": text}}
            for i, (doc_id, text) in enumerate(zip(self.dataset.doc_ids, self.dataset.contexts))
        ]
        self.client.mget.return_value = {"docs": self.documents}

    def build(self):
        with patch("vietraglab.retrieval.elasticsearch._client", return_value=self.client):
            return build_bm25_index(self.dataset, url="http://unused", index_name="test-index", k1=1.5, b=0.75)

    def test_identical_index_is_reused_without_writes(self):
        self.assertEqual(self.build()["index_name"], "test-index")
        self.client.indices.create.assert_not_called()
        self.client.indices.delete.assert_not_called()
        self.client.mget.assert_called_once_with(index="test-index", body={"ids": ["0", "1"]})

    def test_same_count_different_text_rejected(self):
        self.documents[0]["_source"]["text"] = "different corpus"
        with self.assertRaisesRegex(RuntimeError, "Choose a new index name"):
            self.build()

    def test_same_count_different_document_ids_rejected(self):
        self.documents[0]["_source"]["doc_id"] = "different-id"
        with self.assertRaises(RuntimeError):
            self.build()

    def test_different_position_mapping_rejected(self):
        self.documents[0]["_source"], self.documents[1]["_source"] = (
            self.documents[1]["_source"], self.documents[0]["_source"],
        )
        with self.assertRaises(RuntimeError):
            self.build()

    def test_missing_expected_integer_id_rejected(self):
        self.documents[0] = {"_id": "0", "found": False}
        with self.assertRaises(RuntimeError):
            self.build()

    def test_different_bm25_settings_rejected(self):
        self.settings["test-index"]["settings"]["index"]["similarity"]["vietraglab_bm25"]["k1"] = "1.2"
        with self.assertRaises(RuntimeError):
            self.build()
        self.client.mget.assert_not_called()

    def test_different_analyzer_rejected(self):
        self.mapping["test-index"]["mappings"]["properties"]["text"]["analyzer"] = "whitespace"
        with self.assertRaises(RuntimeError):
            self.build()

    def test_document_checks_are_batched(self):
        self.dataset = RetrievalDataset(["q"], [f"t{i}" for i in range(257)], [[0]], ["q0"], [f"d{i}" for i in range(257)])
        self.client.count.return_value = {"count": 257}
        self.client.mget.side_effect = lambda *, index, body: {"docs": [
            {"_id": i, "found": True, "_source": {"doc_id": f"d{i}", "text": f"t{i}"}}
            for i in body["ids"]
        ]}
        self.build()
        self.assertEqual([len(call.kwargs["body"]["ids"]) for call in self.client.mget.call_args_list], [256, 1])


if __name__ == "__main__":
    unittest.main()
