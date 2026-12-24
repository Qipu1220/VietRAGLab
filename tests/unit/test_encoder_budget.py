import unittest

from vietraglab.transformations.encoder_budget import EncoderBudget
from vietraglab.transformations.models import (
    ExtractionUnit,
    GroundedAnchor,
    SourceDocument,
    SourceReference,
    TransformationResult,
    text_hash,
)
from vietraglab.transformations.serialization import build_index_records


def budget():
    value = EncoderBudget.__new__(EncoderBudget)
    value.limit = 12
    def count(text, add_special_tokens=True):
        return len(text.split()) + (2 if add_special_tokens else 0)
    value.encoders = {
        'e5': (count, 'passage: ', 12, {'model': 'e5', 'limit': 12}),
        'jina': (count, 'Represent the document for retrieval: ', 12, {'model': 'jina', 'limit': 12}),
    }
    value.revision = 'test-budget'
    return value


class EncoderBudgetTests(unittest.TestCase):
    def test_common_split_includes_prefix_prompt_context_and_special_tokens(self):
        counter = budget()
        source = SourceDocument('VlogQA', 'd1', 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen.')
        ref = SourceReference('d1', 'text', 0, len(source.text), text_hash(source.text), source.source_hash)
        unit = ExtractionUnit('u1', 'd1', source.text, '', (ref,))
        result = TransformationResult([source], [unit], [], {})
        records = build_index_records(result, arm='extraction', counter=counter, max_tokens=counter.limit)['extraction']
        self.assertGreater(len(records), 1)
        self.assertEqual(' '.join(r.lexical_text for r in records).split(), source.text.split())
        for model in counter.encoders:
            info = counter.validate(records, model)
            self.assertLessEqual(info['max_tokens'], 12)
            self.assertEqual(info['overlong_records'], 0)
        self.assertTrue(all(r.parent_doc_id=='d1' for r in records))
        for r in records:
            for evidence in r.evidence_refs:
                evidence.validate(source)

    def test_overlong_anchor_is_rejected_without_truncating_question(self):
        source = SourceDocument('VlogQA','d1','one fact.')
        ref = SourceReference('d1','text',0,len(source.text),text_hash(source.text),source.source_hash)
        anchor = GroundedAnchor('a1','d1','u1','one two three four five six seven eight nine ten?', 'fact',(ref,))
        result=TransformationResult([source],[],[anchor],{})
        with self.assertRaisesRegex(ValueError,'refusing truncation'):
            build_index_records(result,arm='anchors',counter=budget(),max_tokens=12)

    def test_exact_boundary_and_oversized_context(self):
        counter=budget()
        self.assertEqual(counter.count('one two three four five'),12)
        source=SourceDocument('VlogQA','d1','one fact.')
        ref=SourceReference('d1','text',0,len(source.text),text_hash(source.text),source.source_hash)
        unit=ExtractionUnit('u1','d1','one fact.','one two three four five six',(ref,))
        with self.assertRaises(ValueError):
            build_index_records(TransformationResult([source],[unit],[],{}),arm='extraction',counter=counter,max_tokens=12)


if __name__=='__main__':
    unittest.main()
