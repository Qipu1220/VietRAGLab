import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from vietraglab.evaluation.campaign_progress import WriterLock
from vietraglab.evaluation.paper_campaign_job import audited_profile
from vietraglab.transformations.models import SourceDocument
from vietraglab.transformations.validation import canonicalize_payload

SPEC = importlib.util.spec_from_file_location("candidate_recovery", "eval/scripts/recovery/recover_transform_candidates.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CandidateRecoveryTests(unittest.TestCase):
    def test_feedback_contains_previous_candidate_and_source_but_no_benchmark_fields(self):
        first = {"source_id": "p1", "units": [{"text": "rejected"}]}
        corrected = {"source_id": "p1", "units": [{"text": "corrected"}]}
        base = Mock(model="offline-gpt", last_usage={"input_tokens": 3})
        base.complete.return_value = corrected
        client = MODULE.CandidateCorrectionClient(base, {"p1": {"candidate": first, "error": "missing antecedent"}})
        body = {"source": {"source_id": "p1", "text": "immutable source", "spans": []}}
        client.complete(system_prompt="unchanged", user_input=json.dumps(body), schema={})
        submitted = json.loads(base.complete.call_args.kwargs["user_input"])
        self.assertEqual(submitted["source"], body["source"])
        self.assertEqual(submitted["correction"]["rejected_candidate"], first)
        self.assertEqual(base.complete.call_args.kwargs["system_prompt"], "unchanged")
        self.assertEqual(set(submitted), {"source", "correction"})
        body["correction"] = {"validation_error": "second failure"}
        client.complete(system_prompt="unchanged", user_input=json.dumps(body), schema={})
        submitted = json.loads(base.complete.call_args.kwargs["user_input"])
        self.assertEqual(submitted["correction"]["rejected_candidate"], corrected)
        self.assertEqual(submitted["correction"]["validation_error"], "second failure")

    def test_active_recovery_blocks_another_paid_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with WriterLock(root), patch.object(MODULE, "original_helper") as helper:
                with self.assertRaisesRegex(RuntimeError, "active writer"):
                    MODULE.run(SimpleNamespace(job_root=root))
                helper.assert_not_called()

    def test_oauth_anchor_still_requires_its_own_numeric_antecedent_evidence(self):
        text = "Ứng dụng hỗ trợ OAuth 2.0. Nếu có, cần cấu hình an toàn."
        source = SourceDocument("CSConDa", "p1", text)
        full = {"field": "text", "start": 0, "end": len(text)}
        anchor = {"text": "Ứng dụng hỗ trợ OAuth 2.0 cần cấu hình thế nào?",
                  "evidence": [{"field": "text", "start": text.index("Nếu có"), "end": len(text)}]}
        payload = {"source_id": "p1", "units": [{"text": text, "context": "", "context_evidence": [],
                    "evidence": [full], "anchors": [anchor]}]}
        auditor = Mock()
        with self.assertRaisesRegex(ValueError, "number mismatch"):
            canonicalize_payload(payload, source, audited_profile("CSConDa"), auditor=auditor)
        auditor.validate.assert_not_called()
        anchor["evidence"] = [full]
        canonicalize_payload(payload, source, audited_profile("CSConDa"), auditor=auditor)
        auditor.validate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
