import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location("corpus_continuation", "eval/scripts/recovery/continue_corpus_campaign.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CorpusContinuationTests(unittest.TestCase):
    def test_finished_quality_stage_is_partial_without_spurious_block_or_paid_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            args = self.args(Path(temp))
            state = {"effective_status": "PARTIAL", "writer_active": False,
                     "stage": "quality-finished-online-retrieval-pending"}
            with patch.object(MODULE, "process_status", return_value=state), \
                    patch.object(MODULE, "repair_dataset") as repair, \
                    patch.object(MODULE.subprocess, "run") as resume:
                self.assertEqual(MODULE.run(args), 0)
            repair.assert_not_called()
            resume.assert_not_called()
            self.assertEqual(json.loads((args.output / "process.json").read_text())["status"], "PARTIAL")

    def args(self, root):
        return SimpleNamespace(output=root / "continuation", job_root=root,
                               assets=root / "assets.json", runner=root / "run.sh")

    def test_successful_repair_resumes_then_repairs_next_dataset(self):
        with tempfile.TemporaryDirectory() as temp:
            args = self.args(Path(temp))
            states = [{"effective_status": "BLOCKED", "writer_active": False,
                       "stage": "grounded-transformation", "dataset": name} for name in ("EduCoQA", "VlogQA")]
            states.append({"effective_status": "SUCCEEDED", "writer_active": False})
            with patch.object(MODULE, "process_status", side_effect=states), \
                    patch.object(MODULE, "repair_dataset") as repair, \
                    patch.object(MODULE.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as resume:
                self.assertEqual(MODULE.run(args), 0)
            self.assertEqual(repair.call_count, 2)
            self.assertEqual(resume.call_count, 2)
            self.assertEqual(json.loads((args.output / "process.json").read_text())["status"], "SUCCEEDED")

    def test_active_producer_prevents_repair_and_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            args = self.args(Path(temp))
            with patch.object(MODULE, "process_status", return_value={"writer_active": True}), \
                    patch.object(MODULE, "repair_dataset") as repair, \
                    patch.object(MODULE.subprocess, "run") as resume:
                self.assertEqual(MODULE.run(args), 1)
            repair.assert_not_called()
            resume.assert_not_called()

    def test_query_or_encoding_failure_does_not_trigger_corpus_paid_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            args = self.args(Path(temp))
            args.output.mkdir()
            with patch.object(MODULE.subprocess, "run") as request:
                with self.assertRaisesRegex(ValueError, "requires intervention"):
                    MODULE.repair_dataset(args, {"stage": "query-reformulation", "dataset": "EduCoQA"}, Mock())
            request.assert_not_called()

    def test_prior_paid_round_is_preserved_without_repeating_requests(self):
        with tempfile.TemporaryDirectory() as temp:
            args = self.args(Path(temp))
            directory = args.output / "EduCoQA"
            directory.mkdir(parents=True)
            (directory / "repair-started.json").write_text("{}")
            with patch.object(MODULE.subprocess, "run") as request:
                with self.assertRaisesRegex(ValueError, "already attempted"):
                    MODULE.repair_dataset(args, {"stage": "grounded-transformation", "dataset": "EduCoQA"}, Mock())
            request.assert_not_called()

    def test_incomplete_reviewed_report_cannot_resume_producer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            args = self.args(root)
            args.completed_repair = root / "reviewed.json"
            args.completed_repair.write_text(json.dumps({"status": "BLOCKED", "dataset": "EduCoQA"}))
            (root / "job.json").write_text(json.dumps({"producer_sha256": "frozen", "factual_audit": {}}))
            state = {"writer_active": False, "effective_status": "BLOCKED",
                     "stage": "grounded-transformation", "dataset": "EduCoQA"}
            with patch.object(MODULE, "process_status", return_value=state), \
                    patch.object(MODULE.subprocess, "run") as resume:
                self.assertEqual(MODULE.run(args), 1)
            resume.assert_not_called()


if __name__ == "__main__":
    unittest.main()
