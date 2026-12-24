import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from vietraglab.evaluation.campaign_progress import WriterLock
from vietraglab.transformations.models import SourceDocument

SCRIPT = Path(__file__).resolve().parents[2] / "eval/scripts/recovery/recover_transform_parents.py"
SPEC = importlib.util.spec_from_file_location("targeted_transform_recovery", SCRIPT)
RECOVERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RECOVERY)


class TargetedRecoveryTests(unittest.TestCase):
    def test_frozen_hashes_validate_loaded_snapshot_instead_of_live_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            code = Path(directory) / "src/vietraglab"
            producer = code / "evaluation/paper_campaign_job.py"
            producer.parent.mkdir(parents=True)
            producer.write_text("frozen producer")
            dependency = code / "transformations/runner.py"
            dependency.parent.mkdir()
            dependency.write_text("frozen runner")
            frozen = {"producer_sha256": hashlib.sha256(producer.read_bytes()).hexdigest(),
                      "producer_dependencies": {"transformations/runner.py": hashlib.sha256(dependency.read_bytes()).hexdigest()}}
            with patch.object(RECOVERY.paper_campaign_job, "__file__", str(producer)):
                self.assertEqual(RECOVERY.validate_loaded_producer(frozen), code)
                dependency.write_text("changed runner")
                with self.assertRaisesRegex(ValueError, "dependency changed: transformations/runner.py"):
                    RECOVERY.validate_loaded_producer(frozen)

    def argv(self, root):
        return [str(SCRIPT), "--job-root", str(root), "--assets", str(root / "assets.json"),
                "--dataset", "CSConDa", "--parents", "p1", "--output", str(root / "recovery")]

    def test_active_producer_prevents_recovery_before_paid_client_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with WriterLock(root), patch.object(sys, "argv", self.argv(root)), \
                    patch.object(RECOVERY, "prepare") as prepare, \
                    patch.object(RECOVERY, "OpenAIJSONClient") as client:
                with self.assertRaisesRegex(RuntimeError, "active writer"):
                    RECOVERY.main()
                prepare.assert_not_called()
                client.assert_not_called()

    def test_strict_runner_failure_persists_blocked_report_and_releases_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frozen = {"producer_sha256": "producer", "factual_audit": {}}
            prepared = (frozen, SimpleNamespace(model="test-model"), None, None,
                        [SourceDocument("CSConDa", "p1", "public corpus")])
            auditor = Mock(contract={}, usage={"requests": 1})
            runner = Mock()
            runner.transform.side_effect = RuntimeError("transformation failed for 1 source document")
            with patch.object(sys, "argv", self.argv(root)), \
                    patch.object(RECOVERY, "prepare", return_value=prepared), \
                    patch.object(RECOVERY, "OpenAIJSONClient"), \
                    patch.object(RECOVERY, "FactualAuditor", return_value=auditor), \
                    patch.object(RECOVERY, "TransformationRunner", return_value=runner):
                self.assertEqual(RECOVERY.main(), 1)
            report = json.loads((root / "recovery/report.json").read_text())
            status = json.loads((root / "recovery/process.json").read_text())
            self.assertEqual(report["status"], "BLOCKED")
            self.assertEqual(status["status"], "BLOCKED")
            self.assertIn("failed for 1", report["error"])
            with WriterLock(root):
                pass


if __name__ == "__main__":
    unittest.main()
