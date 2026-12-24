import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from vietraglab.query_formula.qwen import (
    INSTRUCTIONS,
    QueryDatasetIncomplete,
    QueryValidationFailure,
    QwenQueryReformulator,
    _validate_sample,
    contract,
    load_shared_reformulations,
    reformulate_dataset,
)


class QwenQueryTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path("eval/configs/query-rewriter.qwen3-4b.json").read_text())
        self.identity = {"dataset_sha256": "data", "corpus_sha256": "corpus"}
        self.rewriter = SimpleNamespace(contract=contract(self.config), reformulate=MagicMock(
            side_effect=lambda q: {"rewrite": {"vietnamese_query": "vi " + q},
                                   "duration_seconds": 2 if q == "one" else 5,
                                   "input_tokens": 10, "output_tokens": 5}))

    def test_kill_resume_reuses_completed_queries_and_weights_duplicate_query_timing(self):
        with tempfile.TemporaryDirectory() as temp:
            output, cache = Path(temp) / "queries.json", Path(temp) / "cache"
            def killed(done, total):
                raise KeyboardInterrupt("kill after durable first query")
            with self.assertRaises(KeyboardInterrupt):
                reformulate_dataset(["one", "two", " one "], ["1", "2", "3"], self.identity,
                                    self.rewriter, output, cache, killed)
            self.assertFalse(output.exists())
            self.rewriter.reformulate.reset_mock()
            payload = reformulate_dataset(["one", "two", " one "], ["1", "2", "3"], self.identity,
                                         self.rewriter, output, cache)
            self.rewriter.reformulate.assert_called_once_with("two")
            timing = payload["metadata"]["rewrite_timing"]
            self.assertEqual(timing["mean_seconds_per_query"], 3)
            self.assertEqual(timing["mean_seconds_per_distinct_query"], 3.5)
            self.assertEqual(timing["reused_this_process"], 1)
            self.rewriter.reformulate.reset_mock()
            reformulate_dataset(["one", "two", " one "], ["1", "2", "3"], self.identity,
                                self.rewriter, output, cache)
            self.rewriter.reformulate.assert_not_called()
            with self.assertRaisesRegex(ValueError, "dataset/corpus"):
                load_shared_reformulations(output, ["one", "two", " one "], ["1", "2", "3"], dataset_identity={"new": "data"})

    def test_changed_contract_cannot_relabel_a_saved_artifact(self):
        with tempfile.TemporaryDirectory() as temp:
            output, cache = Path(temp) / "queries.json", Path(temp) / "cache"
            reformulate_dataset(["one"], ["1"], self.identity, self.rewriter, output, cache)
            different = copy.deepcopy(self.rewriter.contract)
            different["max_new_tokens"] += 1
            other = SimpleNamespace(contract=different, reformulate=MagicMock())
            with self.assertRaisesRegex(ValueError, "different execution contract"):
                reformulate_dataset(["one"], ["1"], self.identity, other, output, cache)
            other.reformulate.assert_not_called()

    def test_failed_output_or_missing_timing_never_becomes_a_reusable_sample(self):
        with tempfile.TemporaryDirectory() as temp:
            self.rewriter.reformulate.side_effect = lambda q: {"rewrite": {"vietnamese_query": "hello"},
                "duration_seconds": 0, "input_tokens": 3, "output_tokens": 2}
            with self.assertRaisesRegex(ValueError, "timing"):
                reformulate_dataset(["one"], ["1"], self.identity, self.rewriter,
                                    Path(temp) / "queries.json", Path(temp) / "cache")
            self.assertEqual(list((Path(temp) / "cache").glob("*.json")), [])

    def test_rejected_candidate_is_durable_and_never_counted_as_success(self):
        with tempfile.TemporaryDirectory() as temp:
            cache, output = Path(temp) / "cache", Path(temp) / "queries.json"
            self.rewriter.reformulate.side_effect = QueryValidationFailure("changed digits", {
                "raw_model_output": '{"vietnamese_query":"Hai công ty"}', "duration_seconds": 5,
                "input_tokens": 30, "output_tokens": 8})
            with self.assertRaisesRegex(QueryDatasetIncomplete, "1/1"):
                reformulate_dataset(["1 công ty"], ["1"], self.identity, self.rewriter, output, cache)
            self.assertFalse(output.exists())
            self.assertEqual([p for p in cache.glob("*.json") if p.name != "failure-manifest.json"], [])
            rejected = json.loads(next((cache / "rejected").glob("*.json")).read_text())
            self.assertFalse(rejected["cacheable"])
            self.assertEqual(rejected["specification"]["query"], "1 công ty")
            self.assertIn("Hai", rejected["evidence"]["raw_model_output"])
            self.assertIn("Never spell a digit as a number", INSTRUCTIONS)

    def test_actual_numeric_guard_is_preserved_for_counts_and_dates(self):
        import torch
        rewriter = QwenQueryReformulator(self.config)
        rewriter.model = SimpleNamespace(generation_config=SimpleNamespace(eos_token_id=99),
            generate=MagicMock(return_value=torch.tensor([[1, 2, 7, 99]])))
        rewriter.tokenizer = SimpleNamespace(eos_token_id=99,
            apply_chat_template=MagicMock(return_value={"input_ids": torch.tensor([[1, 2]])}),
            decode=MagicMock())
        for query, rewritten, accepted in [("1 công ty", "1 công ty", True),
                ("1 công ty", "một công ty", True), ("1 công ty", "2 công ty", False),
                ("Ngày 15/08/2025", "Ngày 15/08/2026", False)]:
            with self.subTest(query=query, rewritten=rewritten):
                rewriter.tokenizer.decode.return_value = json.dumps({"vietnamese_query": rewritten})
                if accepted:
                    expected = "1 công ty" if rewritten == "một công ty" else rewritten
                    result = rewriter._generate(query)
                    self.assertEqual(result["rewrite"]["vietnamese_query"], expected)
                    self.assertEqual(json.loads(result["raw_model_output"])["vietnamese_query"], rewritten)
                else:
                    with self.assertRaisesRegex(QueryValidationFailure, "changed explicit numbers") as failed:
                        rewriter._generate(query)
                    self.assertIn(rewritten, json.loads(failed.exception.evidence["raw_model_output"])["vietnamese_query"])

    def test_source_snapshot_hooks_only_query_role_and_preserves_active_files(self):
        spec = importlib.util.spec_from_file_location("qwen_prepare", "eval/scripts/recovery/prepare_qwen_query_campaign.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "source.py"
            file.write_text("offline_model = GPT\nquery_loader = OLD\n")
            module.replace_once(file, "query_loader = OLD", "query_loader = QWEN")
            self.assertIn("offline_model = GPT", file.read_text())
            with self.assertRaisesRegex(ValueError, "anchor changed"):
                module.replace_once(file, "missing", "new")

    def test_failed_query_does_not_prevent_other_queries_and_resume_reuses_successes(self):
        with tempfile.TemporaryDirectory() as temp:
            cache, output = Path(temp) / "cache", Path(temp) / "queries.json"
            events = []
            def generate(q):
                if q == "bad":
                    raise QueryValidationFailure("bad candidate", {"duration_seconds": 5, "raw_model_output": "bad"})
                return {"rewrite": {"vietnamese_query": q}, "duration_seconds": 2, "input_tokens": 3, "output_tokens": 2}
            self.rewriter.reformulate.side_effect = generate
            with self.assertRaisesRegex(QueryDatasetIncomplete, "1/3"):
                reformulate_dataset(["one", "bad", "two"], ["1", "2", "3"], self.identity,
                    self.rewriter, output, cache, on_event=events.append)
            self.assertFalse(output.exists())
            self.assertEqual(self.rewriter.reformulate.call_count, 3)
            manifest = json.loads((cache / "failure-manifest.json").read_text())
            self.assertEqual((manifest["attempted"], manifest["accepted"], manifest["status"]), (3, 2, "BLOCKED"))
            self.assertEqual([e["event"] for e in events], ["query-ready", "query-rejected", "query-ready"])
            self.rewriter.reformulate.reset_mock()
            self.rewriter.reformulate.side_effect = lambda q: {"rewrite": {"vietnamese_query": q},
                "duration_seconds": 7, "input_tokens": 3, "output_tokens": 2}
            payload = reformulate_dataset(["one", "bad", "two"], ["1", "2", "3"], self.identity,
                self.rewriter, output, cache)
            self.rewriter.reformulate.assert_called_once_with("bad")
            self.assertEqual(payload["metadata"]["rewrite_timing"]["mean_seconds_per_query"], 11 / 3)
            self.assertEqual(json.loads((cache / "failure-manifest.json").read_text())["status"], "SUCCEEDED")

    def test_correction_is_bounded_and_all_attempt_time_and_tokens_are_counted(self):
        from unittest.mock import patch
        rewriter = QwenQueryReformulator(self.config)
        rewriter._load = MagicMock()
        failure = QueryValidationFailure("changed digits", {"duration_seconds": 5,
            "raw_model_output": 'bad', "input_tokens": 30, "output_tokens": 8})
        success = {"rewrite": {"vietnamese_query": "1 công ty"}, "duration_seconds": 7,
                   "input_tokens": 45, "output_tokens": 10}
        rewriter._generate = MagicMock(side_effect=[failure, success])
        with patch("vietraglab.query_formula.qwen.time.perf_counter", side_effect=[10, 23]):
            sample = rewriter.reformulate("1 công ty")
        self.assertEqual(sample["duration_seconds"], 13)
        self.assertEqual((sample["input_tokens"], sample["output_tokens"], sample["request_count"]), (75, 18, 2))
        self.assertEqual(sample["attempts"][0]["status"], "REJECTED")
        self.assertIn("rejected_candidate", rewriter._generate.call_args.args[1])
        rewriter._generate = MagicMock(side_effect=[failure, failure, failure])
        with self.assertRaises(QueryValidationFailure) as rejected:
            rewriter.reformulate("1 công ty")
        self.assertEqual(rewriter._generate.call_count, 3)
        self.assertEqual(len(rejected.exception.evidence["attempts"]), 3)

    def test_tampered_numeric_checkpoint_and_artifact_are_rejected_before_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            cache, output = Path(temp) / "cache", Path(temp) / "queries.json"
            self.rewriter.reformulate.side_effect = lambda q: {"rewrite": {"vietnamese_query": q},
                "duration_seconds": 2, "input_tokens": 3, "output_tokens": 2}
            reformulate_dataset(["1 công ty"], ["1"], self.identity, self.rewriter, output, cache)
            saved = json.loads(output.read_text())
            saved["queries"][0]["vietnamese_query"] = "2 công ty"
            output.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError, "numeric|hash"):
                load_shared_reformulations(output, ["1 công ty"], ["1"], dataset_identity=self.identity)
            output.unlink()
            p = next(p for p in cache.glob("*.json") if p.name != "failure-manifest.json")
            data = json.loads(p.read_text())
            data["sample"]["rewrite"]["vietnamese_query"] = "2 công ty"
            p.write_text(json.dumps(data))
            self.rewriter.reformulate.reset_mock()
            with self.assertRaisesRegex(ValueError, "cached query changes"):
                reformulate_dataset(["1 công ty"], ["1"], self.identity, self.rewriter, output, cache)
            self.rewriter.reformulate.assert_not_called()

    def test_after_three_quality_failures_the_last_query_is_accepted_with_all_attempts(self):
        rewriter = QwenQueryReformulator(self.config)
        rewriter._load = MagicMock()
        failures = [QueryValidationFailure("changed numbers", {"duration_seconds": 5,
            "raw_model_output": json.dumps({"vietnamese_query": f"{n} công ty"}),
            "input_tokens": 30, "output_tokens": 8}) for n in [2, 3, 4]]
        rewriter._generate = MagicMock(side_effect=failures)
        sample = rewriter.reformulate("1 công ty")
        self.assertEqual(sample["rewrite"]["vietnamese_query"], "4 công ty")
        self.assertEqual(sample["acceptance_status"], "ACCEPTED_LAST_CANDIDATE")
        self.assertEqual(sample["selected_attempt"], 3)
        self.assertEqual((sample["request_count"], sample["input_tokens"], sample["output_tokens"]), (3, 90, 24))
        self.assertEqual(len(sample["validation_warnings"]), 3)
        _validate_sample(sample, "1 công ty", allow_last_candidate=True)
        with self.assertRaisesRegex(ValueError, "numeric"):
            _validate_sample(sample, "1 công ty")
        sample["rewrite"]["vietnamese_query"] = "5 công ty"
        with self.assertRaisesRegex(ValueError, "recorded attempts"):
            _validate_sample(sample, "1 công ty", allow_last_candidate=True)

    def test_last_accepted_query_survives_artifact_loading_and_resume_without_generation(self):
        with tempfile.TemporaryDirectory() as temp:
            from vietraglab.query_formula.qwen import accept_last_candidate
            sample = accept_last_candidate("1 công ty", [{"status": "REJECTED", "error": "changed numbers",
                "raw_model_output": '{"vietnamese_query":"2 công ty"}', "input_tokens": 30, "output_tokens": 8}] * 3, 15)
            self.rewriter.reformulate.side_effect = None
            self.rewriter.reformulate.return_value = sample
            cache, output = Path(temp) / "cache", Path(temp) / "queries.json"
            payload = reformulate_dataset(["1 công ty"], ["1"], self.identity, self.rewriter, output, cache)
            self.assertEqual(payload["metadata"]["query_acceptance"]["accepted_last_candidate_distinct_queries"], 1)
            self.assertEqual(payload["queries"][0]["vietnamese_query"], "2 công ty")
            self.rewriter.reformulate.reset_mock()
            reformulate_dataset(["1 công ty"], ["1"], self.identity, self.rewriter, output, cache)
            self.rewriter.reformulate.assert_not_called()

    def test_no_usable_query_is_still_a_technical_failure(self):
        from vietraglab.query_formula.qwen import accept_last_candidate
        for raw in ["broken JSON", '{"vietnamese_query":""}', '{"wrong":"hello"}']:
            with self.assertRaisesRegex(ValueError, "no schema-valid"):
                accept_last_candidate("1 công ty", [{"status": "REJECTED", "raw_model_output": raw}] * 3, 10)
        with self.assertRaisesRegex(ValueError, "no schema-valid"):
            accept_last_candidate("1 công ty", [{"status": "REJECTED", "error": "Qwen output did not terminate",
                "raw_model_output": '{"vietnamese_query":"hello"}'}] * 3, 10)


if __name__ == "__main__":
    unittest.main()
