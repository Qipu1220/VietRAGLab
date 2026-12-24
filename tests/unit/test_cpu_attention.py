import importlib.util
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from vietraglab.retrieval.e5 import _cpu_sdpa_forward


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional dense runtime not installed")
class CpuAttentionTests(unittest.TestCase):
    def test_fp32_eval_matches_reference_with_padding_and_custom_scale(self):
        import torch

        generator = torch.Generator().manual_seed(42)
        qkv = torch.randn(2, 37, 3, 4, 16, generator=generator)
        padding = torch.ones((2, 37), dtype=torch.bool)
        padding[0, -7:] = False
        for mask in [None, padding]:
            with self.subTest(padding=mask is not None):
                attention = SimpleNamespace(training=False, causal=False, softmax_scale=.125)
                q, k, v = qkv.unbind(dim=2)
                logits = torch.einsum("bthd,bshd->bhts", q, k * .125)
                if mask is not None:
                    additive = torch.full(mask.shape, -10000.0)
                    additive.masked_fill_(mask, 0.0)
                    logits += additive[:, None, None, :]
                reference = torch.einsum("bhts,bshd->bthd", torch.softmax(logits, dim=-1), v)
                actual = _cpu_sdpa_forward(attention, qkv, key_padding_mask=mask)
                torch.testing.assert_close(actual, reference, atol=2e-6, rtol=2e-5)

    def test_training_and_causal_attention_keep_original_implementation(self):
        import torch

        qkv = torch.ones((1, 3, 3, 2, 4))
        for training, causal in [(True, False), (False, True)]:
            with self.subTest(training=training, causal=causal):
                original = Mock(return_value="reference")
                attention = SimpleNamespace(training=training, causal=causal,
                                            _vietraglab_original_forward=original)
                self.assertEqual(_cpu_sdpa_forward(attention, qkv), "reference")
                original.assert_called_once_with(qkv, causal=None, key_padding_mask=None)


if __name__ == "__main__":
    unittest.main()
