import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from vietraglab.evaluation import deferred_model_campaign as controller
from vietraglab.evaluation.experiment_campaign import select_methods


class DeferredSelectionTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {'methods': [
            {'dataset': 'ALQAC', 'id': 'baseline', 'models': ['embeddinggemma']},
            {'dataset': 'ALQAC', 'id': 'improvement', 'models': ['e5']},
            {'dataset': 'CSConDa', 'id': 'improvement', 'models': ['e5']}]}

    def test_selection_retains_original_full_matrix_and_method_configuration(self):
        before = copy.deepcopy(self.manifest)
        selected = select_methods(self.manifest, dataset='ALQAC', method_ids={'improvement'})
        self.assertEqual(selected, [self.manifest['methods'][1]])
        self.assertEqual(self.manifest, before)

    def test_unknown_or_out_of_scope_method_is_not_silently_dropped(self):
        with self.assertRaisesRegex(ValueError, 'unknown method'):
            select_methods(self.manifest, dataset='CSConDa', method_ids={'baseline'})

    def test_default_and_single_method_selection_remain_unchanged(self):
        self.assertEqual(select_methods(self.manifest), self.manifest['methods'])
        self.assertEqual(select_methods(self.manifest, method='baseline'), [self.manifest['methods'][0]])

    def test_ambiguous_filters_rejected(self):
        with self.assertRaises(ValueError):
            select_methods(self.manifest, method='baseline', method_ids={'improvement'})

    def test_only_unavailable_gated_rows_are_blocked(self):
        manifest = {**self.manifest, 'protocol': {}}
        with patch.object(controller, 'FrozenSearch') as search:
            search.return_value.prepare.side_effect = FileNotFoundError('missing model assets')
            blocked = controller.blocked_rows(manifest, {'ALQAC': {}}, available=False)
        self.assertEqual([r['id'] for r in blocked], ['baseline'])
        self.assertEqual(len(self.manifest['methods']), 3)
        with patch.object(controller, 'FrozenSearch') as search:
            self.assertFalse(controller.blocked_rows(manifest, {'ALQAC': {}}, available=False))
            search.return_value.prepare.assert_called_once()

    def test_blocked_markers_preserve_target_and_prior_success(self):
        row = {**self.manifest['methods'][0], 'plan': 'paper'}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            controller.mark_blocked(root, [row], 'HF_TOKEN_MISSING')
            path = root / 'datasets/ALQAC/paper/baseline/attempt-0001/execution.status.json'
            marker = json.loads(path.read_text())
            self.assertEqual(marker['status'], 'BLOCKED')
            self.assertTrue(marker['deferred_external_dependency'])
            marker['status'] = 'SUCCEEDED'
            path.write_text(json.dumps(marker))
            with self.assertRaisesRegex(ValueError, 'successful baseline'):
                controller.mark_blocked(root, [row], 'HF_TOKEN_MISSING')
            self.assertEqual(json.loads(path.read_text())['status'], 'SUCCEEDED')

    def test_missing_token_never_retries_gated_download(self):
        with patch('huggingface_hub.snapshot_download', side_effect=FileNotFoundError), \
                patch('huggingface_hub.get_token', return_value=None), \
                patch.object(controller, '_dotenv_value', return_value=None), \
                patch.object(controller.subprocess, 'run') as download:
            ready, reason = controller.gemma_ready(Mock())
        self.assertFalse(ready)
        self.assertIn('HF_TOKEN_MISSING', reason)
        download.assert_not_called()


if __name__ == '__main__':
    unittest.main()
