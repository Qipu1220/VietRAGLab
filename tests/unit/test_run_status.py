import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from vietraglab.artifacts import RunArtifact, save_artifact

_spec = importlib.util.spec_from_file_location(
    "run_status", Path(__file__).parents[2] / "eval" / "scripts" / "run_status.py",
)
run_status = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(run_status)


class RunStatusTests(unittest.TestCase):
    def _artifact(self, path: Path) -> None:
        save_artifact(RunArtifact(
            questions=["q0", "q1", "q2"], contexts=["d"], gold_lists=[[0], [0], [0]],
            qids=["0", "1", "2"], rankings=[[0], [0], [0]], scores=[[1.0], [1.0], [1.0]],
            metadata={}, doc_ids=["d0"],
        ), str(path))

    def test_collects_running_and_pending_reranks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            index = root / "indexes" / "model-a"
            index.mkdir(parents=True)
            (index / "manifest.json").write_text("{}", encoding="utf-8")
            for name in ("run-a", "run-b"):
                run = root / "runs" / name
                run.mkdir(parents=True)
                self._artifact(run / "artifact.json.gz")
                (run / "metrics.json").write_text("{}", encoding="utf-8")

            rerank = root / "runs" / "run-a" / "rerank" / "cohere-top50"
            rerank.mkdir(parents=True)
            checkpoint_rows = [
                {"version": 1},
                {"query_index": 0, "qid": "0"},
                {"query_index": 1, "qid": "1"},
            ]
            (rerank / "checkpoint.jsonl").write_text(
                "\n".join(json.dumps(row) for row in checkpoint_rows) + "\n", encoding="utf-8",
            )
            log_rows = [
                {"timestamp": "2026-01-01T00:00:00+00:00", "event": "rerank.scoring.started"},
                {"timestamp": "2026-01-01T00:00:10+00:00", "event": "rerank.query.succeeded",
                 "query_index": 1},
            ]
            (rerank / "execution.log.jsonl").write_text(
                "\n".join(json.dumps(row) for row in log_rows) + "\n", encoding="utf-8",
            )

            status = run_status.collect_status(
                root, rerank_labels=["cohere-top50"], stale_seconds=10_000,
            )

        self.assertEqual(len(status["indexes"]), 1)
        self.assertEqual(len(status["retrievals"]), 2)
        by_name = {item["name"]: item for item in status["reranks"]}
        running = by_name["runs/run-a/rerank/cohere-top50"]
        self.assertEqual(running["completed"], 2)
        self.assertAlmostEqual(running["percent"], 200 / 3)
        self.assertEqual(by_name["runs/run-b/rerank/cohere-top50"]["state"], "PENDING")


if __name__ == "__main__":
    unittest.main()
