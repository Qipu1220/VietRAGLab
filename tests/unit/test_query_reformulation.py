import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np

from vietraglab.artifacts import load_artifact
from vietraglab.cli import _rag, _reformulate, _reformulate_dataset, _rerank, parse_args
from vietraglab.data import RetrievalDataset
from vietraglab.query_formula.reformulation import (
    BATCH_INSTRUCTIONS,
    BATCH_PROMPT_VERSION,
    INSTRUCTIONS,
    PROMPT_VERSION,
    OpenAIQueryReformulator,
    load_reformulations,
    reformulate_queries,
    reformulate_query_batches,
    reformulation_cache_key,
    reformulation_cache_path,
)
from vietraglab.retrieval import VectorStore, retrieve

ORIGINAL = "cho mk hoi hoc phi UIT 2025 bn v?"
REWRITE = {"vietnamese_query": "Học phí UIT năm 2025 là bao nhiêu?"}


def cli_args(*argv):
    with patch.object(sys, "argv", ["viet-rag", *argv]):
        return parse_args()


class QueryReformulationTests(unittest.TestCase):
    def rewriter(self, response):
        factory = MagicMock()
        factory.return_value.responses.create.return_value = response
        with patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=factory)}), \
             patch("vietraglab.query_formula.reformulation._load_openai_api_key", return_value="fake-key"):
            rewriter = OpenAIQueryReformulator(model="chosen-model")
        return rewriter, factory.return_value.responses.create

    def test_single_and_batch_prompts_have_unambiguous_output_contracts(self):
        self.assertEqual(PROMPT_VERSION, "vietnamese-query-v2")
        self.assertEqual(BATCH_PROMPT_VERSION, "vietnamese-query-batch-v2")
        self.assertIn("Produce exactly one result", INSTRUCTIONS)
        self.assertNotIn("Produce exactly one result", BATCH_INSTRUCTIONS)
        self.assertIn("queries array", BATCH_INSTRUCTIONS)

    def test_single_llm_call_returns_only_vietnamese_without_context_or_gold(self):
        rewriter, call = self.rewriter(SimpleNamespace(status="completed", output_text=json.dumps(REWRITE)))
        self.assertEqual(rewriter.reformulate(ORIGINAL), REWRITE)
        call.assert_called_once()
        request = call.call_args.kwargs
        self.assertEqual(request["model"], "chosen-model")
        self.assertEqual(request["input"], [{"role": "user", "content": ORIGINAL}])
        self.assertFalse(request["store"])
        self.assertEqual(request["text"]["format"]["schema"]["required"], ["vietnamese_query"])

    def test_invalid_or_incomplete_response_fails_without_fallback(self):
        for status, text in (("incomplete", json.dumps(REWRITE)), ("completed", ""),
                             ("completed", '{"english_query":"hello"}'),
                             ("completed", json.dumps({"vietnamese_query": " "})),
                             ("completed", json.dumps({**REWRITE, "extra": "unexpected"}))):
            with self.subTest(status=status, text=text):
                rewriter, call = self.rewriter(SimpleNamespace(status=status, output_text=text))
                with self.assertRaises(RuntimeError):
                    rewriter.reformulate(ORIGINAL)
                call.assert_called_once()

    def test_batch_call_returns_results_by_id_and_uses_strict_array_schema(self):
        second = {"vietnamese_query": "Sinh viên có thể đăng ký không?"}
        output = {"queries": [
            {"id": 1, **second},
            {"id": 0, **REWRITE},
        ]}
        rewriter, call = self.rewriter(SimpleNamespace(
            status="completed", output_text=json.dumps(output),
            usage={"input_tokens": 10, "output_tokens": 20, "total_tokens": 30},
        ))
        self.assertEqual(rewriter.reformulate_batch([ORIGINAL, "sv co dang ky dc ko?"]), [REWRITE, second])
        request = call.call_args.kwargs
        submitted = json.loads(request["input"][0]["content"])
        self.assertEqual([row["id"] for row in submitted["queries"]], [0, 1])
        schema = request["text"]["format"]["schema"]["properties"]["queries"]
        self.assertEqual((schema["minItems"], schema["maxItems"]), (2, 2))
        self.assertEqual(rewriter.usage, {
            "requests": 1, "input_tokens": 10, "output_tokens": 20, "total_tokens": 30,
        })

    def test_dataset_batching_deduplicates_chunks_and_reports_progress(self):
        questions = ["q1", "q2", " q1 ", "q3", "q4"]
        qids = [f"id-{index}" for index in range(len(questions))]
        rewrite = MagicMock(side_effect=lambda batch: [
            {"vietnamese_query": f"vi {query}"} for query in batch
        ])
        progress = MagicMock()
        payload = reformulate_query_batches(
            questions, qids, rewrite, model="chosen-model", batch_size=2, on_progress=progress,
        )
        self.assertEqual(rewrite.call_count, 2)
        self.assertEqual(rewrite.call_args_list[0].args[0], ["q1", "q2"])
        self.assertEqual(rewrite.call_args_list[1].args[0], ["q3", "q4"])
        self.assertEqual(progress.call_args_list[0].args, (2, 4, 1, 2))
        self.assertEqual(progress.call_args_list[1].args, (4, 4, 2, 2))
        self.assertEqual(payload["queries"][2]["vietnamese_query"], "vi q1")
        self.assertEqual(payload["metadata"]["batch_size"], 2)

    def test_duplicate_queries_share_one_rewrite_and_input_validation_precedes_calls(self):
        rewrite = MagicMock(return_value=REWRITE)
        payload = reformulate_queries([ORIGINAL, " " + ORIGINAL + " "], ["q0", "q1"], rewrite, model="chosen-model")
        rewrite.assert_called_once_with(ORIGINAL)
        self.assertEqual(payload["queries"][1]["original_query"], " " + ORIGINAL + " ")
        self.assertEqual(payload["queries"][1]["vietnamese_query"], REWRITE["vietnamese_query"])
        rewrite.reset_mock()
        for questions, qids in (([ORIGINAL, " "], ["a", "b"]), ([ORIGINAL], []), ([ORIGINAL] * 2, ["a", "a"])):
            with self.assertRaises(ValueError):
                reformulate_queries(questions, qids, rewrite, model="chosen-model")
        rewrite.assert_not_called()

    def test_cached_rewrites_validate_query_identity_and_single_output(self):
        payload = reformulate_queries([ORIGINAL], ["q0"], lambda q: REWRITE, model="chosen-model")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "queries.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(load_reformulations(str(path), [ORIGINAL], ["q0"]), payload)
            for questions, qids in ((["different"], ["q0"]), ([ORIGINAL], ["other"]), ([ORIGINAL] * 2, ["q0", "q1"])):
                with self.assertRaises(ValueError):
                    load_reformulations(str(path), questions, qids)
            for mutation in ("missing_vi", "legacy_version", "extra_english"):
                bad = copy.deepcopy(payload)
                if mutation == "missing_vi":
                    del bad["queries"][0]["vietnamese_query"]
                elif mutation == "legacy_version":
                    bad["version"] = 3
                else:
                    bad["queries"][0]["english_query"] = "Legacy English query"
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_reformulations(str(path), [ORIGINAL], ["q0"])

    def test_cached_rewrites_validate_dataset_and_prompt_hashes(self):
        identity = {"dataset_sha256": "dataset", "corpus_sha256": "corpus"}
        payload = reformulate_queries(
            [ORIGINAL], ["q0"], lambda query: REWRITE, model="chosen-model",
            dataset_identity=identity,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "queries.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            load_reformulations(str(path), [ORIGINAL], ["q0"], dataset_identity=identity)
            with self.assertRaisesRegex(ValueError, "dataset/corpus"):
                load_reformulations(
                    str(path), [ORIGINAL], ["q0"],
                    dataset_identity={**identity, "corpus_sha256": "different"},
                )
            bad = copy.deepcopy(payload)
            bad["metadata"]["prompt_sha256"] = "different"
            path.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "prompt"):
                load_reformulations(str(path), [ORIGINAL], ["q0"], dataset_identity=identity)

    def test_content_addressed_cache_key_tracks_dataset_model_and_prompt(self):
        identity = {"dataset_sha256": "dataset", "corpus_sha256": "corpus"}
        key = reformulation_cache_key(identity, "chosen-model")
        self.assertEqual(
            key,
            reformulation_cache_key(dict(reversed(list(identity.items()))), "chosen-model"),
        )
        self.assertNotEqual(key, reformulation_cache_key(identity, "other-model"))
        self.assertNotEqual(
            key,
            reformulation_cache_key({**identity, "dataset_sha256": "different"}, "chosen-model"),
        )
        self.assertEqual(
            reformulation_cache_path("cache", identity, "chosen-model"),
            Path("cache") / key[:2] / f"{key}.json",
        )

    def test_dataset_command_reuses_cache_across_different_outputs_without_llm(self):
        dataset = RetrievalDataset(
            [ORIGINAL, "sv co dang ky dc ko?"], ["doc"], [[0], [0]],
            ["q0", "q1"], ["d0"],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache_dir = root / "cache"
            first = root / "experiment-a" / "query_reformulations.json"
            second = root / "experiment-b" / "query_reformulations.json"
            common = (
                "reformulate-dataset", "--dataset-dir", str(root / "dataset"),
                "--model", "chosen-model", "--cache-dir", str(cache_dir),
            )
            with patch("vietraglab.commands.reformulation.load_prepared_dataset", return_value=(dataset, {})), \
                 patch("vietraglab.commands.reformulation.OpenAIQueryReformulator") as factory, \
                 patch("vietraglab.commands.reformulation.attach_execution_log"), patch("vietraglab.commands.reformulation.log_event"), \
                 patch("builtins.print"):
                factory.return_value.usage = {
                    "requests": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
                }
                factory.return_value.reformulate_batch.side_effect = lambda batch: [
                    {"vietnamese_query": f"vi {query}"} for query in batch
                ]
                _reformulate_dataset(cli_args(*common, "--output", str(first)))
                factory.assert_called_once()
                factory.return_value.reformulate_batch.assert_called_once()

            with patch("vietraglab.commands.reformulation.load_prepared_dataset", return_value=(dataset, {})), \
                 patch("vietraglab.commands.reformulation.OpenAIQueryReformulator") as factory, \
                 patch("vietraglab.commands.reformulation.attach_execution_log"), patch("vietraglab.commands.reformulation.log_event"), \
                 patch("builtins.print"):
                _reformulate_dataset(cli_args(*common, "--output", str(second)))
                factory.assert_not_called()

            self.assertEqual(
                json.loads(first.read_text(encoding="utf-8")),
                json.loads(second.read_text(encoding="utf-8")),
            )
            self.assertEqual(len(list(cache_dir.rglob("*.json"))), 1)

    def test_existing_legacy_output_seeds_shared_cache_without_llm(self):
        dataset = RetrievalDataset([ORIGINAL], ["doc"], [[0]], ["q0"], ["d0"])
        identity = {"corpus_sha256": "unused", "dataset_sha256": "unused"}
        payload = reformulate_queries(
            dataset.questions, dataset.qids, lambda query: REWRITE,
            model="chosen-model", dataset_identity=identity,
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "legacy" / "query_reformulations.json"
            output.parent.mkdir(parents=True)
            output.write_text(json.dumps(payload), encoding="utf-8")
            with patch("vietraglab.commands.reformulation.load_prepared_dataset", return_value=(dataset, {})), \
                 patch("vietraglab.commands.reformulation.dataset_fingerprints", return_value=identity), \
                 patch("vietraglab.commands.reformulation.OpenAIQueryReformulator") as factory, \
                 patch("vietraglab.commands.reformulation.attach_execution_log"), patch("vietraglab.commands.reformulation.log_event"), \
                 patch("builtins.print"):
                _reformulate_dataset(cli_args(
                    "reformulate-dataset", "--dataset-dir", str(root / "dataset"),
                    "--model", "chosen-model", "--cache-dir", str(root / "cache"),
                    "--output", str(output),
                ))
                factory.assert_not_called()
            self.assertEqual(len(list((root / "cache").rglob("*.json"))), 1)

    def test_standalone_command_produces_one_vietnamese_query(self):
        with patch("vietraglab.commands.reformulation.OpenAIQueryReformulator") as factory, patch("builtins.print") as output:
            factory.return_value.reformulate.return_value = REWRITE
            _reformulate(cli_args("reformulate", "--query", ORIGINAL, "--model", "chosen-model"))
        payload = json.loads(output.call_args.args[0])
        self.assertEqual(payload["queries"][0], {"qid": "q0", "original_query": ORIGINAL, **REWRITE})


class VietnameseReformulationPipelineTests(unittest.TestCase):
    def setUp(self):
        self.dataset = RetrievalDataset([ORIGINAL], ["Học phí UIT", "Khác"], [[0]], ["q0"], ["d0", "d1"])
        self.store = VectorStore(self.dataset, np.eye(2, dtype=np.float32), {
            "model_name": "embedding-model", "elasticsearch": {"url": "http://unused", "index_name": "test"},
        })

    def test_each_retrieval_branch_receives_same_vietnamese_query_and_dense_only_prefix(self):
        for backend in ("local", "elasticsearch"):
            for method in ("dense", "bm25", "hybrid"):
                with self.subTest(backend=backend, method=method), \
                     patch("vietraglab.retrieval.pipeline.encode_texts", return_value=np.array([[1., 0.]])) as encode, \
                     patch("vietraglab.retrieval.pipeline.bm25_scores", return_value=np.array([[1., 0.]])) as local, \
                     patch("vietraglab.retrieval.pipeline.elasticsearch_bm25_scores", return_value=np.array([[1., 0.]])) as elastic:
                    ranks, _ = retrieve(self.store, [REWRITE["vietnamese_query"]], dense_questions=[REWRITE["vietnamese_query"]],
                                        method=method, candidate_k=2, batch_size=1, query_prefix="query: ", bm25_backend=backend)
                    self.assertEqual(ranks, [[0, 1]])
                    if method != "bm25":
                        self.assertEqual(encode.call_args.args[0], [REWRITE["vietnamese_query"]])
                        self.assertEqual(encode.call_args.kwargs["prefix"], "query: ")
                    else:
                        encode.assert_not_called()
                    scorer = local if backend == "local" else elastic
                    if method != "dense":
                        self.assertEqual(scorer.call_args.args[0], [REWRITE["vietnamese_query"]])
                    else:
                        scorer.assert_not_called()

    def test_query_count_mismatch_fails_before_embedding(self):
        with patch("vietraglab.retrieval.pipeline.encode_texts") as encode:
            with self.assertRaises(ValueError):
                retrieve(self.store, [ORIGINAL], dense_questions=[], method="dense", candidate_k=1, batch_size=1)
            encode.assert_not_called()

    def test_live_rewrite_cache_and_rerank_share_vietnamese_query_and_preserve_gold(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "run"
            args = cli_args("rag", "--index-dir", "unused", "--output-dir", str(source),
                            "--reformulate-model", "chosen-model", "--candidate-k", "2", "--ks", "1,2")
            with patch("vietraglab.commands.retrieval.load_vector_store", return_value=self.store), \
                 patch("vietraglab.commands.retrieval.OpenAIQueryReformulator") as factory, \
                 patch("vietraglab.commands.retrieval.retrieve", return_value=([[0, 1]], [[1., 0.]])) as search, patch("builtins.print"):
                factory.return_value.reformulate_batch.return_value = [REWRITE]
                _rag(args)
                self.assertEqual(search.call_args.args[1], [REWRITE["vietnamese_query"]])
                self.assertEqual(search.call_args.kwargs["dense_questions"], [REWRITE["vietnamese_query"]])
                factory.return_value.reformulate_batch.assert_called_once_with([ORIGINAL])
            artifact = load_artifact(str(source / "artifact.json.gz"))
            self.assertEqual(artifact.metadata["query_mode"], "reformulated")
            self.assertEqual(artifact.questions, [REWRITE["vietnamese_query"]])
            self.assertEqual(artifact.dense_questions, [REWRITE["vietnamese_query"]])
            self.assertEqual(artifact.original_questions, [ORIGINAL])
            self.assertEqual(artifact.gold_lists, [[0]])
            self.assertEqual(self.dataset.questions, [ORIGINAL])
            cached_args = cli_args(
                "rag", "--index-dir", "unused", "--output-dir", str(Path(directory) / "cached"),
                "--query-mode", "bilingual",
                "--reformulated-queries-file", str(source / "query_reformulations.json"),
                "--ks", "1,2",
            )
            with patch("vietraglab.commands.retrieval.load_vector_store", return_value=self.store), \
                 patch("vietraglab.commands.retrieval.OpenAIQueryReformulator") as factory, \
                 patch("vietraglab.commands.retrieval.retrieve", return_value=([[0, 1]], [[1., 0.]])), patch("builtins.print"):
                _rag(cached_args)
                factory.assert_not_called()
            cached = load_artifact(str(Path(directory) / "cached" / "artifact.json.gz"))
            self.assertEqual(cached.metadata["query_mode"], "reformulated")
            rerank_args = cli_args("rerank", "--run-dir", str(source), "--top-k", "2", "--ks", "1,2")
            with patch("vietraglab.commands.rerank.load_api_keys", return_value=["fake-key"]), \
                 patch("vietraglab.commands.rerank.RoundRobinCohereReranker") as factory, patch("builtins.print"):
                factory.return_value.score_documents.return_value = [0., 1.]
                _rerank(rerank_args)
                self.assertEqual(factory.return_value.score_documents.call_args.args[0], REWRITE["vietnamese_query"])
            reranked = load_artifact(str(source / "rerank" / "rerank-v4.0-pro-top2" / "artifact.json.gz"))
            self.assertEqual(reranked.original_questions, artifact.original_questions)
            self.assertEqual(reranked.dense_questions, artifact.dense_questions)
            self.assertEqual(reranked.gold_lists, artifact.gold_lists)

    def test_disabled_reformulation_does_not_call_llm(self):
        with tempfile.TemporaryDirectory() as directory, \
             patch("vietraglab.commands.retrieval.load_vector_store", return_value=self.store), \
             patch("vietraglab.commands.retrieval.OpenAIQueryReformulator") as factory, \
             patch("vietraglab.commands.retrieval.retrieve", return_value=([[0, 1]], [[1., 0.]])) as search, patch("builtins.print"):
            _rag(cli_args("rag", "--index-dir", "unused", "--output-dir", directory, "--ks", "1,2"))
            factory.assert_not_called()
            self.assertEqual(search.call_args.args[1], [ORIGINAL])
            self.assertIsNone(search.call_args.kwargs["dense_questions"])


if __name__ == "__main__":
    unittest.main()
