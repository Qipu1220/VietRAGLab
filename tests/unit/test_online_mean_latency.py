import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from vietraglab.evaluation.online_mean_latency import (
    ResidentEncoder,
    callback,
    compose_means,
    profile_encoder,
    quality_attempt,
    report,
    rewrite_mean,
)
from vietraglab.retrieval.e5 import encode_e5
from vietraglab.retrieval.presets import resolve_embedding_contract


class OnlineMeanTests(unittest.TestCase):
    def test_encoder_profile_is_measured_once_and_reused_with_integrity(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            meta = root / 'vectors.json'
            meta.write_text('{}')
            search = SimpleNamespace(binding={'dataset_identity': {'dataset_sha256': 'test'},
                'query_vectors': {'original': {'e5': {'metadata': str(meta)}}}},
                queries=lambda mode: ['one', 'two'], dataset=SimpleNamespace(qids=['1', '2']),
                vectors={('e5', 'original'): np.zeros((2, 2))})
            encoder = Mock(return_value=np.array([0.6, 0.8]))
            encoder.contract = SimpleNamespace(to_dict=lambda: {'model_id': 'test'})
            heartbeat = Mock()
            first = profile_encoder(root, search, 'e5', 'original', encoder, {'job': 'test'}, heartbeat)
            self.assertEqual(encoder.call_count, 12)  # Ten warmups and two measured queries.
            second = profile_encoder(root, search, 'e5', 'original', encoder, {'job': 'test'}, heartbeat)
            self.assertEqual(first, second)
            self.assertEqual(encoder.call_count, 12)
            Path(first['path']).write_text('{}')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                profile_encoder(root, search, 'e5', 'original', encoder, {'job': 'test'}, heartbeat)

    def test_mean_components_count_each_model_once_not_each_arm(self):
        row = {'models': ['e5', 'openai'], 'representations': ['raw', 'extraction', 'anchors']}
        result = compose_means(10, {'e5': 20, 'openai': 30}, row, 100)
        self.assertEqual(result['mean_ms'], 160)
        self.assertEqual(result['post_rewrite_mean_ms'], 60)
        self.assertIn('estimated', result['mean_kind'])

    def test_fresh_encoding_once_per_model_not_per_representation(self):
        search = SimpleNamespace(queries=lambda mode: ['first', 'second'],
            vectors={('e5', 'original'): np.zeros((2, 2)), ('jina', 'original'): np.zeros((2, 2))},
            search=Mock(return_value=([0], [1.0])))
        encoders = {k: Mock(return_value=np.array([0.6, 0.8])) for k in ['e5', 'jina']}
        row = {'models': ['e5', 'jina'], 'representations': ['raw', 'extraction', 'anchors'], 'query_mode': 'original'}
        infer = callback(search, row, {'measurement_kind': 'cached-query-search'}, encoders)
        self.assertEqual(infer(1), ([0], [1.0]))
        for model in encoders:
            encoders[model].assert_called_once_with('second')
            np.testing.assert_array_equal(search.vectors[model, 'original'][1], [0.6, 0.8])
        search.search.assert_called_once()

    def test_cached_score_callback_rejected(self):
        with self.assertRaisesRegex(ValueError, 'actual vector'):
            callback(None, {}, {'measurement_kind': 'cached-score-fusion'}, {})

    def test_openai_query_encoding_has_no_embedding_cache(self):
        encoder = ResidentEncoder(resolve_embedding_contract(preset='openai'))
        with patch('vietraglab.evaluation.online_mean_latency.encode_texts', return_value=np.ones((1, 3))) as encode:
            encoder('query')
            self.assertIsNone(encode.call_args.kwargs['cache_dir'])
            self.assertEqual(encode.call_args.kwargs['role'], 'query')
            self.assertEqual(encode.call_args.kwargs['batch_size'], 1)

    def test_resident_dense_encoder_does_not_reload_weights(self):
        model = SimpleNamespace(max_seq_length=512, prompts={},
            tokenizer=lambda text, **kwargs: {'input_ids': [1, 2, 3]},
            encode=Mock(return_value=np.array([[0.6, 0.8]], dtype=np.float32)))
        with patch('sentence_transformers.SentenceTransformer') as constructor:
            vector, _ = encode_e5(['query'], model_name='test', batch_size=1, device='cpu',
                dimension=2, resident_model=model, show_progress_bar=False)
            constructor.assert_not_called()
            self.assertFalse(model.encode.call_args.kwargs['show_progress_bar'])
            self.assertEqual(vector.shape, (1, 2))

    def test_original_query_has_no_rewrite_surcharge(self):
        self.assertEqual(rewrite_mean(None, {'query_mode': 'original'}), (0.0, None))

    def test_shared_rewrite_mean_reused_with_hash_and_no_samples_copy(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / 'rewrite.json'
            path.write_text('{}')
            search = SimpleNamespace(binding={'reformulations': str(path)}, reformulation={
                'rewrite_timing': {'batch_size': 1, 'concurrency': 1, 'mean_seconds_per_query': 2,
                                   'estimated_distinct_queries': 1, 'samples': ['do not duplicate']}})
            mean, proof = rewrite_mean(search, {'query_mode': 'reformulated'})
            self.assertEqual(mean, 2000)
            self.assertNotIn('samples', proof)
            self.assertEqual(len(proof['sha256']), 64)
            search.reformulation['rewrite_timing']['batch_size'] = 50
            with self.assertRaisesRegex(ValueError, 'single-query'):
                rewrite_mean(search, {'query_mode': 'reformulated'})

    def test_quality_gate_uses_latest_attempt_and_required_artifacts(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            row = {'dataset': 'CSConDa', 'plan': 'paper', 'id': 'p1-bm25'}
            attempt = root / 'datasets/CSConDa/paper/p1-bm25/attempt-0001'
            attempt.mkdir(parents=True)
            for name in ['artifact.json.gz', 'metrics.json', 'artifacts.sha256.json']:
                (attempt / name).write_text('{}')
            (attempt / 'execution.status.json').write_text(json.dumps({'status': 'SUCCEEDED'}))
            self.assertEqual(quality_attempt(root, row), attempt)
            newer = attempt.with_name('attempt-0002')
            newer.mkdir()
            (newer / 'execution.status.json').write_text(json.dumps({'status': 'BLOCKED'}))
            self.assertIsNone(quality_attempt(root, row))

    def test_pending_table_does_not_invent_latency(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            manifest = {'methods': [{'dataset': 'CSConDa', 'plan': 'paper', 'id': 'p1-bm25',
                'models': [], 'representations': ['raw'], 'query_mode': 'original'}]}
            report(root, manifest)
            text = (root / 'latency.html').read_text()
            self.assertIn('0/1 case', text)
            self.assertIn('class="pending">—', text)
            self.assertNotIn('>0.00</td>', text)


if __name__ == '__main__':
    unittest.main()
