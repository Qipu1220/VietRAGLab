import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "eval/scripts/recovery/wait_and_recover_transform.py"
SPEC = importlib.util.spec_from_file_location("deferred_transform_recovery", SCRIPT)
RECOVERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RECOVERY)


class DeferredRecoveryTests(unittest.TestCase):
    def args(self, directory):
        root = Path(directory)
        return SimpleNamespace(output=root / "watcher", job_root=root / "job",
                               assets=root / "assets.json", dataset="CSConDa",
                               launcher=root / "launcher.sh", session="producer")

    def stopped(self):
        return {"writer_active": False, "effective_status": "BLOCKED", "status": "BLOCKED",
                "dataset": "CSConDa", "stage": "grounded-transformation",
                "error": "RuntimeError: transformation failed for 2 source document(s)"}

    def test_waits_for_writer_then_recovers_one_round_and_requests_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            active = {**self.stopped(), "writer_active": True, "effective_status": "RUNNING", "status": "RUNNING"}
            calls = [SimpleNamespace(returncode=0, stdout=json.dumps({"parents": ["p1", "p2"]})),
                     SimpleNamespace(returncode=0), SimpleNamespace(returncode=0)]
            with patch.object(RECOVERY, "process_status", side_effect=[active, self.stopped()]), \
                    patch.object(RECOVERY.time, "sleep") as sleep, \
                    patch.object(RECOVERY.subprocess, "run", side_effect=calls) as command:
                self.assertEqual(RECOVERY.run(args), 0)
            sleep.assert_called_once_with(20)
            self.assertEqual(command.call_count, 3)
            self.assertIn("--list-failed", command.call_args_list[0].args[0])
            self.assertEqual(command.call_args_list[1].args[0][-3:], ["--parents", "p1", "p2"])
            self.assertEqual(json.loads((args.output / "process.json").read_text())["status"], "SUCCEEDED")
            # A second watcher invocation must not pay for the same recovery again.
            with patch.object(RECOVERY.subprocess, "run") as command:
                self.assertEqual(RECOVERY.run(args), 1)
                command.assert_not_called()

    def test_other_failure_does_not_trigger_paid_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            status = {**self.stopped(), "stage": "embedding", "error": "API timeout"}
            with patch.object(RECOVERY, "process_status", return_value=status), \
                    patch.object(RECOVERY.subprocess, "run") as command:
                self.assertEqual(RECOVERY.run(args), 0)
                command.assert_not_called()

    def test_incomplete_recovery_blocks_without_resuming_producer(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            calls = [SimpleNamespace(returncode=0, stdout=json.dumps({"parents": ["p1"]})),
                     SimpleNamespace(returncode=1)]
            with patch.object(RECOVERY, "process_status", return_value=self.stopped()), \
                    patch.object(RECOVERY.subprocess, "run", side_effect=calls) as command:
                self.assertEqual(RECOVERY.run(args), 1)
            self.assertEqual(command.call_count, 2)
            self.assertEqual(json.loads((args.output / "process.json").read_text())["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
