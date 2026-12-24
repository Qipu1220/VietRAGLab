import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np

from vietraglab.retrieval.openai import batches, token_count, truncate_right
from vietraglab.retrieval.store import _cache_key, encode_texts


def response(inputs, dimension=2):
    data = [SimpleNamespace(index=index, embedding=[float(index + 1)] + [1.0] * (dimension - 1))
            for index, _ in enumerate(inputs)]
    return SimpleNamespace(
        data=data,
        usage=SimpleNamespace(prompt_tokens=len(inputs) * 2, total_tokens=len(inputs) * 2),
    )


class OpenAIEmbeddingTests(unittest.TestCase):
    def client(self):
        factory = MagicMock()
        module = SimpleNamespace(OpenAI=factory)
        return factory, patch.dict(sys.modules, {"openai": module})

    def test_batching_respects_item_and_token_limits_and_preserves_order(self):
        factory, module = self.client()
        call = factory.return_value.embeddings.create
        call.side_effect = lambda **kwargs: response(kwargs["input"])
        telemetry = {}
        with module, patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"), \
             patch("vietraglab.retrieval.openai.token_count", return_value=2):
            vectors = encode_texts(
                ["a", "b", "c"], model_name="text-embedding-3-large", backend="openai",
                batch_size=3, max_batch_tokens=4, telemetry=telemetry,
            )
        self.assertEqual(call.call_count, 2)
        self.assertEqual(call.call_args_list[0].kwargs["input"], ["a", "b"])
        self.assertEqual(call.call_args_list[1].kwargs["input"], ["c"])
        self.assertEqual(vectors.shape, (3, 2))
        self.assertEqual(telemetry["api_requests_current"], 2)
        self.assertEqual(telemetry["input_tokens_current"], 6)
        self.assertEqual(
            batches([1] * 2050, batch_size=3000, max_batch_tokens=300000),
            [(0, 2048), (2048, 2050)],
        )

    def test_input_limit_is_checked_before_key_or_api_and_never_truncated(self):
        with patch("vietraglab.retrieval.openai.token_count", return_value=10), \
             patch("vietraglab.retrieval.openai.load_api_key") as key:
            with self.assertRaisesRegex(ValueError, "was not truncated"):
                encode_texts(
                    ["too long"], model_name="model", backend="openai", batch_size=1,
                    max_input_tokens=9,
                )
            key.assert_not_called()

    def test_right_truncation_is_explicit_preserves_order_and_reports_metadata(self):
        factory, module = self.client()
        call = factory.return_value.embeddings.create
        call.side_effect = lambda **kwargs: response(kwargs["input"])
        telemetry = {}
        counts = {"short": 1, "too long": 4}
        with module, patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"), \
             patch(
                 "vietraglab.retrieval.openai.token_count",
                 side_effect=lambda text, _model: counts[text],
             ), patch(
                 "vietraglab.retrieval.openai.truncate_right", return_value=("cut", 2)
             ) as truncate:
            encode_texts(
                ["short", "too long"], model_name="model", backend="openai", batch_size=2,
                max_input_tokens=2, long_input_strategy="right_truncate", telemetry=telemetry,
            )
        self.assertEqual(call.call_args.kwargs["input"], ["short", "cut"])
        truncate.assert_called_once_with("too long", model_name="model", max_tokens=2)
        self.assertEqual(telemetry["long_input"]["truncated_inputs"], 1)
        self.assertEqual(telemetry["long_input"]["max_tokens_before"], 4)
        self.assertEqual(telemetry["long_input"]["max_tokens_after"], 2)

    @unittest.skipUnless(importlib.util.find_spec("tiktoken"), "production tokenizer not installed")
    def test_unicode_token_boundary_stays_a_source_prefix_and_fits_before_api(self):
        text = "Tôi đã lan tỏa thông tin."
        model = "text-embedding-3-large"
        # Six cl100k tokens end inside 'ỏ'. The old replacement-character
        # decode produced seven tokens and refused the embedding request.
        truncated, count = truncate_right(text, model_name=model, max_tokens=6)
        self.assertTrue(text.startswith(truncated))
        self.assertNotIn("\ufffd", truncated)
        self.assertLessEqual(count, 6)
        self.assertEqual(count, token_count(truncated, model))
        factory, module = self.client()
        call = factory.return_value.embeddings.create
        call.side_effect = lambda **kwargs: response(kwargs["input"])
        telemetry = {}
        with module, patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"):
            encode_texts([text], model_name=model, backend="openai", batch_size=1,
                         max_input_tokens=6, long_input_strategy="right_truncate", telemetry=telemetry)
        self.assertEqual(call.call_args.kwargs["input"], [truncated])
        self.assertEqual(telemetry["long_input"]["truncated_inputs"], 1)
        self.assertLessEqual(telemetry["long_input"]["max_tokens_after"], 6)

    def test_right_truncation_rejects_nonpositive_limits(self):
        for limit in [0, -1]:
            with self.subTest(limit=limit), self.assertRaisesRegex(ValueError, "positive token limit"):
                truncate_right("text", model_name="text-embedding-3-large", max_tokens=limit)

    @unittest.skipUnless(importlib.util.find_spec("tiktoken"), "production tokenizer not installed")
    def test_truncation_fix_versions_only_oversized_cache_inputs(self):
        common = {"backend": "openai", "model_name": "text-embedding-3-large",
                  "prefix": "", "dimension": 3072, "max_input_tokens": 6,
                  "long_input_strategy": "right_truncate"}
        _, short = _cache_key(["short"], **common)
        _, long = _cache_key(["Tôi đã lan tỏa thông tin."], **common)
        self.assertNotIn("truncation_revision", short)
        self.assertEqual(long["truncation_revision"], "utf8-prefix-v2")

    def test_transient_errors_retry_only_up_to_the_configured_limit(self):
        class RateLimitError(Exception):
            pass

        factory, module = self.client()
        call = factory.return_value.embeddings.create
        call.side_effect = [RateLimitError("wait"), response(["a"])]
        with module, patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"), \
             patch("vietraglab.retrieval.openai.token_count", return_value=1), \
             patch("vietraglab.retrieval.openai.time.sleep") as sleep:
            encode_texts(
                ["a"], model_name="model", backend="openai", batch_size=1,
                max_retries=1, retry_base_seconds=0.25,
            )
        self.assertEqual(call.call_count, 2)
        sleep.assert_called_once_with(0.25)

        factory, module = self.client()
        factory.return_value.embeddings.create.side_effect = ValueError("permanent")
        with module, patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"), \
             patch("vietraglab.retrieval.openai.token_count", return_value=1):
            with self.assertRaisesRegex(RuntimeError, "1 attempt"):
                encode_texts(["a"], model_name="model", backend="openai", batch_size=1)
        self.assertEqual(factory.return_value.embeddings.create.call_count, 1)

    def test_malformed_response_is_an_error(self):
        factory, module = self.client()
        factory.return_value.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(index=1, embedding=[1.0, 0.0])], usage={},
        )
        with module, patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"), \
             patch("vietraglab.retrieval.openai.token_count", return_value=1):
            with self.assertRaisesRegex(RuntimeError, "invalid embedding indexes"):
                encode_texts(["a"], model_name="model", backend="openai", batch_size=1)

    def test_cache_hit_and_invalidation_inputs(self):
        factory, module = self.client()
        call = factory.return_value.embeddings.create
        call.side_effect = lambda **kwargs: response(kwargs["input"], kwargs.get("dimensions", 2))
        with tempfile.TemporaryDirectory() as directory, module, \
             patch("vietraglab.retrieval.openai.load_api_key", return_value="fake"), \
             patch("vietraglab.retrieval.openai.token_count", return_value=1):
            base = dict(
                model_name="model-a", backend="openai", batch_size=2,
                cache_dir=directory, dimension=2,
            )
            first_usage, second_usage = {}, {}
            first = encode_texts(["a", "b"], telemetry=first_usage, **base)
            second = encode_texts(["a", "b"], telemetry=second_usage, **base)
            np.testing.assert_array_equal(first, second)
            self.assertFalse(first_usage["cache_hit"])
            self.assertTrue(second_usage["cache_hit"])
            self.assertEqual(second_usage["api_requests_current"], 0)
            self.assertEqual(call.call_count, 1)
            encode_texts(["changed", "b"], **base)
            encode_texts(["a", "b"], prefix="query: ", **base)
            encode_texts(["a", "b"], **{**base, "model_name": "model-b"})
            self.assertEqual(call.call_count, 4)
            self.assertEqual(len(list(Path(directory).glob("*.npy"))), 4)

    def test_cache_key_includes_dimension_and_embedding_configuration(self):
        key_a, _ = _cache_key(["text"], backend="openai", model_name="m", prefix="", dimension=2)
        key_b, _ = _cache_key(["text"], backend="openai", model_name="m", prefix="", dimension=3)
        key_c, _ = _cache_key(["text"], backend="sentence-transformers", model_name="m", prefix="", dimension=2)
        key_d, _ = _cache_key(
            ["text"], backend="openai", model_name="m", prefix="", dimension=2,
            long_input_strategy="right_truncate",
        )
        key_e, _ = _cache_key(
            ["text"], backend="openai", model_name="m", prefix="", dimension=2,
            max_input_tokens=4096,
        )
        self.assertEqual(len({key_a, key_b, key_c, key_d, key_e}), 5)


if __name__ == "__main__":
    unittest.main()
