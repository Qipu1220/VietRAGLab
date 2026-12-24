import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

SCRIPT = Path('eval/scripts/recovery/recover_transcript_parent_coverage.py')
SPEC = importlib.util.spec_from_file_location('parent_coverage_migration', SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
with patch.object(sys, 'path', [str(SCRIPT.parent), *sys.path]):
    SPEC.loader.exec_module(MODULE)


class ParentCoverageMigrationTests(unittest.TestCase):
    def test_versioned_smoke_stage_cannot_escape_recovery_directory(self):
        path = SCRIPT.with_name('continue_parent_coverage_campaign.py')
        spec = importlib.util.spec_from_file_location('parent_coverage_director', path)
        director = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(director)
        for name in ('smoke', 'reviewed-smoke', 'reviewed-smoke-v5', 'reviewed-smoke-v20'):
            self.assertEqual(director.smoke_stage_name(name), name)
        for name in ('../corpus', '/tmp/smoke', 'corpus', 'reviewed-smoke-v0'):
            with self.assertRaises(director.argparse.ArgumentTypeError):
                director.smoke_stage_name(name)

    def audit_fixture(self):
        from vietraglab.transformations.models import SourceDocument
        source = SourceDocument('VlogQA', 'p', 'immutable source')
        payload = {'source_id': 'p', 'units': [{'text': 'immutable source', 'anchors': [{'text': 'Which source?'}]}]}
        verdict = {'source_id': 'p', 'coverage_complete': True, 'coverage_reason': '',
            'units': [{'unit': 0, 'supported': True, 'qualifiers_preserved': True, 'reason': ''}],
            'anchors': [{'unit': 0, 'anchor': 0, 'supported': True, 'answerable': True, 'reason': ''}]}
        return source, payload, verdict

    def test_malformed_audit_is_archived_and_retried_without_changing_payload(self):
        source, payload, verdict = self.audit_fixture()
        malformed = {**verdict, 'anchors': []}
        with tempfile.TemporaryDirectory() as directory:
            client = Mock(model='offline', last_usage={}, complete=Mock(side_effect=[malformed, verdict]))
            auditor = MODULE.RecoveryAuditor(client, directory)
            auditor.validate(source, payload)
            self.assertEqual(client.complete.call_count, 2)
            self.assertEqual(client.complete.call_args_list[0], client.complete.call_args_list[1])
            self.assertEqual(len(list((Path(directory) / 'invalid-verdicts').glob('*.json'))), 1)
            auditor.validate(source, payload)
            self.assertEqual(client.complete.call_count, 2)  # Valid verdict is reusable.

    def test_negative_content_audit_is_not_retried(self):
        source, payload, verdict = self.audit_fixture()
        verdict['coverage_complete'] = False
        verdict['coverage_reason'] = 'real omission'
        with tempfile.TemporaryDirectory() as directory:
            client = Mock(model='offline', last_usage={}, complete=Mock(return_value=verdict))
            with self.assertRaisesRegex(ValueError, 'real omission'):
                MODULE.RecoveryAuditor(client, directory).validate(source, payload)
            client.complete.assert_called_once()

    def test_malformed_audit_stops_after_three_attempts(self):
        source, payload, verdict = self.audit_fixture()
        verdict['anchors'] = []
        with tempfile.TemporaryDirectory() as directory:
            client = Mock(model='offline', last_usage={}, complete=Mock(return_value=verdict))
            with self.assertRaisesRegex(ValueError, 'omitted/duplicated'):
                MODULE.RecoveryAuditor(client, directory).validate(source, payload)
            self.assertEqual(client.complete.call_count, 3)

    def test_reviewed_only_failure_never_requests_replacement_generation(self):
        from vietraglab.transformations.models import SourceDocument
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = SimpleNamespace(source_job=root / 'source', job_root=root / 'job',
                output=root / 'output', cache_root=root / 'cache', check=False,
                reviewed_correction=None, reviewed_only=True)
            args.source_job.mkdir()
            args.job_root.mkdir()
            config = MODULE.TransformationConfig(dataset='VlogQA', model='offline-model')
            source = SourceDocument('VlogQA', 'p', 'immutable source')
            frozen = {'producer_sha256': 'producer', 'factual_audit': {'model': 'audit'}, 'migration': {}}
            auditor = Mock(contract=frozen['factual_audit'])
            with patch.object(MODULE, 'prepare', return_value=(frozen, Mock(), Mock(), config, [source])), \
                    patch.object(MODULE, '_source_windows', return_value=[source]), \
                    patch.object(MODULE, 'TransformationRunner') as runner, \
                    patch.object(MODULE, 'OpenAIJSONClient') as client, \
                    patch.object(MODULE, 'RecoveryAuditor', return_value=auditor):
                runner.return_value._cache_key.return_value = 'key'
                self.assertEqual(MODULE.run(args), 1)
                client.assert_called_once()  # Auditor client only; no generator client.
                runner.return_value.transform.assert_not_called()
            report = json.loads((args.output / 'report.json').read_text())
            self.assertEqual(report['status'], 'BLOCKED')
            self.assertFalse(report['generation_allowed'])
            self.assertEqual(report['missing_parents'], ['p'])

    def test_review_bundle_selects_only_matching_parent_and_rejects_duplicates(self):
        source = SimpleNamespace(parent_doc_id='p')
        one, two = {'parent': 'p'}, {'parent': 'q'}
        self.assertEqual(MODULE.correction_for(source, {'corrections': [one, two]}), one)
        self.assertIsNone(MODULE.correction_for(source, {'corrections': [two]}))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            MODULE.correction_for(source, {'corrections': [one, one]} )

    def test_reviewed_candidate_is_pinned_despite_newer_rejections_or_valid_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory)
            (cache / 'rejected').mkdir()
            reviewed = cache / 'rejected/key-attempt-3.json'
            reviewed.write_text('{}')
            (cache / 'rejected/key-attempt-6.json').write_text('{}')
            (cache / 'key.json').write_text('{}')
            source = SimpleNamespace(parent_doc_id='p')
            correction = {'parent': 'p', 'rejected_path': str(reviewed)}
            self.assertEqual(MODULE.candidate_path(cache, 'key', source, correction), reviewed)
            self.assertIsNone(MODULE.candidate_path(cache, 'other-key', source, correction))
            self.assertIsNone(MODULE.candidate_path(cache / 'other-namespace', 'key', source, correction))
            reviewed.unlink()
            with self.assertRaisesRegex(ValueError, 'missing'):
                MODULE.candidate_path(cache, 'key', source, correction)

    def test_reviewed_response_is_bound_to_exact_parent_source_and_rejected_file(self):
        from vietraglab.transformations.models import SourceDocument
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rejected.json'
            before, after = {'source_id': 'p', 'units': []}, {'source_id': 'p', 'units': [{'text': 'source literal'}]}
            path.write_text(json.dumps({'response': before}))
            source = SourceDocument('VlogQA', 'p', 'immutable ASR text')
            correction = {'parent': 'p', 'source_hash': source.source_hash,
                          'rejected_path': str(path), 'rejected_sha256': MODULE.sha256(path), 'before': before, 'after': after}
            self.assertEqual(MODULE.reviewed_payload(path, before, source, correction), after)
            with self.assertRaisesRegex(ValueError, 'identity changed'):
                MODULE.reviewed_payload(path, before, SourceDocument('VlogQA', 'p', 'changed source'), correction)
            path.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'identity changed'):
                MODULE.reviewed_payload(path, before, source, correction)

    def snapshot_fixture(self, root):
        args = SimpleNamespace(source_job=root / 'job', source_snapshot=root / 'old', snapshot=root / 'new')
        args.source_job.mkdir()
        for directory, label in ((args.source_snapshot, 'old'), (args.snapshot, 'new')):
            hashes = {}
            for name in MODULE.ALLOWED_CHANGES:
                path = directory / 'src' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(label + name)
                hashes[name] = MODULE.sha256(path)
            (directory / 'manifest.json').write_text(json.dumps({'source_hashes': hashes, 'query_rewriter_contract': {'model': 'same-qwen'}}))
        old = json.loads((args.source_snapshot / 'manifest.json').read_text())
        producer = 'vietraglab/evaluation/paper_campaign_job.py'
        (args.source_job / 'job.json').write_text(json.dumps({'producer_sha256': old['source_hashes'][producer],
            'producer_dependencies': {k.removeprefix('vietraglab/'): v for k, v in old['source_hashes'].items() if k != producer}}))
        return args

    def test_explicit_migration_verifies_both_snapshots_and_records_new_producer_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.snapshot_fixture(Path(directory))
            path = args.snapshot / 'src/vietraglab/evaluation/paper_campaign_job.py'
            with patch.object(MODULE.paper_campaign_job, '__file__', str(path)):
                result = MODULE.validate_migration(args)
                self.assertEqual(result['producer_sha256'], MODULE.sha256(path))
                path.write_text('unexpected mutation')
                with self.assertRaisesRegex(ValueError, 'snapshot changed'):
                    MODULE.validate_migration(args)

    def test_query_model_change_is_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.snapshot_fixture(Path(directory))
            path = args.snapshot / 'manifest.json'
            value = json.loads(path.read_text())
            value['query_rewriter_contract']['model'] = 'different-model'
            path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError, 'changes more than'):
                MODULE.validate_migration(args)

    def test_numeric_checklist_and_mentions_are_exact_source_data_and_schema_is_unchanged(self):
        text = 'Dùng 300 ml nước rồi thêm 40g đường'
        body = {'source': {'source_id': 'p', 'text': text, 'metadata': {}}, 'dataset': 'VlogQA'}
        base = Mock(model='offline-gpt', last_usage={})
        base.complete.return_value = {'source_id': 'p', 'units': []}
        MODULE.ParentCoverageClient(base).complete(system_prompt='unchanged', user_input=json.dumps(body), schema={'canonical': True})
        submitted = json.loads(base.complete.call_args.kwargs['user_input'])
        self.assertEqual(submitted['source']['required_numbers'], ['300', '40'])
        self.assertEqual(submitted['source']['text'], text)
        for mention in submitted['source']['numeric_mentions']:
            self.assertEqual(mention['text'], text[mention['start']:mention['end']])
        self.assertEqual(base.complete.call_args.kwargs['schema'], {'canonical': True})
        self.assertEqual(base.complete.call_args.kwargs['system_prompt'], 'unchanged')


if __name__ == '__main__':
    unittest.main()
