import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vietraglab.query_formula.qwen import contract


class QwenActivationTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("qwen_activation", "eval/scripts/recovery/activate_qwen_query_campaign.py")
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.config = Path("eval/configs/query-rewriter.qwen3-4b.json")
        self.contract = contract(json.loads(self.config.read_text()))
        self.args = SimpleNamespace(old_job=root / "old", output=root / "activation", snapshot=root / "snapshot",
            config=self.config, model_setup=root / "setup", campaign=root / "campaign", assets=root / "assets.json", job_root=root / "new")
        repair = self.args.old_job / "deferred-recovery/attempt-0001"
        repair.mkdir(parents=True)
        (repair / "report.json").write_text(json.dumps({"status": "SUCCEEDED"}))
        (self.args.old_job / "job.json").write_text(json.dumps({"llm_model": "offline-gpt"}))
        self.args.snapshot.mkdir()
        (self.args.snapshot / "manifest.json").write_text(json.dumps({"query_rewriter_contract": self.contract, "source_hashes": {}}))

    def execute(self, old_active=False, setup_status="SUCCEEDED", offline_model="offline-gpt"):
        def status(path):
            if path == self.args.old_job:
                return {"writer_active": old_active}
            return {"effective_status": setup_status, "query_rewriter_contract": self.contract}
        with patch.object(self.module, "process_status", side_effect=status), \
             patch.object(self.module, "_dotenv_value", return_value=offline_model), \
             patch.object(self.module.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as launch:
            result = self.module.run(self.args)
        return result, launch

    def test_active_old_writer_prevents_any_new_producer(self):
        result, launch = self.execute(old_active=True)
        self.assertEqual(result, 1)
        launch.assert_not_called()

    def test_failed_smoke_prevents_paid_offline_resume_and_gpt_query_fallback(self):
        result, launch = self.execute(setup_status="BLOCKED")
        self.assertEqual(result, 1)
        launch.assert_not_called()
        state = json.loads((self.args.output / "process.json").read_text())
        self.assertEqual(state["status"], "BLOCKED")

    def test_offline_model_cannot_change_during_query_migration(self):
        result, launch = self.execute(offline_model="different-model")
        self.assertEqual(result, 1)
        launch.assert_not_called()

    def test_ready_gate_uses_snapshot_query_producer(self):
        result, launch = self.execute()
        self.assertEqual(result, 0)
        self.assertIn("vietraglab.evaluation.qwen_campaign_job", launch.call_args.args[0])
        self.assertEqual(launch.call_args.kwargs["env"]["PYTHONPATH"], str(self.args.snapshot / "src"))
        self.assertEqual(launch.call_args.kwargs["env"]["TRANSFORMERS_OFFLINE"], "1")

    def test_subsequent_recovery_must_preserve_frozen_provenance(self):
        previous = self.args.old_job / "job.json"
        previous.write_text(json.dumps({"llm_model": "offline-gpt", "producer_sha256": "frozen", "factual_audit": {"model": "offline-gpt"}}))
        report = self.args.old_job / "subsequent-report.json"
        report.write_text(json.dumps({"status": "SUCCEEDED", "policy": "source-backed-candidate-correction-v1",
                                     "producer_sha256": "changed", "audit_contract": {"model": "offline-gpt"}}))
        self.args.recovery_report = report
        result, launch = self.execute()
        self.assertEqual(result, 1)
        launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
