import unittest
from unittest.mock import Mock

from vietraglab.evaluation.paper_campaign_job import audited_profile
from vietraglab.transformations.factuality import PARENT_NUMERIC_POLICY, validate_facts
from vietraglab.transformations.models import SourceDocument
from vietraglab.transformations.profiles import get_profile
from vietraglab.transformations.validation import canonicalize_payload


class ParentNumericCoverageTests(unittest.TestCase):
    def fixture(self):
        source = SourceDocument("VlogQA", "p", "Dùng 300 ml nước rồi thêm 40g đường")
        evidence = [{"field": "text", "start": 0, "end": len(source.text)}]
        units = [{"text": text, "context": "", "context_evidence": [], "evidence": evidence,
                  "anchors": [{"text": question, "evidence": evidence}]} for text, question in (
                      ("Dùng 300 ml nước", "Dùng bao nhiêu nước?"),
                      ("Thêm 40 g đường", "Thêm bao nhiêu đường?"))]
        return source, {"source_id": "p", "units": units}

    def test_complete_collection_with_shared_evidence_does_not_require_every_number_per_unit(self):
        source, payload = self.fixture()
        auditor = Mock()
        units, _ = canonicalize_payload(payload, source, audited_profile("VlogQA"), auditor=auditor)
        self.assertEqual(len(units), 2)
        self.assertEqual(units[0].metadata["numeric_coverage_policy"], PARENT_NUMERIC_POLICY)
        auditor.validate.assert_called_once()

    def test_missing_number_from_all_units_blocks_before_paid_audit(self):
        source, payload = self.fixture()
        payload['units'] = payload['units'][:1]
        auditor = Mock()
        with self.assertRaisesRegex(ValueError, "parent factual number coverage incomplete"):
            canonicalize_payload(payload, source, audited_profile("VlogQA"), auditor=auditor)
        auditor.validate.assert_not_called()

    def test_local_unsupported_number_cannot_be_supported_by_another_units_evidence(self):
        source, payload = self.fixture()
        payload['units'][0]['text'] = "Dùng 40 ml nước"
        payload['units'][0]['evidence'] = [{"field": "text", "start": 0, "end": 15}]
        with self.assertRaisesRegex(ValueError, "mismatch"):
            canonicalize_payload(payload, source, audited_profile("VlogQA"), auditor=Mock())

    def test_changed_scale_or_unit_still_blocks(self):
        for text in ('Thêm 40 kg đường', 'Thêm 41 g đường'):
            source, payload = self.fixture()
            payload['units'][1]['text'] = text
            with self.subTest(text=text), self.assertRaises(ValueError):
                canonicalize_payload(payload, source, audited_profile("VlogQA"), auditor=Mock())

    def test_missing_unit_globally_blocks_even_when_numeric_values_are_present(self):
        source, payload = self.fixture()
        payload['units'][1]['text'] = 'Thêm đường, bản chép ghi 40'
        with self.assertRaisesRegex(ValueError, "parent factual quantity/unit coverage incomplete"):
            canonicalize_payload(payload, source, audited_profile("VlogQA"), auditor=Mock())

    def test_semantic_role_swap_still_blocks_even_when_all_numbers_match(self):
        source, payload = self.fixture()
        payload['units'][0]['text'] = 'Dùng 300 ml đường'
        auditor = Mock()
        auditor.validate.side_effect = ValueError('semantic audit failed: swapped ingredient')
        with self.assertRaisesRegex(ValueError, 'semantic audit failed'):
            canonicalize_payload(payload, source, audited_profile("VlogQA"), auditor=auditor)

    def test_policy_requires_semantic_auditor_and_other_profiles_keep_legacy_guard(self):
        source, payload = self.fixture()
        with self.assertRaisesRegex(ValueError, 'requires a semantic auditor'):
            canonicalize_payload(payload, source, audited_profile("VlogQA"))
        for profile in (get_profile('VlogQA'), audited_profile('CSConDa')):
            with self.subTest(profile=profile.name), self.assertRaises(ValueError):
                canonicalize_payload(payload, source, profile, auditor=Mock())
        with self.assertRaises(ValueError):
            validate_facts('300 ml nước', source.text)

    def test_window_coverage_only_checks_that_source_window(self):
        source, payload = self.fixture()
        payload['units'] = payload['units'][:1]
        payload['units'][0]['evidence'][0]['end'] = 15
        canonicalize_payload(payload, source, audited_profile('VlogQA'), auditor=Mock(), coverage_scope=source.text[:15])


if __name__ == '__main__':
    unittest.main()
