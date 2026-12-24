import unittest
from unittest.mock import patch

import numpy as np

from vietraglab.data import RetrievalDataset
from vietraglab.retrieval import (
    VectorStore,
    compatible_doc_mapping,
    minmax_rows,
    multi_dense_scores,
    multi_hybrid_scores,
    rankings_from_scores,
    retrieve,
    weighted_multi_dense_scores,
    weighted_multi_hybrid_scores,
)


def store(dataset, embeddings, model):
    return VectorStore(
        dataset,
        np.asarray(embeddings, dtype=np.float32),
        {"model_name": model, "dense_backend": "fake", "dimension": len(embeddings[0])},
    )


class MultiVectorFusionTests(unittest.TestCase):
    def test_full_corpus_minmax_and_constant_branch(self):
        values = np.array([[1.0, 2.0, 101.0], [7.0, 7.0, 7.0]])
        normalized = minmax_rows(values)
        np.testing.assert_allclose(normalized[0], [0.0, 0.01, 1.0])
        np.testing.assert_array_equal(normalized[1], [0.0, 0.0, 0.0])

    def test_fusion_formula_boundaries_and_no_hidden_renormalization(self):
        e5 = np.array([[0.0, 10.0, 5.0]])
        openai = np.array([[8.0, 4.0, 0.0]])
        bm25 = np.array([[0.0, 0.0, 2.0]])
        np.testing.assert_allclose(multi_dense_scores(e5, openai, beta=1), minmax_rows(e5))
        np.testing.assert_allclose(multi_dense_scores(e5, openai, beta=0), minmax_rows(openai))
        expected_dense = 0.5 * minmax_rows(e5) + 0.5 * minmax_rows(openai)
        expected = 0.7 * expected_dense + 0.3 * minmax_rows(bm25)
        np.testing.assert_allclose(
            multi_hybrid_scores(e5, openai, bm25, alpha=0.7, beta=0.5), expected,
        )
        with self.assertRaises(ValueError):
            multi_dense_scores(e5, openai, beta=-0.1)
        with self.assertRaises(ValueError):
            multi_hybrid_scores(e5, openai, bm25, alpha=1.1, beta=0.5)

    def test_ties_are_stable_and_rankings_have_no_duplicates(self):
        rankings, _ = rankings_from_scores(np.array([[1.0, 1.0, 0.0]]), 3)
        self.assertEqual(rankings, [[0, 1, 2]])
        self.assertEqual(len(rankings[0]), len(set(rankings[0])))

    def test_four_branch_weights_dimensions_and_constant_scores(self):
        branches = [
            np.array([[0.0, 1.0, 2.0]]),
            np.array([[9.0, 9.0, 9.0]]),
            np.array([[3.0, 1.0, 2.0]]),
            np.array([[2.0, 4.0, 3.0]]),
        ]
        actual = weighted_multi_dense_scores(branches, weights=[1, 1, 1, 1])
        expected = sum(minmax_rows(branch) for branch in branches) / 4
        np.testing.assert_allclose(actual, expected)
        bm25 = np.array([[0.0, 2.0, 1.0]])
        np.testing.assert_allclose(
            weighted_multi_hybrid_scores(branches, bm25, weights=[1] * 4, alpha=0.6),
            0.6 * expected + 0.4 * minmax_rows(bm25),
        )
        for weights in ([1, 2], [0, 0, 0, 0], [1, -1, 1, 1], [1, float("nan"), 1, 1]):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                weighted_multi_dense_scores(branches, weights=weights)


class IndexCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.primary_dataset = RetrievalDataset(
            ["question"], ["doc A", "doc B"], [[0]], ["q0"], ["d0", "d1"],
        )
        self.secondary_dataset = RetrievalDataset(
            ["question"], ["doc B", "doc A"], [[1]], ["q0"], ["d1", "d0"],
        )
        self.primary = store(self.primary_dataset, [[1, 0], [0, 1]], "e5")
        self.secondary = store(self.secondary_dataset, [[0, 1], [1, 0]], "openai")

    def test_mapping_is_by_doc_id_not_index_order(self):
        self.assertEqual(compatible_doc_mapping(self.primary, self.secondary), [1, 0])
        with patch("vietraglab.retrieval.pipeline.encode_texts", side_effect=[
            np.array([[0.0, 1.0]]), np.array([[1.0, 0.0]]),
        ]):
            rankings, _ = retrieve(
                self.primary, ["question"], method="multi-dense", candidate_k=2,
                batch_size=1, secondary_store=self.secondary, beta=0,
            )
        self.assertEqual(rankings, [[0, 1]])

    def test_vietnamese_dense_query_is_shared_but_prefixes_remain_branch_specific(self):
        with patch("vietraglab.retrieval.pipeline.encode_texts", side_effect=[
            np.array([[1.0, 0.0]]), np.array([[1.0, 0.0]]),
        ]) as encode:
            retrieve(
                self.primary, ["câu hỏi tiếng Việt"], dense_questions=["câu hỏi tiếng Việt"],
                method="multi-dense", candidate_k=2, batch_size=1,
                query_prefix="query: ", secondary_store=self.secondary,
                secondary_query_prefix="", beta=0.5,
            )
        self.assertEqual(encode.call_args_list[0].args[0], ["câu hỏi tiếng Việt"])
        self.assertEqual(encode.call_args_list[0].kwargs["prefix"], "query: ")
        self.assertEqual(encode.call_args_list[1].args[0], ["câu hỏi tiếng Việt"])
        self.assertEqual(encode.call_args_list[1].kwargs["prefix"], "")

    def test_same_count_but_different_mapping_or_dataset_is_rejected_before_embedding(self):
        incompatible = RetrievalDataset(
            ["question"], ["different", "doc A"], [[1]], ["q0"], ["d1", "d0"],
        )
        bad = store(incompatible, [[0, 1], [1, 0]], "openai")
        with patch("vietraglab.retrieval.pipeline.encode_texts") as encode:
            with self.assertRaisesRegex(ValueError, "same corpus"):
                retrieve(
                    self.primary, ["question"], method="multi-dense", candidate_k=2,
                    batch_size=1, secondary_store=bad,
                )
            encode.assert_not_called()

    def test_different_embedding_dimensions_and_four_indexes_fuse(self):
        third = store(self.primary_dataset, [[1, 0, 0], [0, 1, 0]], "third")
        fourth = store(self.secondary_dataset, [[0, 0, 1, 0], [1, 0, 0, 0]], "fourth")
        with patch("vietraglab.retrieval.pipeline.encode_texts", side_effect=[
            np.array([[1.0, 0.0]]),
            np.array([[1.0, 0.0]]),
            np.array([[1.0, 0.0, 0.0]]),
            np.array([[1.0, 0.0, 0.0, 0.0]]),
        ]):
            rankings, _ = retrieve(
                self.primary, ["question"], method="multi-dense", candidate_k=2,
                batch_size=1, additional_stores=[self.secondary, third, fourth],
                dense_weights=[0.25] * 4,
            )
        self.assertEqual(sorted(rankings[0]), [0, 1])

    def test_dense_only_never_calls_elasticsearch(self):
        with patch("vietraglab.retrieval.pipeline.encode_texts",
                   return_value=np.array([[1.0, 0.0]])), \
             patch("vietraglab.retrieval.pipeline.validate_bm25_index") as validate, \
             patch("vietraglab.retrieval.pipeline.elasticsearch_bm25_scores") as lexical:
            retrieve(self.primary, ["question"], method="dense", candidate_k=1, batch_size=1)
        validate.assert_not_called()
        lexical.assert_not_called()


if __name__ == "__main__":
    unittest.main()
