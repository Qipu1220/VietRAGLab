import copy
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from vietraglab.evaluation import model_output_campaign_job as module
from vietraglab.evaluation.paper_campaign_job import audited_profile
from vietraglab.transformations.models import SourceDocument, stable_hash
from vietraglab.transformations.runner import TransformationConfig, TransformationRunner
from vietraglab.transformations.tokenizer import WhitespaceTokenCounter
from vietraglab.transformations.validation import MODEL_OUTPUT_POLICY, canonicalize_payload


class TestBudget(WhitespaceTokenCounter):
    contract = {'test': 'offline-token-budget'}

    def validate(self, records, model):
        return {'records': len(records), 'model': model}


class ModelOutputPolicyTests(unittest.TestCase):
    def test_empty_anchor_index_loads_with_exact_gap_proof_and_rejects_hidden_gaps(self):
        import numpy as np

        from vietraglab.data import RetrievalDataset, dataset_fingerprints, save_dataset
        from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
        from vietraglab.retrieval.presets import resolve_embedding_contract
        from vietraglab.transformations.retrieval import TransformationIndex, save_transformation_index
        source, _ = self.fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ds = RetrievalDataset(['query'], [source.text], [(0,)], ['q'], ['p'])
            prepared = root / 'dataset.json'
            save_dataset(ds, prepared)
            evidence = root / 'validation.json'
            evidence.write_text(json.dumps({'contract': module.OutputValidation.contract,
                'identities': {'p': {'source_hash': source.source_hash}}}))
            contract = resolve_embedding_contract(preset='e5', long_input_strategy='error')
            dimension = 2  # Synthetic empty vector space; no encoder is loaded.
            metadata = {'arm': 'anchors', 'embedding_contract': contract.to_dict(),
                'source_metadata': {'corpus_output_policy': MODEL_OUTPUT_POLICY,
                    'factual_validation_version': MODEL_OUTPUT_POLICY,
                    'missing_representation_parents': {'anchors': ['p']}},
                'token_budget_validation': {'version': 'actual-encoder-no-loss-v1',
                    'overlong_records': 0, 'model': contract.model_id, 'records': 0, 'texts_sha256': stable_hash([])},
                'factual_audit_path': str(evidence), 'factual_audit_sha256': sha256(evidence)}
            index = root / 'anchors'
            save_transformation_index(TransformationIndex((), np.empty((0, dimension), dtype=np.float32),
                {'p': source}, metadata), index)
            binding = {'prepared_dataset': str(prepared), 'dataset_identity': dataset_fingerprints(ds),
                'scope': {'corpus': 'sampled-pairs'}, 'indexes': {'e5': {'anchors': str(index)}},
                'required_transform_validation': {'corpus_output_policy': MODEL_OUTPUT_POLICY,
                    'factual_validation_version': MODEL_OUTPUT_POLICY, 'audit_version': MODEL_OUTPUT_POLICY}}
            vectors, records, _ = FrozenSearch(binding).index('e5', 'anchors')
            self.assertEqual(vectors.shape, (0, dimension))
            self.assertFalse(records)
            manifest = json.loads((index / 'manifest.json').read_text())
            manifest['source_metadata']['missing_representation_parents']['anchors'] = []
            (index / 'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'gaps lack exact provenance'):
                FrozenSearch(binding).index('e5', 'anchors')

    def fixture(self, parent='p'):
        source = SourceDocument('VlogQA', parent, 'Dùng 300 ml nước rồi thêm 40g đường')
        evidence = [{'field': 'text', 'start': 0, 'end': len(source.text)}]
        payload = {'source_id': parent, 'units': [{'text': 'Dùng 500 ml nước', 'context': '',
            'context_evidence': [], 'evidence': evidence,
            'anchors': [{'text': 'Cần 500 ml nước', 'evidence': evidence}]}]}
        return source, payload

    def test_quality_errors_are_logged_without_rewriting_or_calling_auditor(self):
        source, payload = self.fixture()
        before = copy.deepcopy(payload)
        auditor = Mock()
        units, anchors = canonicalize_payload(payload, source, module.output_profile('VlogQA'), auditor=auditor)
        self.assertEqual(payload, before)
        self.assertEqual(units[0].text, payload['units'][0]['text'])
        self.assertEqual(anchors[0].text, payload['units'][0]['anchors'][0]['text'])
        self.assertTrue(units[0].metadata['quality_warnings'])
        self.assertTrue(units[0].metadata['parent_quality_warnings'])
        self.assertEqual(units[0].metadata['semantic_audit'], 'NOT_RUN')
        auditor.validate.assert_not_called()
        with self.assertRaises(ValueError):
            canonicalize_payload(payload, source, audited_profile('VlogQA'), auditor=Mock())

    def test_invalid_source_offsets_and_schema_still_fail(self):
        source, payload = self.fixture()
        for mutation in ('source', 'offset', 'schema'):
            broken = copy.deepcopy(payload)
            if mutation == 'source':
                broken['source_id'] = 'other'
            elif mutation == 'offset':
                broken['units'][0]['evidence'][0]['end'] = len(source.text) + 1
            else:
                broken['units'][0].pop('context_evidence')
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                canonicalize_payload(broken, source, module.output_profile('VlogQA'))

    def test_empty_anchors_are_retained_and_missing_parent_pools_to_negative_infinity(self):
        import numpy as np

        from vietraglab.transformations.retrieval import max_pool_parent_scores, rank_parent_scores
        source, payload = self.fixture()
        payload['units'][0]['anchors'] = []
        _, anchors = canonicalize_payload(payload, source, module.output_profile('VlogQA'))
        self.assertEqual(anchors, [])
        parents, scores, _ = max_pool_parent_scores(np.empty((1, 0)), [], source_order=[source.parent_doc_id])
        self.assertEqual(parents, ['p'])
        self.assertTrue(np.isneginf(scores).all())
        self.assertEqual(rank_parent_scores(parents, scores, 100), [[]])

    def test_runner_accepts_quality_warning_on_first_response_with_no_correction_calls(self):
        source, payload = self.fixture()
        with tempfile.TemporaryDirectory() as directory:
            client = Mock(last_usage={}, complete=Mock(return_value=payload))
            config = TransformationConfig(dataset='VlogQA', model='offline',
                transform_version=MODEL_OUTPUT_POLICY, max_validation_retries=2, cache_dir=directory)
            result = TransformationRunner(module.output_profile('VlogQA'), config, client,
                                          WhitespaceTokenCounter()).transform([source])
            client.complete.assert_called_once()
            self.assertFalse(result.failures)
            self.assertEqual(result.extractions[0].text, 'Dùng 500 ml nước')

    def test_last_native_rejected_response_is_reused_without_changing_historical_cache(self):
        source, payload = self.fixture()
        counter = WhitespaceTokenCounter()
        config = TransformationConfig(dataset='VlogQA', model='offline', transform_version=MODEL_OUTPUT_POLICY)
        with tempfile.TemporaryDirectory() as directory:
            old = Path(directory)
            (old / 'rejected').mkdir()
            original = audited_profile('VlogQA')
            key = TransformationRunner(original, replace(config, transform_version='old'), None, counter)._cache_key(source, 0)
            for attempt in (1, 3):
                response = copy.deepcopy(payload)
                response['units'][0]['text'] = f'Dùng {attempt * 500} ml nước'
                (old / 'rejected' / f'{key}-attempt-{attempt}.json').write_text(json.dumps({
                    'response': response, 'cacheable': False, 'validation_error': 'numeric quality warning'}))
            chosen = old / 'rejected' / f'{key}-attempt-3.json'
            digest = module.sha256(chosen)
            adopted, proof = module.adopt_native_response(source, source, 0, original,
                module.output_profile('VlogQA'), config, counter, [(old, 'old')])
            self.assertEqual(adopted['units'][0]['text'], 'Dùng 1500 ml nước')
            self.assertEqual(proof['source_hash'], source.source_hash)
            self.assertEqual(module.sha256(chosen), digest)
            self.assertFalse(json.loads(chosen.read_text())['cacheable'])
            foreign = SourceDocument('VlogQA', 'p', 'different immutable source')
            adopted, _ = module.adopt_native_response(foreign, foreign, 0, original,
                module.output_profile('VlogQA'), config, counter, [(old, 'old')])
            self.assertIsNone(adopted)

    def test_publish_resume_and_detect_tampered_serialization_without_paid_calls(self):
        source, payload = self.fixture()
        payload['units'][0]['anchors'] = []
        counter = WhitespaceTokenCounter()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / 'native'
            cache.mkdir()
            config = TransformationConfig(dataset='VlogQA', model='offline', tokenizer_revision=counter.revision)
            key = TransformationRunner(audited_profile('VlogQA'), config, None, counter)._cache_key(source, 0)
            (cache / f'{key}.json').write_text(json.dumps(payload))
            job = module.ModelOutputJob.__new__(module.ModelOutputJob)
            job.root, job.model, job.budget = root, 'offline', TestBudget()
            job.bindings = {'VlogQA': {'transformation_directory': str(root / 'transform')}}
            job.record, job.heartbeat = Mock(), Mock()
            job.transform_candidates, job.auditor = [], module.OutputValidation()
            client = Mock(complete=Mock(side_effect=AssertionError('unexpected paid generation')))
            # Isolate all write paths, including the reusable model-output cache.
            with patch.object(module, 'TiktokenTokenCounter', return_value=counter), \
                    patch.object(module, 'native_namespaces', return_value=iter([(cache, 'corpus-transform-v1')])), \
                    patch.object(module, 'OpenAIJSONClient', return_value=client), \
                    patch.object(module, 'Path', wraps=Path) as path_type:
                path_type.side_effect = lambda value: root / 'new-cache' if value == '.cache/vietraglab/model-output' else Path(value)
                artifact = job.transform('VlogQA', [source], root)
            client.complete.assert_not_called()
            metadata = json.loads((artifact / 'manifest.json').read_text())['source_metadata']
            self.assertEqual(metadata['missing_representation_parents']['anchors'], ['p'])
            self.assertEqual(metadata['corpus_output_policy'], MODEL_OUTPUT_POLICY)
            proof = json.loads((artifact / 'model-output-validation.json').read_text())
            self.assertTrue(proof['identities']['p']['anchors_empty'])
            self.assertEqual(job.transform('VlogQA', [source], root), artifact)
            records = artifact / 'representations/serialization-v2/extraction/records.jsonl'
            value = json.loads(records.read_text().splitlines()[0])
            value['embedding_text'] = 'tampered'
            records.write_text(json.dumps(value) + '\n')
            with self.assertRaisesRegex(ValueError, 'serialization changed'):
                job.validate_saved_output(artifact, [source], module.output_profile('VlogQA'))
            self.assertEqual(proof['identities']['p']['source_hash'], source.source_hash)
            self.assertEqual(stable_hash(payload['units'][0]['text']), stable_hash('Dùng 500 ml nước'))


if __name__ == '__main__':
    unittest.main()
