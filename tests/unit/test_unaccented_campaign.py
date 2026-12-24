import json
import tempfile
import unittest
from pathlib import Path

from vietraglab.data import RetrievalDataset, dataset_fingerprints, load_prepared_dataset, save_dataset
from vietraglab.evaluation.experiment_matrix import DATASETS
from vietraglab.evaluation.unaccented_campaign import (
    perturb_dataset,
    prepare_bindings,
    remove_accents,
    validate_runtime_transition,
)


class UnaccentedCampaignTests(unittest.TestCase):
    def test_platform_transition_preserves_code_and_other_environment_contracts(self):
        before = {"source_hashes": {"search.py": "same"},
                  "environment": {"platform": "old-kernel", "numpy": "2.2.6", "logical_cpu_count": 16}}
        after = {**before, "environment": {**before["environment"], "platform": "new-kernel"}}
        validate_runtime_transition(before, after)
        with self.assertRaisesRegex(ValueError, "source differs"):
            validate_runtime_transition(before, {**after, "source_hashes": {"search.py": "changed"}})
        with self.assertRaisesRegex(ValueError, "more than"):
            validate_runtime_transition(before, {**after, "environment": {**after["environment"], "numpy": "changed"}})

    def dataset(self):
        return RetrievalDataset(["ĐƯỜNG Trường học 2026?", "ở đâu?"],
                                ["Văn bản có dấu"], [[0], [0]], ["q1", "q2"], ["parent-1"])

    def test_pyvi_returns_text_and_preserves_frozen_relevance(self):
        original = self.dataset()
        result = perturb_dataset(original)
        self.assertEqual(result.questions, ["DUONG Truong hoc 2026?", "o dau?"])
        self.assertIsInstance(remove_accents("có dấu"), str)
        self.assertEqual(result.contexts, original.contexts)
        self.assertEqual(result.gold_lists, original.gold_lists)
        self.assertEqual(result.qids, original.qids)
        self.assertEqual(result.doc_ids, original.doc_ids)
        self.assertNotEqual(dataset_fingerprints(original)["dataset_sha256"],
                            dataset_fingerprints(result)["dataset_sha256"])
        self.assertEqual(dataset_fingerprints(original)["corpus_sha256"],
                         dataset_fingerprints(result)["corpus_sha256"])
        self.assertEqual(original.questions[1], "ở đâu?")

    def test_pyvi_empty_query_blocks_instead_of_silent_fallback(self):
        source = RetrievalDataset(["中文"], ["văn bản"], [[0]], ["q"], ["d"])
        with self.assertRaisesRegex(ValueError, "empty query"):
            perturb_dataset(source)

    def test_derivation_is_idempotent_and_never_reuses_accented_query_caches(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.json.gz"
            save_dataset(self.dataset(), str(source), metadata={"max_pairs": 1000})
            index = root / "raw"
            index.mkdir()
            (index / "manifest.json").write_text(json.dumps({"dataset_identity": dataset_fingerprints(self.dataset())}))
            (index / "records.json").write_text("[]")
            (index / "embeddings.npy").write_bytes(b"fixture")
            original = {name: {"prepared_dataset": str(source), "dataset_identity": dataset_fingerprints(self.dataset()),
                "indexes": {"e5": {"raw": str(index)}}, "reformulations": "old-rewrite",
                "query_vectors": {mode: {"e5": {"vectors": "old.npy", "metadata": "old.json"}}
                                  for mode in ("original", "reformulated")}} for name in DATASETS}
            before = source.read_bytes()
            first, summary = prepare_bindings(original, root / "new", {"model": "Qwen"})
            derived_path = Path(first[DATASETS[0]]["prepared_dataset"])
            derived_bytes = derived_path.read_bytes()
            second, summary2 = prepare_bindings(original, root / "new", {"model": "Qwen"})
            self.assertEqual(first, second)
            self.assertEqual(summary, summary2)
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(derived_path.read_bytes(), derived_bytes)
            for name in DATASETS:
                binding = first[name]
                ds, _ = load_prepared_dataset(binding["prepared_dataset"])
                self.assertEqual(ds.questions[1], "o dau?")
                self.assertNotEqual(binding["reformulations"], "old-rewrite")
                self.assertNotEqual(binding["query_vectors"]["original"]["e5"]["vectors"], "old.npy")
                self.assertEqual(original[name]["query_vectors"]["original"]["e5"]["vectors"], "old.npy")
                view = Path(binding["indexes"]["e5"]["raw"])
                self.assertEqual((view / "embeddings.npy").resolve(), (index / "embeddings.npy").resolve())
                self.assertEqual(json.loads((view / "manifest.json").read_text())["dataset_identity"],
                                 dataset_fingerprints(ds))
            source_metadata = json.loads((index / "manifest.json").read_text())
            self.assertEqual(source_metadata["dataset_identity"], dataset_fingerprints(self.dataset()))


if __name__ == "__main__":
    unittest.main()
