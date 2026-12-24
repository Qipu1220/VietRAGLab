import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from vietraglab.cli import parse_args
from vietraglab.rerank.cohere import RoundRobinCohereReranker, load_api_keys
from vietraglab.rerank.factory import DEFAULT_MODELS


class FakeRateLimitError(RuntimeError):
    status_code = 429


class RemoteProtocolError(RuntimeError):
    pass


class RoundRobinTests(unittest.TestCase):
    def test_key_file_handles_bom_blanks_whitespace_and_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cohere.txt"
            path.write_text("\ufeff fake-a \n\n fake-b\nfake-a\n", encoding="utf-8")
            self.assertEqual(load_api_keys(str(path)), ["fake-a", "fake-b"])
            path.write_text(" \n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "contains no keys"):
                load_api_keys(str(path))
            with self.assertRaisesRegex(RuntimeError, "Cannot read"):
                load_api_keys(str(path.parent / "missing"))

    def test_query_rotation_and_empty_documents(self):
        clients = [MagicMock(), MagicMock(), MagicMock()]
        calls = []
        for i, client in enumerate(clients):
            client.score_documents.side_effect = lambda q, docs, i=i: calls.append((i, q, docs)) or [i]
        with patch("vietraglab.rerank.cohere.CohereReranker", side_effect=clients):
            model = RoundRobinCohereReranker(api_keys=["fake-a", "fake-b", "fake-c"], model="test")
        self.assertEqual(model.key_count, 3)
        self.assertEqual(model.next_key_slot, 1)
        self.assertEqual(model.score_documents("empty", []), [])
        self.assertEqual(model.next_key_slot, 1)
        for i in range(7):
            self.assertEqual(model.next_key_slot, (i % 3) + 1)
            self.assertEqual(model.score_documents(f"q{i}", ["window1", "window2"]), [i % 3])
        self.assertEqual([i for i, _, _ in calls], [0, 1, 2, 0, 1, 2, 0])
        self.assertEqual(len(calls), 7)

    def test_failure_is_not_retried_on_another_key(self):
        first, second = MagicMock(), MagicMock()
        first.score_documents.side_effect = RuntimeError("429")
        with patch("vietraglab.rerank.cohere.CohereReranker", side_effect=[first, second]):
            model = RoundRobinCohereReranker(api_keys=["fake-a", "fake-b"], model="test")
        with self.assertRaisesRegex(RuntimeError, "429"):
            model.score_documents("q", ["d"])
        first.score_documents.assert_called_once()
        second.score_documents.assert_not_called()

    def test_429_cools_key_and_retries_next_key(self):
        first, second = MagicMock(), MagicMock()
        first.score_documents.side_effect = FakeRateLimitError("limited")
        second.score_documents.return_value = [0.8]
        events = []
        with patch("vietraglab.rerank.cohere.CohereReranker", side_effect=[first, second]):
            model = RoundRobinCohereReranker(
                api_keys=["fake-a", "fake-b"], model="test",
                rate_limit_backoff_seconds=5,
                on_event=lambda event, fields: events.append((event, fields)),
            )
        self.assertEqual(model.score_documents("q", ["d"]), [0.8])
        first.score_documents.assert_called_once()
        second.score_documents.assert_called_once()
        attempts = [fields["key_slot"] for event, fields in events if event == "attempt"]
        self.assertEqual(attempts, [1, 2])
        limited = next(fields for event, fields in events if event == "rate_limited")
        self.assertEqual(limited["cooldown_seconds"], 5)

    def test_remote_disconnect_cools_key_and_retries_next_key(self):
        first, second = MagicMock(), MagicMock()
        first.score_documents.side_effect = RemoteProtocolError(
            "Server disconnected without sending a response."
        )
        second.score_documents.return_value = [0.8]
        events = []
        with patch("vietraglab.rerank.cohere.CohereReranker", side_effect=[first, second]):
            model = RoundRobinCohereReranker(
                api_keys=["fake-a", "fake-b"], model="test",
                on_event=lambda event, fields: events.append((event, fields)),
            )
        self.assertEqual(model.score_documents("q", ["d"]), [0.8])
        first.score_documents.assert_called_once()
        second.score_documents.assert_called_once()
        transient = next(fields for event, fields in events if event == "transient_error")
        self.assertEqual(transient["error_type"], "RemoteProtocolError")

    def test_all_limited_keys_wait_for_earliest_cooldown(self):
        first, second = MagicMock(), MagicMock()
        first.score_documents.side_effect = [FakeRateLimitError("limited-a"), [0.9]]
        second.score_documents.side_effect = FakeRateLimitError("limited-b")
        now = [100.0]
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            now[0] += seconds

        with patch("vietraglab.rerank.cohere.CohereReranker", side_effect=[first, second]):
            model = RoundRobinCohereReranker(
                api_keys=["fake-a", "fake-b"], model="test",
                max_rate_limit_retries=2,
                rate_limit_backoff_seconds=5,
                rate_limit_max_backoff_seconds=5,
                clock=lambda: now[0], sleep=sleep,
            )
        self.assertEqual(model.score_documents("q", ["d"]), [0.9])
        self.assertEqual(sleeps, [5.0])
        self.assertEqual(first.score_documents.call_count, 2)
        second.score_documents.assert_called_once()

    def test_429_retry_budget_is_bounded(self):
        client = MagicMock()
        client.score_documents.side_effect = FakeRateLimitError("still limited")
        now = [0.0]
        with patch("vietraglab.rerank.cohere.CohereReranker", return_value=client):
            model = RoundRobinCohereReranker(
                api_keys=["fake-a"], model="test", max_rate_limit_retries=1,
                rate_limit_backoff_seconds=1, clock=lambda: now[0],
                sleep=lambda seconds: now.__setitem__(0, now[0] + seconds),
            )
        with self.assertRaises(FakeRateLimitError):
            model.score_documents("q", ["d"])
        self.assertEqual(client.score_documents.call_count, 2)

    def test_single_key_wraps_and_empty_keys_fail(self):
        with patch("vietraglab.rerank.cohere.CohereReranker") as factory:
            model = RoundRobinCohereReranker(api_keys=["fake-a"], model="test")
            for _ in range(3):
                model.score_documents("q", ["d"])
            self.assertEqual(factory.return_value.score_documents.call_count, 3)
            for keys in ([], [" "]):
                with self.assertRaises(ValueError):
                    RoundRobinCohereReranker(api_keys=keys, model="test")

    def test_cli_defaults_and_explicit_single_key_mode(self):
        base = ["viet-rag", "rerank", "--run-dir", "unused"]
        with patch.object(sys, "argv", base):
            args = parse_args()
            self.assertEqual(args.api_keys_file, "secrets/cohere.txt")
            self.assertIsNone(args.api_key_env)
            self.assertEqual(args.max_rate_limit_retries, 60)
            self.assertEqual(args.max_transient_retries, 8)
            self.assertEqual(args.rate_limit_backoff_seconds, 30.0)
            self.assertEqual(args.rate_limit_max_backoff_seconds, 300.0)
            self.assertEqual(DEFAULT_MODELS["cohere"], "rerank-v4.0-pro")
        with patch.object(sys, "argv", base + ["--api-key-env", "MY_KEY"]):
            self.assertEqual(parse_args().api_key_env, "MY_KEY")
        with patch.object(sys, "argv", base + ["--api-keys-file", "custom.txt"]):
            self.assertEqual(parse_args().api_keys_file, "custom.txt")
        with patch.object(sys, "argv", base + ["--api-key-env", "MY_KEY", "--api-keys-file", "custom.txt"]), \
             patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                parse_args()


if __name__ == "__main__":
    unittest.main()
