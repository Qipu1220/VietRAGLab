import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import torch
except ImportError:  # The project keeps local model dependencies optional.
    torch = None

from vietraglab.config import BASELINE_NAMES, EXTENDED_RETRIEVAL_NAMES, RERANKABLE_NAMES, expected_matrix_runs
from vietraglab.rerank.factory import create_reranker
from vietraglab.rerank.qwen3 import PREFIX, SUFFIX, Qwen3Reranker

_verify_spec = importlib.util.spec_from_file_location(
    "verify_eval_qwen_tests", Path(__file__).resolve().parents[2] / "eval" / "scripts" / "verify_eval.py",
)
_verify_module = importlib.util.module_from_spec(_verify_spec)
_verify_spec.loader.exec_module(_verify_module)


class FakeTokenizer:
    padding_side = "right"
    pad_token_id = 0
    eos_token = "<eos>"
    eos_token_id = 0

    def encode(self, text, add_special_tokens=False):
        if text == "yes":
            return [7]
        if text == "no":
            return [8]
        if text == PREFIX:
            return [1, 2]
        if text == SUFFIX:
            return [3, 4, 5]
        return list(range(9, 9 + max(1, len(text.split()))))

    def convert_tokens_to_ids(self, text):
        return self.encode(text)[0]

    def __call__(self, texts, **kwargs):
        limit = kwargs["max_length"]
        return {"input_ids": [self.encode(text)[:limit] for text in texts]}

    def pad(self, encoded, **kwargs):
        rows = encoded["input_ids"]
        width = max(map(len, rows))
        ids = [[0] * (width - len(row)) + row for row in rows]
        mask = [[0] * (width - len(row)) + [1] * len(row) for row in rows]
        return {"input_ids": torch.tensor(ids), "attention_mask": torch.tensor(mask)}


class FakeModel:
    device = torch.device("cpu") if torch is not None else None

    def eval(self):
        return self

    def __call__(self, input_ids, attention_mask):
        batch, length = input_ids.shape
        logits = torch.full((batch, length, 16), -20.0)
        # Only the final position contains the intended binary scores.
        logits[:, 0, 7] = 20.0
        signal = input_ids.sum(dim=1).float() / 100.0
        logits[:, -1, 7] = signal
        logits[:, -1, 8] = -signal
        return type("Output", (), {"logits": logits})()


def scorer(batch_size=2, max_length=12):
    return Qwen3Reranker(
        tokenizer=FakeTokenizer(), causal_model=FakeModel(), device="cpu",
        dtype="float32", batch_size=batch_size, max_length=max_length,
    )


@unittest.skipUnless(torch is not None, "dense/local model dependencies are not installed")
class Qwen3RerankerTests(unittest.TestCase):
    def test_prompt_labels_last_logits_and_score_shape(self):
        model = scorer()
        self.assertEqual(model.yes_token_id, 7)
        self.assertEqual(model.no_token_id, 8)
        scores = model.score_documents("query", ["one", "two words", "three words here"])
        self.assertEqual(len(scores), 3)
        self.assertTrue(all(0.0 <= score <= 1.0 for score in scores))
        self.assertTrue(all(score < 0.999 for score in scores))
        self.assertEqual(model.metadata()["score_method"], "softmax_yes_over_final_yes_no_logits")

    def test_truncation_reserves_complete_assistant_suffix_and_left_pads(self):
        model = scorer(max_length=9)
        batch = model._prepare_batch("long query content", ["very long document " * 20, "short"])
        for row in batch["input_ids"].tolist():
            self.assertEqual(row[-3:], [3, 4, 5])
        self.assertEqual(model.tokenizer.padding_side, "left")
        self.assertLessEqual(batch["input_ids"].shape[1], 9)

    def test_batch_sizes_are_numerically_equivalent(self):
        documents = ["a", "b c", "d e f", "g h i j"]
        one = scorer(batch_size=1).score_documents("q", documents)
        many = scorer(batch_size=4).score_documents("q", documents)
        torch.testing.assert_close(torch.tensor(one), torch.tensor(many), rtol=1e-6, atol=1e-6)

class RerankerIntegrationContractTests(unittest.TestCase):
    def test_extended_matrix_expected_runs_are_config_driven(self):
        selected = ("aiteamvn-hybrid", "all-models-multi-hybrid")
        paths = expected_matrix_runs(
            ["qwen"], retrieval_names=EXTENDED_RETRIEVAL_NAMES,
            rerankable_names=selected,
        )
        self.assertEqual(len(EXTENDED_RETRIEVAL_NAMES), 15)
        self.assertEqual(len(paths), 17)
        self.assertIn("all-models-multi-hybrid/rerank/qwen", paths)
        self.assertNotIn("jina-hybrid/rerank/qwen", paths)
    def test_qwen_factory_does_not_read_cohere_credentials(self):
        fake = unittest.mock.Mock()
        fake.metadata.return_value = {"backend": "qwen3"}
        with patch("vietraglab.rerank.factory.Qwen3Reranker", return_value=fake), \
             patch("vietraglab.rerank.factory.load_api_key") as one_key, \
             patch("vietraglab.rerank.factory.load_api_keys") as many_keys:
            result, metadata = create_reranker(backend="qwen3")
        self.assertIs(result, fake)
        self.assertEqual(metadata["backend"], "qwen3")
        one_key.assert_not_called()
        many_keys.assert_not_called()

    def test_matrix_has_7_baselines_and_9_hybrid_reranks(self):
        paths = expected_matrix_runs(["cohere", "nemotron_rerank_1b", "qwen3_reranker_0_6b"])
        self.assertEqual(len(BASELINE_NAMES), 7)
        self.assertEqual(RERANKABLE_NAMES, ("e5-hybrid", "openai-hybrid", "multi-hybrid"))
        self.assertEqual(len(paths), 16)
        self.assertEqual(len(set(paths)), 16)
        self.assertFalse(any(path.startswith("bm25/rerank/") for path in paths))
        self.assertFalse(any(path.startswith("e5-dense/rerank/") for path in paths))
        self.assertFalse(any(path.startswith("openai-dense/rerank/") for path in paths))
        self.assertFalse(any(path.startswith("multi-dense/rerank/") for path in paths))

    def test_retrieval_only_matrix_has_seven_baselines(self):
        self.assertEqual(expected_matrix_runs([]), list(BASELINE_NAMES))

    def test_three_branches_share_each_original_source_and_settings(self):
        paths = expected_matrix_runs(["cohere", "nemotron_rerank_1b", "qwen3_reranker_0_6b"])
        sources = {
            f"hash-{index}": [
                {"backend": backend, "top_k": 50, "window_words": 0,
                 "window_overlap": 64, "max_windows": 8}
                for backend in ("cohere", "nemotron", "qwen3")
            ]
            for index in range(3)
        }
        _verify_module._validate_rerank_matrix_sources(paths, sources)
        sources["hash-0"][2]["top_k"] = 40
        with self.assertRaisesRegex(ValueError, "top-k/window"):
            _verify_module._validate_rerank_matrix_sources(paths, sources)


if __name__ == "__main__":
    unittest.main()
