import unittest
from unittest.mock import patch

import numpy as np

from vietraglab.transformations.retrieval import combine_parent_channels, rank_parent_scores


class AlignedFusionTests(unittest.TestCase):
    def check_reference(self, channels, **kwargs):
        actual = combine_parent_channels(channels, **kwargs)
        with patch("vietraglab.transformations.aligned_fusion.aligned_parent_channels", return_value=None):
            reference = combine_parent_channels(channels, **kwargs)
        self.assertEqual(actual[0], reference[0])
        np.testing.assert_array_equal(actual[1], reference[1], strict=True)
        self.assertEqual(rank_parent_scores(*actual, 100), rank_parent_scores(*reference, 100))

    def test_exact_scores_and_stable_ties_with_missing_channels(self):
        rng = np.random.default_rng(42)
        for dtype in (np.float32, np.float64):
            for size in (1, 31, 1000):
                parents = [f"p{i}" for i in range(size)]
                channels = {str(i): (parents, rng.normal(size=(3, size)).astype(dtype)) for i in range(4)}
                channels["0"][1][0] = 1
                channels["1"][1][1] = -np.inf
                channels["2"][1][:, ::3] = -np.inf
                for normalize in (False, True):
                    self.check_reference(channels, weights={"0": .1, "1": 0, "2": .2, "3": .7},
                                         normalize_available_weights=normalize)

    def test_general_alignment_reordered_missing_and_duplicate_parents(self):
        for parents in (["c", "a"], ["a", "a"], ["a", "b"]):
            self.check_reference({"a": (["a", "b"], np.array([[1., -np.inf]])),
                                  "b": (parents, np.array([[0., 2.]]))})

    def test_zero_and_invalid_weights(self):
        channels = {"a": (["a", "b"], np.array([[1., -np.inf]]))}
        self.check_reference(channels, weights={"a": 0}, normalize_available_weights=True)
        with self.assertRaisesRegex(ValueError, "negative"):
            combine_parent_channels(channels, weights={"a": -1})


if __name__ == "__main__":
    unittest.main()
