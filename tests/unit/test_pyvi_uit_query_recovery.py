import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "uit_recovery", "eval/scripts/recovery/recover_pyvi_uit_query.py")
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


class UITRecoveryTests(unittest.TestCase):
    def test_generation_override_preserves_input_and_records_explicit_decoding(self):
        import torch
        calls = []
        model = SimpleNamespace(generation_config=object(),
                                generate=lambda **kw: calls.append(kw) or "output")
        proxy = recovery.GenerationOverride(model, recovery.SETTINGS)
        tokens = torch.tensor([[1, 2]])
        self.assertEqual(proxy.generate(input_ids=tokens, do_sample=False), "output")
        self.assertIs(calls[0]["input_ids"], tokens)
        self.assertFalse(calls[0]["do_sample"])
        self.assertEqual(calls[0]["repetition_penalty"], 1.1)
        self.assertIsInstance(calls[0]["logits_processor"][0], recovery.GeneratedOnlyNoRepeat)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            proxy.generate(generated_only_no_repeat_ngram_size=2)

    def test_ngram_blocker_ignores_prompt_and_blocks_only_generated_repetition(self):
        import torch
        processor = recovery.GeneratedOnlyNoRepeat(prompt_length=4, size=4)
        # Prompt contains a complete schema-key sequence. Reusing it is allowed.
        scores = torch.zeros((1, 10))
        output = processor(torch.tensor([[1, 2, 3, 4, 1, 2, 3]]), scores)
        self.assertEqual(output[0, 4].item(), 0)
        # Once that same ngram exists in generated text, completing it is banned.
        output = processor(torch.tensor([[1, 2, 3, 4, 1, 2, 3, 4, 1, 2, 3]]), scores)
        self.assertTrue(torch.isneginf(output[0, 4]))

    def test_cache_scope_requires_only_declared_failure_and_validates_saved_samples(self):
        search = SimpleNamespace(identity={"frozen": True},
                                 dataset=SimpleNamespace(questions=["saved", "failed"]))
        contract = {"model": "pinned"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(recovery, "_validate_sample") as validate:
            cache = Path(tmp)
            spec = {"dataset_identity": search.identity, "rewriter_contract": contract, "query": "saved"}
            path = cache / f"{recovery.digest(spec)}.json"
            path.write_text(json.dumps({"specification": spec, "sample": {"rewrite": "unchanged"}}))
            before = path.read_bytes()
            samples, inventory = recovery.collect_samples(search, contract, cache, "failed")
            self.assertEqual(samples, {"saved": {"rewrite": "unchanged"}})
            self.assertEqual(len(inventory), 1)
            validate.assert_called_once()
            self.assertEqual(path.read_bytes(), before)
            with self.assertRaisesRegex(ValueError, "exactly"):
                recovery.collect_samples(search, contract, cache, "different")

    def test_assembly_keeps_ids_text_order_and_exposes_mixed_policy(self):
        ds = SimpleNamespace(questions=["old", "failed"], qids=["q1", "q2"])
        search = SimpleNamespace(dataset=ds, identity={"dataset": "same"})
        contract = {"provider": "huggingface-transformers", "model": "Qwen",
                    "prompt_version": "pinned", "prompt_sha256": "prompt"}
        cached = {"old": {"rewrite": {"vietnamese_query": "old rewrite"}}}
        sample = {"rewrite": {"vietnamese_query": "recovered rewrite"}, "duration_seconds": 2}
        policy = {"scope_qids": ["q2"], "generation_overrides": recovery.SETTINGS}
        with patch.object(recovery, "_validate_sample"):
            artifact = recovery.assemble(search, contract, cached, "failed",
                                        {"sample": sample, "prior_failed_seconds": 9}, policy, [])
        self.assertEqual(artifact["queries"], [
            {"qid": "q1", "original_query": "old", "vietnamese_query": "old rewrite"},
            {"qid": "q2", "original_query": "failed", "vietnamese_query": "recovered rewrite"}])
        self.assertEqual(artifact["metadata"]["rewriter_contract"]["technical_recovery"], policy)
        self.assertNotIn("technical_recovery", contract)
        self.assertEqual(artifact["metadata"]["technical_recovery"]["reused_distinct_queries"], 1)
        self.assertFalse(artifact["metadata"]["rewrite_timing"]["online_latency_claim"])

    def test_recovered_truncated_candidate_cannot_bypass_validator(self):
        search = SimpleNamespace(dataset=SimpleNamespace(questions=["failed"], qids=["q1"]),
                                 identity={"dataset": "same"})
        # This cannot become a shared query simply by attaching recovery metadata.
        sample = {"rewrite": {"vietnamese_query": ""}, "duration_seconds": 1}
        with self.assertRaises(ValueError):
            recovery.assemble(search, {}, {}, "failed",
                              {"sample": sample, "prior_failed_seconds": 1}, {}, [])


if __name__ == "__main__":
    unittest.main()
