import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from vietraglab.artifacts import RunArtifact, save_artifact

_spec = importlib.util.spec_from_file_location(
    "summarize_runs",
    Path(__file__).resolve().parents[2] / "eval" / "scripts" / "summarize_runs.py",
)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)


class RunSummaryTests(unittest.TestCase):
    def write_run(self, directory, *, rerank=False):
        directory.mkdir(parents=True)
        metadata = {"method": "hybrid", "dense_model": "test-embedding"}
        if rerank:
            metadata.update(
                reranker_model="test-reranker",
                query_reformulation={"dense_language": "vi", "bm25_language": "vi", "shared_query": True},
            )
        save_artifact(RunArtifact(["q"], ["d"], [[0]], ["q0"], [[0]], [[1.]], metadata), str(directory / "artifact.json.gz"))
        (directory / "metrics.json").write_text(json.dumps({"Recall@1": 1.0}), encoding="utf-8")

    def test_summary_keeps_each_run_and_includes_timing_and_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_run(root / "runs" / "hybrid")
            reranked = root / "runs" / "hybrid" / "rerank"
            self.write_run(reranked, rerank=True)
            (reranked / "timing.json").write_text('{"milliseconds_per_query": 12.5}', encoding="utf-8")
            (reranked / "usage.json").write_text('{"query_embeddings": {"requests_current": 2}}', encoding="utf-8")
            (reranked / "comparison.json").write_text('{"MRR@10": {"delta": 0.1, "ci95_low": 0.01}}', encoding="utf-8")
            output = root / "summary.csv"
            self.assertEqual(_module.summarize(root / "runs", output), 2)
            with output.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            rows = {row["stage"]: row for row in rows}
            self.assertEqual(rows["rag"]["query_mode"], "original")
            self.assertEqual(rows["rerank"]["query_mode"], "reformulated")
            self.assertEqual(rows["rerank"]["timing.milliseconds_per_query"], "12.5")
            self.assertEqual(rows["rerank"]["comparison.MRR@10.delta"], "0.1")
            self.assertEqual(rows["rerank"]["usage.query_embeddings.requests_current"], "2")
            self.assertEqual(rows["rag"]["timing.milliseconds_per_query"], "")

    def test_empty_input_does_not_overwrite_existing_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "summary.csv"
            output.write_text("keep", encoding="utf-8")
            with self.assertRaises(ValueError):
                _module.summarize(root / "absent", output)
            self.assertEqual(output.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
