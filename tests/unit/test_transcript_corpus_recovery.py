import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from vietraglab.transformations.factuality import validate_facts
from vietraglab.transformations.models import SourceDocument
from vietraglab.transformations.profiles import get_profile
from vietraglab.transformations.validation import canonicalize_payload

SCRIPT = Path("eval/scripts/recovery/recover_transcript_corpus.py")
SPEC = importlib.util.spec_from_file_location("transcript_recovery", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
    SPEC.loader.exec_module(MODULE)


class TranscriptRecoveryTests(unittest.TestCase):
    def test_unpunctuated_unicode_source_has_exact_local_slices_and_lossless_word_coverage(self):
        text = "  ".join(["Xin", "chào", "các", "bạn", "nấu", "300", "ml", "nước"] * 25)
        spans = MODULE.local_spans(text, max_words=11)
        self.assertGreater(len(spans), 1)
        self.assertEqual(" ".join(s['text'] for s in spans).split(), text.split())
        for i, span in enumerate(spans):
            self.assertEqual(span['text'], text[span['start']:span['end']])
            if i:
                self.assertLessEqual(spans[i - 1]['end'], span['start'])
        self.assertFalse(any(s['text'].endswith('300') for s in spans))

    def test_small_punctuated_spans_and_source_spelling_are_preserved(self):
        text = "Dùng 2,5 kg.\nSau 15 phút, lấy ra."
        for span in MODULE.local_spans(text):
            self.assertEqual(span['text'], text[span['start']:span['end']])
        self.assertEqual(len(MODULE.local_spans(text)), 2)
        validate_facts("Dùng 2,5 kg.", "Dùng 2,5 kg.")
        with self.assertRaises(ValueError):
            validate_facts("Dùng 2.5 kg.", "Dùng 2,5 kg.")

    def test_local_evidence_fixes_scope_without_weakening_other_numeric_guards(self):
        text = "Dùng 300 ml nước sau đó thêm 40 g đường"
        source = SourceDocument("VlogQA", "p1", text)
        unit = {"text": "Dùng 300 ml nước", "context": "", "context_evidence": [],
                "evidence": [{"field": "text", "start": 0, "end": len(text)}],
                "anchors": [{"text": "Dùng bao nhiêu nước?", "evidence": [{"field": "text", "start": 0, "end": 15}]}]}
        value = {"source_id": "p1", "units": [unit]}
        with self.assertRaisesRegex(ValueError, "omitted"):
            canonicalize_payload(value, source, get_profile("VlogQA"))
        unit['evidence'][0]['end'] = 15
        canonicalize_payload(value, source, get_profile("VlogQA"))
        unit['text'] = "Dùng 400 ml nước"
        with self.assertRaisesRegex(ValueError, "mismatch"):
            canonicalize_payload(value, source, get_profile("VlogQA"))

    def test_source_schema_system_prompt_unchanged_and_previous_response_supplied_on_retry(self):
        source = {"source_id": "p1", "text": " ".join(['nước'] * 150), "metadata": {}}
        body = {"dataset": "VlogQA", "source": source}
        base = Mock(model="frozen-gpt", last_usage={})
        base.complete.return_value = {"source_id": "p1", "units": []}
        client = MODULE.LocalEvidenceClient(base)
        schema = {"existing": True}
        for i in range(2):
            client.complete(system_prompt="frozen", user_input=json.dumps(body), schema=schema)
            submitted = json.loads(base.complete.call_args.kwargs['user_input'])
            self.assertEqual(submitted['source']['text'], source['text'])
            self.assertEqual(base.complete.call_args.kwargs['system_prompt'], 'frozen')
            self.assertEqual(base.complete.call_args.kwargs['schema'], schema)
            self.assertEqual(set(submitted), {'dataset', 'source', 'correction'})
            self.assertEqual('rejected_candidate' in submitted['correction'], i == 1)
            self.assertGreater(len(submitted['source']['spans']), 1)


if __name__ == "__main__":
    unittest.main()
