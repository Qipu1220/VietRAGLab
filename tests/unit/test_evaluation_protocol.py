import gzip
import importlib.util
import json
import tempfile
import unittest
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

import numpy as np

from vietraglab.artifacts import RunArtifact, load_artifact, save_artifact
from vietraglab.data import RetrievalDataset, dataset_fingerprints, save_dataset
from vietraglab.evaluation.selection import (
    PRESETS,
    SELECTION_METRICS,
    persist_selection,
    select_winners,
    selected_run_paths,
)
from vietraglab.evaluation.verification import sha256, verify_full_solution, verify_rerank
from vietraglab.query_formula import reformulate_queries
from vietraglab.retrieval.presets import PRESETS as CONTRACTS
from vietraglab.transformations.models import IndexRecord, SourceDocument, SourceReference, stable_hash, text_hash
from vietraglab.transformations.retrieval import TransformationIndex, save_transformation_index


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def status(path):
    write_json(path / 'execution.status.json', {'status': 'SUCCEEDED'})


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dataset = RetrievalDataset(['original'], [f'document {i}' for i in range(100)], [[0]], ['q'],
                                        [f'd{i}' for i in range(100)])
        self.identity = dataset_fingerprints(self.dataset)
        self.rewrites = reformulate_queries(['original'], ['q'], lambda q: {'vietnamese_query': 'shared'},
                                            model='fixture', dataset_identity=self.identity)
        self.reformulations = self.root / 'rewrites.json'
        write_json(self.reformulations, self.rewrites)
        self.runs = self.root / 'runs'
        self.primary = None
        specs = [((), 0)]
        for size in range(1, 5):
            for subset in combinations(PRESETS, size):
                specs.extend([(subset, None), (subset, .7)])
        for subset, alpha in specs:
            name = ('-'.join(subset) + ('-dense' if alpha is None else '-hybrid') if subset else 'bm25') + '-reformulated'
            path = self.runs / name
            branches = []
            for preset in subset or ('e5',):
                branches.append({
                    'embedding_contract': CONTRACTS[preset].to_dict(),
                    'weight': 1 / (len(subset) or 1),
                    'representation_weights': {'extraction': .5, 'anchors': .5},
                    'raw_index': None,
                    'extraction_index': str(self.root / 'indexes' / f'{preset}-extraction'),
                    'anchor_index': str(self.root / 'indexes' / f'{preset}-anchors'),
                })
            artifact = RunArtifact(['shared'], self.dataset.contexts, [[0]], ['q'], [list(range(100))],
                                   [list(reversed(range(100)))], {
                                       'dataset_identity': self.identity, 'query_mode': 'reformulated',
                                       'query_reformulation': self.rewrites['metadata'], 'candidate_k': 100,
                                       'dense_branches': branches, 'dense_weights': [row['weight'] for row in branches], 'bm25_alpha': alpha,
                                       'bm25_k1': 1.5, 'bm25_b': .75, 'vector_search_backend': 'numpy',
                                   }, doc_ids=self.dataset.doc_ids, original_questions=['original'], dense_questions=['shared'])
            save_artifact(artifact, str(path / 'artifact.json.gz'))
            write_json(path / 'ranks.json', {'q': self.dataset.doc_ids})
            write_json(path / 'metrics.json', {**{key: .5 for key in SELECTION_METRICS}, 'Recall@50': .1})
            write_json(path / 'timing.json', {'seconds': 0})
            write_json(path / 'usage.json', {})
            status(path)
            if len(subset) == 4 and alpha == .7:
                self.primary = path
        # Two tied winners; primary is deliberately outside the winner union.
        paths = sorted(self.runs.iterdir())
        self.winners = paths[:2]
        for i, path in enumerate(paths):
            metrics = {key: .9 if path in self.winners else .5 for key in SELECTION_METRICS}
            metrics['Recall@50'] = 1 if path == self.primary else 0
            write_json(path / 'metrics.json', metrics)

    def select(self):
        return select_winners(self.runs, reformulations=self.reformulations)

    def rewrite_artifact(self, path, **fields):
        source = load_artifact(str(path / 'artifact.json.gz'))
        save_artifact(replace(source, **fields), str(path / 'artifact.json.gz'))

    def test_ties_inclusive_recall50_ignored_primary_separate(self):
        payload = self.select()
        self.assertEqual({row['method'] for row in payload['selected_methods']}, {p.name for p in self.winners})
        self.assertFalse(payload['strict_full_solution_primary']['selected_winner'])
        self.assertEqual(selected_run_paths(payload), [*self.winners, self.primary])
        self.assertEqual(payload['selection_metrics'], list(SELECTION_METRICS))

    def test_partial_matrix_missing_status_and_duplicate_subset_rejected(self):
        path = self.winners[0]
        status_file = path / 'execution.status.json'
        status_file.unlink()
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.select()
        status(path)
        self.rewrite_artifact(path, metadata=load_artifact(str(self.winners[1] / 'artifact.json.gz')).metadata)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.select()
        (path / 'artifact.json.gz').unlink()
        with self.assertRaisesRegex(ValueError, '31'):
            self.select()

    def test_changed_query_original_and_backend_rejected(self):
        path = self.winners[0]
        original = load_artifact(str(path / 'artifact.json.gz'))
        for fields in ({'questions': ['different'], 'dense_questions': ['different']},
                       {'original_questions': ['wrong']},
                       {'metadata': {**original.metadata, 'vector_search_backend': 'qdrant'}}):
            with self.subTest(fields=fields):
                save_artifact(replace(original, **fields), str(path / 'artifact.json.gz'))
                with self.assertRaises(ValueError):
                    self.select()
        save_artifact(original, str(path / 'artifact.json.gz'))

    def test_six_metrics_and_changed_manifest_or_source_rejected(self):
        with self.assertRaises(ValueError):
            select_winners(self.runs, metrics=(*SELECTION_METRICS, 'Recall@50'))
        payload = self.select()
        manifest = self.root / 'selection.json'
        persist_selection(manifest, payload)
        persist_selection(manifest, payload)
        before = manifest.read_bytes()
        with self.assertRaises(ValueError):
            persist_selection(manifest, {**payload, 'query_signature': 'changed'})
        self.assertEqual(manifest.read_bytes(), before)
        self.rewrite_artifact(self.winners[0], questions=['tampered'])
        with self.assertRaises(ValueError):
            selected_run_paths(payload)

    def build_full(self):
        prepared = self.root / 'dataset'
        save_dataset(self.dataset, str(prepared / 'dataset.json.gz'), metadata=self.identity)
        write_json(prepared / 'manifest.json', self.identity)
        status(prepared)
        sources = [SourceDocument('ALQAC', parent, text) for parent, text in zip(self.dataset.doc_ids, self.dataset.contexts)]
        transform = self.root / 'transform'
        manifest = {'source_fingerprint': stable_hash([s.to_dict() for s in sources]),
                    'transform_fingerprint': 'fixture', 'serialization_version': 'serialization-v2',
                    'num_sources': 100, 'failures': []}
        write_json(transform / 'manifest.json', manifest)
        write_json(transform / 'validation.json', {'passed': True})
        (transform / 'failures.jsonl').write_text('')
        with gzip.open(transform / 'source_catalog.json.gz', 'wt') as stream:
            json.dump([s.to_dict() for s in sources], stream)
        status(transform)
        for arm in ('extraction', 'anchors'):
            path = transform / 'representations' / 'serialization-v2' / arm / 'records.jsonl'
            path.parent.mkdir(parents=True, exist_ok=True)
            records = tuple(IndexRecord(f'{arm}-{s.parent_doc_id}', s.parent_doc_id, arm, s.text, s.text, (SourceReference(s.parent_doc_id, "text", 0, len(s.text), text_hash(s.text), s.source_hash),), None, s.source_hash) for s in sources)
            path.write_text(''.join(json.dumps(record.to_dict()) + '\n' for record in records))
            for preset in PRESETS:
                contract = CONTRACTS[preset]
                dimension = contract.dimension or 2
                metadata = {**manifest, 'arm': arm, 'embedding_contract': contract.to_dict(),
                            'model_name': contract.model_id, 'dense_backend': contract.backend, 'dimension': dimension,
                            'query_prefix': contract.query_prefix}
                save_transformation_index(TransformationIndex(records, np.ones((100, dimension)),
                                                               {s.parent_doc_id: s for s in sources}, metadata),
                                          self.root / 'indexes' / f'{preset}-{arm}')
                status(self.root / 'indexes' / f'{preset}-{arm}')
        source = load_artifact(str(self.primary / 'artifact.json.gz'))
        output = self.primary / 'rerank' / 'rerank-v4.0-pro-top50'
        after = replace(source, metadata={**source.metadata, 'source_artifact_sha256': sha256(self.primary / 'artifact.json.gz'),
                                          'source_artifact': str(self.primary / 'artifact.json.gz'), 'reranker_backend': 'cohere', 'reranker_model': 'rerank-v4.0-pro', 'reranker_top_k': 50})
        save_artifact(after, str(output / 'artifact.json.gz'))
        for name in ('metrics.json', 'ranks.json', 'timing.json', 'comparison.json'):
            write_json(output / name, {'fixture': 1})
        (output / 'rank_changes.csv').write_text('qid,before,after\n')
        status(output)
        return dict(dataset_dir=prepared, transform=transform, indexes=self.root / 'indexes',
                    reformulations=self.reformulations, primary=self.primary)

    def test_full_verifier_requires_every_index_and_execution_status(self):
        args = self.build_full()
        self.assertEqual(verify_full_solution(**args)['classification'], 'FULL')
        missing = args['indexes'] / 'jina-anchors' / 'execution.status.json'
        missing.unlink()
        with self.assertRaises(FileNotFoundError):
            verify_full_solution(**args)
        self.assertFalse(missing.exists())

    def test_rerank_changed_source_and_query_rejected(self):
        self.build_full()
        output = self.primary / 'rerank' / 'rerank-v4.0-pro-top50'
        verify_rerank(output, self.primary)
        after = load_artifact(str(output / 'artifact.json.gz'))
        self.rewrite_artifact(output, metadata={**after.metadata, 'source_artifact_sha256': 'changed'})
        with self.assertRaisesRegex(ValueError, 'hash'):
            verify_rerank(output, self.primary)
        self.rewrite_artifact(output, metadata=after.metadata, questions=['different'], dense_questions=['different'])
        with self.assertRaisesRegex(ValueError, 'questions'):
            verify_rerank(output, self.primary)

    def union_module(self):
        path = Path(__file__).resolve().parents[2] / 'eval/scripts/runners/rerank_union.py'
        spec = importlib.util.spec_from_file_location('union_tests', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_union_checkpoint_torn_tail_is_repaired(self):
        module = self.union_module()
        path = self.root / 'union.jsonl'
        header = {'source_hashes': {'method': 'frozen'}}
        path.write_text(json.dumps(header) + '\n' + json.dumps({'query_index': 0, 'documents': [0], 'scores': [.5]}) + '\n{"query_index":')
        self.assertEqual(len(module.load_checkpoint(path, header, 2)), 1)
        self.assertTrue(path.read_bytes().endswith(b'\n'))
        self.assertEqual(len(path.read_text().splitlines()), 2)
        with self.assertRaises(SystemExit):
            module.load_checkpoint(path, {'different': True}, 2)

    def test_union_resume_after_partial_export_reuses_all_paid_scores(self):
        module = self.union_module()
        payload = self.select()
        selection = self.root / 'selection.json'
        persist_selection(selection, payload)
        argv = ['union', '--runs-dir', str(self.runs), '--selection', str(selection), '--api-keys-file', 'unused',
                '--checkpoint', str(self.root / 'union.jsonl'), '--bootstrap-samples', '10']
        class Scorer:
            calls = 0
            def score_documents(self, query, texts):
                self.calls += 1
                return list(range(len(texts)))
        scorer = Scorer()
        original_save = module.save_artifact
        exports = []
        def fail_second(artifact, path):
            exports.append(path)
            if len(exports) == 2:
                raise RuntimeError('interrupted export')
            original_save(artifact, path)
        with patch.object(module, 'load_api_keys', return_value=['fixture']), \
             patch.object(module, 'RoundRobinCohereReranker', return_value=scorer), patch('sys.argv', argv), \
             patch.object(module, 'save_artifact', side_effect=fail_second), patch('builtins.print'):
            with self.assertRaises(RuntimeError):
                module.main()
        self.assertEqual(scorer.calls, 1)
        with patch.object(module, 'load_api_keys', side_effect=AssertionError('checkpoint reuse must not need keys')), \
             patch.object(module, 'RoundRobinCohereReranker', side_effect=AssertionError('checkpoint reuse must not create client')), \
             patch('sys.argv', argv), patch('builtins.print'):
            module.main()
        self.assertEqual(scorer.calls, 1)
        reporter_path = Path(__file__).resolve().parents[2] / 'eval/scripts/reporting/summarize_vlogqa_full_methods.py'
        spec = importlib.util.spec_from_file_location('selected_report_tests', reporter_path)
        reporter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reporter)
        report_args = ['report', '--runs-dir', str(self.runs), '--selection', str(selection),
                       '--output-dir', str(self.root / 'summary')]
        with patch('sys.argv', report_args), patch('builtins.print'):
            reporter.main()
        coverage = json.loads((self.root / 'summary/all-methods-benchmark.json').read_text())['coverage']
        self.assertEqual(coverage['reranked_methods'], 3)
        self.assertEqual(coverage['selected_winner_count'], 2)
        self.assertTrue(coverage['primary_reranked_separately'])
        for path in selected_run_paths(payload):
            verify_rerank(path / 'rerank/rerank-v4.0-pro-top50', path)
