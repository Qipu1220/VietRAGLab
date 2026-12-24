import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

REPORT_DIR = Path(__file__).resolve().parents[2] / 'eval/scripts/reporting'
sys.path.insert(0, str(REPORT_DIR))
try:
    spec = importlib.util.spec_from_file_location('single_query_probe', REPORT_DIR / 'one_query_latency_probe.py')
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
finally:
    sys.path.pop(0)


class SingleRequestBudgetTests(unittest.TestCase):
    def test_one_request_is_permanently_reserved_before_network(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            client = SimpleNamespace(embeddings=SimpleNamespace(create=Mock(return_value=SimpleNamespace(
                data=[SimpleNamespace(embedding=[0.6, 0.8])], usage=SimpleNamespace(prompt_tokens=2)))))
            factory = Mock(return_value=client)
            contract = SimpleNamespace(model_id='text-embedding-3-large', dimension=2)
            elapsed, detail = probe.one_openai_call('public test query', contract, root, factory)
            self.assertGreater(elapsed, 0)
            self.assertEqual(detail['api_requests'], 1)
            self.assertEqual(detail['retries'], 0)
            with self.assertRaises(FileExistsError):
                probe.one_openai_call('public test query', contract, root, factory)
            client.embeddings.create.assert_called_once()
            factory.assert_called_once()

    def test_failed_request_is_not_automatically_retried(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            client = SimpleNamespace(embeddings=SimpleNamespace(create=Mock(side_effect=TimeoutError('network'))))
            contract = SimpleNamespace(model_id='text-embedding-3-large', dimension=2)
            with self.assertRaises(TimeoutError):
                probe.one_openai_call('public test query', contract, root, lambda: client)
            with self.assertRaises(FileExistsError):
                probe.one_openai_call('public test query', contract, root, lambda: client)
            client.embeddings.create.assert_called_once()


if __name__ == '__main__':
    unittest.main()
