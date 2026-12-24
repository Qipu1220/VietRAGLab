import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from vietraglab.transformations.factuality import FactualAuditor, validate_facts
from vietraglab.transformations.models import SourceDocument
from vietraglab.transformations.profiles import get_profile
from vietraglab.transformations.runner import MockLLMClient, TransformationConfig, TransformationRunner
from vietraglab.transformations.tokenizer import WhitespaceTokenCounter
from vietraglab.transformations.validation import canonicalize_payload


def payload(source, text=None, question=None, context="", context_refs=None):
    ref = {"field": "text", "start": 0, "end": len(source.text)}
    return {"source_id": source.parent_doc_id, "units": [{"text": text or source.text,
        "context": context, "context_evidence": context_refs or [], "evidence": [ref],
        "anchors": [{"text": question, "evidence": [ref]}] if question else []}]}


def verdict(source, candidate, *, supported=True, coverage=True):
    return {"source_id": source.parent_doc_id, "coverage_complete": coverage, "coverage_reason": "coverage",
            "units": [{"unit": i, "supported": supported, "qualifiers_preserved": supported, "reason": "judgment"}
                      for i in range(len(candidate["units"]))],
            "anchors": [{"unit": i, "anchor": j, "supported": supported, "answerable": supported, "reason": "judgment"}
                        for i, u in enumerate(candidate["units"]) for j in range(len(u["anchors"]))]}


class FactualityTests(unittest.TestCase):
    def test_hard_guards_numbers_scale_currency_dosage_and_dates(self):
        for before, after in [
            ("Phạt 10 triệu đồng.", "Phạt 10 tỷ đồng."),
            ("Phạt 10 triệu đồng.", "Phạt 10 triệu USD."),
            ("Dùng 5 mg mỗi ngày.", "Dùng 5 g mỗi ngày."),
            ("Có hiệu lực từ 01/10/2026.", "Có hiệu lực từ 01/11/2026."),
            ("Từ 21h đến 7h29 sáng.", "Từ 22h đến 7h29 sáng."),
            ("Khoản 1 của Điều 2.", "Khoản 1 của Điều 3."),
            ("Không quá 10 triệu đồng.", "10 triệu đồng."),
            ("Nếu vi phạm thì bị phạt, trừ trẻ em.", "Vi phạm thì bị phạt."),
        ]:
            with self.subTest(before=before, after=after), self.assertRaises(ValueError):
                validate_facts(after, before)
        validate_facts("Hội đồng xem xét trong năm nay.", "Hội đồng xem xét trong năm nay.")
        validate_facts("Tổng mức không vượt dự toán.", "Tổng mức không vượt quá dự toán.")

    def test_context_only_whitespace_and_strict_integer_offsets(self):
        source = SourceDocument("ALQAC", "d1", "Điều kiện\náp dụng")
        ref = {"field": "text", "start": 0, "end": len(source.text)}
        canonicalize_payload(payload(source, context="Điều kiện áp dụng", context_refs=[ref]), source, get_profile("ALQAC"))
        for changed in ["điều kiện áp dụng", "Điều kiện mới áp dụng"]:
            with self.assertRaises(ValueError):
                canonicalize_payload(payload(source, context=changed, context_refs=[ref]), source, get_profile("ALQAC"))
        for bad in [False, 0.5, "0"]:
            candidate = payload(source)
            candidate["units"][0]["evidence"][0]["start"] = bad
            with self.assertRaises(ValueError):
                canonicalize_payload(candidate, source, get_profile("ALQAC"))

    def test_anchor_numbers_and_question_form(self):
        source = SourceDocument("ALQAC", "d1", "Không phạt quá 10 triệu đồng.")
        canonicalize_payload(payload(source, question="Mức phạt tối đa là bao nhiêu?"), source, get_profile("ALQAC"))
        for question in ["Mức phạt 90 triệu đồng áp dụng thế nào?", "Mức phạt tối đa"]:
            with self.assertRaises(ValueError):
                canonicalize_payload(payload(source, question=question), source, get_profile("ALQAC"))

    def test_semantic_failure_rejects_role_swap_despite_equal_numbers(self):
        source = SourceDocument("ALQAC", "d1", "A nộp cho B 10 triệu đồng.")
        candidate = payload(source, "B nộp cho A 10 triệu đồng.")
        with tempfile.TemporaryDirectory() as root:
            client = Mock(model="judge", last_usage={})
            client.complete.return_value = verdict(source, candidate, supported=False)
            audit = FactualAuditor(client, root)
            with self.assertRaises(ValueError):
                canonicalize_payload(candidate, source, get_profile("ALQAC"), auditor=audit)
            with self.assertRaises(ValueError):
                audit.validate(source, candidate)
            self.assertEqual(client.complete.call_count, 1)
            self.assertEqual(audit.usage["cache_hits"], 1)

    def test_semantic_check_accepts_paraphrase_without_keyword_false_positive(self):
        source = SourceDocument("CSConDa", "d1", "Người dùng có thể gặp phải thông báo lỗi.")
        candidate = payload(source, "Người dùng có thể gặp thông báo lỗi.")
        with tempfile.TemporaryDirectory() as root:
            client = Mock(model="judge", last_usage={})
            client.complete.return_value = verdict(source, candidate)
            canonicalize_payload(candidate, source, get_profile("CSConDa"), auditor=FactualAuditor(client, root))
            client.complete.assert_called_once()

    def test_semantic_cache_missing_verdict_and_corruption_rejected(self):
        source = SourceDocument("ALQAC", "d1", "Một sự kiện.")
        candidate = payload(source, question="Sự kiện nào?")
        with tempfile.TemporaryDirectory() as root:
            client = Mock(model="judge", last_usage={})
            response = verdict(source, candidate)
            response["anchors"] = []
            client.complete.return_value = response
            audit = FactualAuditor(client, root)
            with self.assertRaises(ValueError):
                audit.validate(source, candidate)
            p = next(Path(root).glob('*.json'))
            saved = json.loads(p.read_text())
            saved["verdict"]["coverage_complete"] = False
            p.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError, "hash"):
                audit.validate(source, candidate)
            self.assertEqual(client.complete.call_count, 1)

    def test_cached_payload_is_revalidated_semantically_before_reuse(self):
        source = SourceDocument("ALQAC", "d1", "A nộp cho B 10 triệu đồng.")
        invalid = payload(source, "B nộp cho A 10 triệu đồng.")
        valid = payload(source, question="Ai nộp cho B?")
        generator = Mock(model="generator", last_usage={})
        generator.complete.return_value = valid
        with tempfile.TemporaryDirectory() as root:
            judge = Mock(model="judge", last_usage={})
            def check(**kwargs):
                value = json.loads(kwargs['user_input'])['candidate']
                return verdict(source, value, supported=value['units'][0]['text']==source.text)
            judge.complete.side_effect = check
            runner = TransformationRunner(get_profile('ALQAC'), TransformationConfig(dataset='ALQAC', model='generator',
                cache_dir=root+'/generation'), generator, WhitespaceTokenCounter(), auditor=FactualAuditor(judge, root+'/audit'))
            cache = Path(root+'/generation')
            cache.mkdir()
            (cache/(runner._cache_key(source,0)+'.json')).write_text(json.dumps(invalid))
            result = runner.transform([source])
            self.assertEqual(result.extractions[0].text, source.text)
            self.assertEqual(generator.complete.call_count, 1)
            self.assertTrue(list((cache/'rejected').glob('*.json')))

    def test_semantic_coverage_failures_stop_without_raw_fallback(self):
        source = SourceDocument("ALQAC", "d1", "Một sự kiện.")
        with tempfile.TemporaryDirectory() as root:
            judge = Mock(model="judge", last_usage={})
            judge.complete.side_effect = lambda **kw: verdict(source, json.loads(kw['user_input'])['candidate'], coverage=False)
            runner = TransformationRunner(get_profile('ALQAC'), TransformationConfig(dataset='ALQAC', model='mock',
                cache_dir=root+'/generation', max_validation_retries=0), MockLLMClient(), WhitespaceTokenCounter(),
                auditor=FactualAuditor(judge, root+'/audit'))
            with self.assertRaises(RuntimeError):
                runner.transform([source])


if __name__ == '__main__':
    unittest.main()
