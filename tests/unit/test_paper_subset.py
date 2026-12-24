import csv
import json
import tempfile
import unittest
from pathlib import Path

from vietraglab.data import load_prepared_dataset
from vietraglab.evaluation.paper_subset import freeze_subset, normalization_key, sample_pair_indices
from vietraglab.evaluation.score_cache import ScoreCache


class PaperSubsetTests(unittest.TestCase):
    def test_sampler_matches_upstream_randomstate_unique_then_filler_order(self):
        contexts = ["a", "a", "b", "c", "c", "d"]
        self.assertEqual(sample_pair_indices(contexts, 4, 42), [0, 5, 2, 4])
        self.assertEqual(sample_pair_indices(contexts, 1000, 42), [0, 5, 2, 4, 1, 3])
        self.assertEqual(normalization_key(" Ａ\u200b\nB  "), "AB")
        self.assertEqual(normalization_key("A"), "A")

    def test_freeze_preserves_rows_native_parents_and_idempotent_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with (root / "CSConDa.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=["qid", "doc_id", "question", "context"])
                writer.writeheader()
                for qid, doc, text in (("q", "d0", "alpha"), ("q", "d1", "beta"), ("r", "d0", "alpha")):
                    writer.writerow({"qid": qid, "doc_id": doc, "question": qid + "?", "context": text})
            meta, status = freeze_subset("CSConDa", root, root / "samples")
            self.assertEqual(status, "SUCCEEDED")
            path = root / "samples/CSConDa/dataset.json.gz"
            before = path.read_bytes()
            data, _ = load_prepared_dataset(str(path))
            self.assertEqual(len(data.qids), 3)
            self.assertEqual(len(set(data.qids)), 3)
            self.assertEqual(set(data.doc_ids), {"d0", "d1"})
            self.assertEqual(meta["num_documents"], 2)
            freeze_subset("CSConDa", root, root / "samples")
            self.assertEqual(path.read_bytes(), before)

    def test_missing_external_gold_blocks_instead_of_using_upstream_identity_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "ZaloLegalQA").mkdir()
            (root / "ZaloLegalQA/dataset.csv").write_text("qid,doc_id,question,context\nq0,d0,q?,alpha\n")
            (root / "ZaloLegalQA/all.jsonl").write_text(json.dumps({"query-id": "q0", "corpus-id": "missing", "score": 1}) + "\n")
            _, status = freeze_subset("ZaloLegalQA", root, root / "samples")
            self.assertEqual(status, "BLOCKED")
            self.assertFalse((root / "samples/ZaloLegalQA/dataset.json.gz").exists())

    def test_invalid_score_cache_is_rejected(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as temp:
            cache = ScoreCache(temp)
            _, info = cache.get_or_build({"fixture": "a"}, (2, 2), lambda i: np.array([[i, -np.inf]]))
            path = Path(info["path"])
            path.write_bytes(path.read_bytes() + b"invalid")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                cache.get_or_build({"fixture": "a"}, (2, 2), lambda i: self.fail("invalid cache must not recompute"))


if __name__ == "__main__":
    unittest.main()
