import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from vietraglab.evaluation.campaign_progress import atomic_json
from vietraglab.evaluation.parallel_query_campaign import GuardedQwen, composite, migrate_score_cache


class ParallelQueryCampaignTests(unittest.TestCase):
    def test_composite_counts_external_reference_once_and_live_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = [{"dataset": "CSConDa", "id": method, "plan": "paper"} for method in ("a", "b", "c")]
            atomic_json(root / "target.json", {"methods": rows})
            atomic_json(root / "references.json", [{"dataset": "CSConDa", "method": "a"}])
            for method, state in (("a", "SUCCEEDED"), ("b", "SUCCEEDED"), ("c", "RUNNING")):
                attempt = root / "campaigns/pyvi-fast-2026-11-18-CSConDa/datasets/CSConDa/paper" / method / "attempt-0001"
                attempt.mkdir(parents=True)
                atomic_json(attempt / "execution.status.json", {"status": state})
            self.assertEqual(composite(root)["CSConDa"], {"done": 2, "target": 3})

    def test_score_cache_derivation_reuses_immutable_array_and_rejects_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "old/shared-score-cache/key"
            old.mkdir(parents=True)
            identity = {"dataset_identity": {"dataset_sha256": "frozen"}, "shape": [2, 2],
                        "source_hashes": {"transformations/retrieval.py": "original"}}
            np.save(old / "scores.npy", np.eye(2))
            digest = hashlib.sha256((old / "scores.npy").read_bytes()).hexdigest()
            atomic_json(old / "metadata.json", {"identity": identity, "array_sha256": digest, "dtype": "float64"})
            atomic_json(root / "assets.json", {"CSConDa": {"dataset_identity": identity["dataset_identity"]}})
            campaign = root / "new"
            campaign.mkdir()
            with patch("vietraglab.evaluation.parallel_query_campaign.OLD", root / "old"):
                self.assertEqual(migrate_score_cache(root, "CSConDa", campaign), 1)
                header = next((campaign / "shared-score-cache").glob("*/metadata.json"))
                derived = json.loads(header.read_text())
                self.assertEqual(derived["array_sha256"], digest)
                self.assertEqual((header.parent / "scores.npy").resolve(), (old / "scores.npy").resolve())
                self.assertNotEqual(derived["identity"]["source_hashes"], identity["source_hashes"])
                self.assertEqual(migrate_score_cache(root, "CSConDa", campaign), 1)
                (old / "scores.npy").write_bytes(b"corrupt")
                with self.assertRaisesRegex(ValueError, "changed"):
                    migrate_score_cache(root, "CSConDa", campaign)

    def test_qwen_memory_gate_loads_only_after_headroom_is_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            rewriter = object.__new__(GuardedQwen)
            rewriter.model = None
            rewriter.root = Path(tmp)
            rewriter.status = type("Status", (), {"update": lambda self, **fields: None})()
            with patch("vietraglab.evaluation.parallel_query_campaign.release_memory"), \
                 patch("vietraglab.evaluation.parallel_query_campaign.available_gib", side_effect=[23, 23, 25, 25]), \
                 patch("vietraglab.evaluation.parallel_query_campaign.time.sleep") as sleep, \
                 patch("vietraglab.evaluation.parallel_query_campaign.QwenQueryReformulator._load") as load:
                rewriter._load()
                sleep.assert_called_once_with(5)
                load.assert_called_once()


if __name__ == "__main__":
    unittest.main()
