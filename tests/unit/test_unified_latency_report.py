import csv
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parents[2] / 'eval' / 'scripts' / 'reporting'
sys.path.insert(0, str(REPORT_DIR))
try:
    spec = importlib.util.spec_from_file_location('unified_latency_report', REPORT_DIR / 'campaign_unified_table.py')
    reporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reporter)
finally:
    sys.path.pop(0)


class LatencyJoinTests(unittest.TestCase):
    def fixture(self, root):
        (root / 'process.json').write_text(json.dumps({'status': 'SUCCEEDED'}))
        (root / 'job.json').write_text(json.dumps({'source_quality_spec': 'spec'}))
        (root / 'baseline-reference.json').write_text(json.dumps({'CSConDa': 'p1-bm25'}))
        rows = []
        for method, plan, mean, kind in [('p1-bm25', 'paper', 10, 'measured-search-only-no-encoder'),
                                          ('p2-improve', 'individual', 15, 'estimated-from-shared-measured-components')]:
            path = root / 'datasets' / 'CSConDa' / plan / method
            path.mkdir(parents=True)
            raw = json.dumps({'status': 'SUCCEEDED', 'mean_ms': mean, 'mean_kind': kind,
                              'source_artifact_sha256': 'source'}).encode()
            (path / 'timing.json').write_bytes(raw)
            (path / 'artifacts.sha256.json').write_text(json.dumps({'timing.json': hashlib.sha256(raw).hexdigest()}))
            rows.append({'dataset': 'CSConDa', 'method': method, 'plan': plan, 'query_mode': 'original'})
        with (root / 'latency.csv').open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def test_matching_results_join_and_relative_values(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.fixture(root)
            values, info = reporter.load_latency(root, 'spec', {('CSConDa', 'p1-bm25'): {'artifact_sha256': 'source'}})
            self.assertEqual(info['reported_cases'], 2)
            self.assertEqual(values['CSConDa', 'p2-improve']['delta_ms'], 5)
            self.assertEqual(values['CSConDa', 'p2-improve']['ratio'], 1.5)
            self.assertEqual(values['CSConDa', 'p2-improve']['mean_ms'], 15)

    def test_foreign_campaign_and_artifact_cannot_join(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.fixture(root)
            with self.assertRaisesRegex(ValueError, 'campaign identities'):
                reporter.load_latency(root, 'foreign', {})
            with self.assertRaisesRegex(ValueError, 'source artifact differs'):
                reporter.load_latency(root, 'spec', {('CSConDa', 'p1-bm25'): {'artifact_sha256': 'foreign'}})

    def test_modified_timing_cannot_join(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.fixture(root)
            (root / 'datasets/CSConDa/paper/p1-bm25/timing.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                reporter.load_latency(root, 'spec', {})

    def test_pending_empty_csv_never_makes_zero_timings(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / 'latency.csv').write_text('dataset,method,mean_ms\n')
            (root / 'process.json').write_text(json.dumps({'status': 'AWAITING_APPROVAL'}))
            values, info = reporter.load_latency(root, 'spec', {})
            self.assertEqual(values, {})
            self.assertEqual(info['status'], 'AWAITING_APPROVAL')
            self.assertEqual(info['reported_cases'], 0)


if __name__ == '__main__':
    unittest.main()
