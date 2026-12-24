import argparse
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import numpy as np

from vietraglab.artifacts import RunArtifact, save_artifact
from vietraglab.cli import main
from vietraglab.data import RetrievalDataset, save_dataset
from vietraglab.observability import LOGGER, ExecutionLogger
from vietraglab.retrieval import VectorStore, save_vector_store


class ExecutionLoggingTests(unittest.TestCase):
    def tearDown(self):
        LOGGER.reset("unknown")

    def test_jsonl_and_terminal_status_redact_secret_values(self):
        logger = ExecutionLogger()
        logger.reset("rerank")
        with tempfile.TemporaryDirectory() as directory, redirect_stderr(StringIO()):
            output = Path(directory)
            logger.attach(output)
            logger.event(
                "credentials.loaded",
                message="api_key=sk-very-secret-value",
                api_key="sk-very-secret-value",
                input_tokens=123,
            )
            logger.finish("SUCCEEDED")
            text = (output / "execution.log.jsonl").read_text(encoding="utf-8")
            status = json.loads((output / "execution.status.json").read_text(encoding="utf-8"))
        self.assertNotIn("sk-very-secret-value", text)
        self.assertIn("[REDACTED]", text)
        self.assertIn('"input_tokens":123', text)
        self.assertEqual(status["status"], "SUCCEEDED")

    def test_cli_error_handler_returns_nonzero_and_logs_failure(self):
        args = argparse.Namespace(command="prepare")
        with patch("vietraglab.cli.parse_args", return_value=args), \
             patch("vietraglab.cli._prepare", side_effect=RuntimeError("synthetic failure")), \
             redirect_stderr(StringIO()) as stderr:
            code = main()
        self.assertEqual(code, 1)
        self.assertIn("execution.failed", stderr.getvalue())
        self.assertIn("synthetic failure", stderr.getvalue())


class EvalVerificationTests(unittest.TestCase):
    def _write_status(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "execution.status.json").write_text(
            '{"status":"SUCCEEDED"}', encoding="utf-8",
        )

    def test_verifier_requires_all_success_markers_and_artifacts(self):
        from eval.scripts.verify_eval import verify

        dataset = RetrievalDataset(["q"], ["doc"], [[0]], ["q0"], ["d0"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset_dir, index_dir, run_dir = root / "dataset", root / "index", root / "runs" / "dense"
            save_dataset(dataset, str(dataset_dir / "dataset.json.gz"))
            save_vector_store(
                VectorStore(dataset, np.array([[1.0]], dtype=np.float32), {
                    "model_name": "fake", "dimension": 1,
                }),
                str(index_dir),
            )
            self._write_status(dataset_dir)
            self._write_status(index_dir)
            self._write_status(run_dir)
            save_artifact(
                RunArtifact(["q"], ["doc"], [[0]], ["q0"], [[0]], [[1.0]], {}, doc_ids=["d0"]),
                str(run_dir / "artifact.json.gz"),
            )
            for filename, content in {
                "metrics.json": '{"Recall@1":1.0}', "ranks.json": '{"q0":["d0"]}',
                "timing.json": '{}', "usage.json": '{}',
            }.items():
                (run_dir / filename).write_text(content, encoding="utf-8")
            result = verify(
                dataset_dir=dataset_dir, index_dir=index_dir, secondary_index_dir=None,
                runs_dir=root / "runs", expected_runs=["dense"],
            )
            self.assertEqual(result["status"], "SUCCEEDED")
            (run_dir / "usage.json").unlink()
            with self.assertRaisesRegex(ValueError, "missing artifacts"):
                verify(
                    dataset_dir=dataset_dir, index_dir=index_dir, secondary_index_dir=None,
                    runs_dir=root / "runs", expected_runs=["dense"],
                )


if __name__ == "__main__":
    unittest.main()
