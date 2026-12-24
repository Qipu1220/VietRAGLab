import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from vietraglab.data import RetrievalDataset, dataset_fingerprints, load_dataset
from vietraglab.query_formula import reformulate_queries
from vietraglab.transformations import (
    MockLLMClient,
    OpenAIBatchJSONClient,
    SourceDocument,
    SourceReference,
    TransformationConfig,
    TransformationIndex,
    TransformationRunner,
    WhitespaceTokenCounter,
    assert_qrels_unchanged,
    build_index_records,
    combine_parent_channels,
    encode_mock,
    fuse_parent_score_rows,
    get_profile,
    max_pool_parent_scores,
    retrieve_transformation,
    save_transformation_index,
    sources_from_retrieval_dataset,
)
from vietraglab.transformations.models import ExtractionUnit, IndexRecord, TransformationResult, text_hash
from vietraglab.transformations.profiles import render_system_prompt
from vietraglab.transformations.validation import (
    _find_whitespace_tolerant_quote,
    canonicalize_payload,
    evidence_span_catalog,
)


class TransformationTests(unittest.TestCase):
    def test_qdrant_candidate_rows_fuse_by_parent_with_stable_order(self):
        rows = fuse_parent_score_rows(
            [
                [{"d1": 0.9, "d2": 0.1}],
                [{"d2": 0.8, "d3": 0.2}],
            ],
            weights=[0.5, 0.5],
            limit=3,
            parent_order=["d1", "d2", "d3"],
        )
        self.assertEqual(list(rows[0]), ["d1", "d2", "d3"])
        self.assertEqual(rows[0]["d1"], 0.5)
        self.assertEqual(rows[0]["d2"], 0.5)

    def test_channel_fusion_renormalizes_weights_for_raw_only_documents(self):
        parents, scores = combine_parent_channels(
            {
                "raw": (["d1", "d2"], np.asarray([[0.0, 1.0]])),
                "extraction": (["d1", "d2"], np.asarray([[1.0, -np.inf]])),
            },
            weights={"raw": 0.4, "extraction": 0.6},
            normalize_available_weights=True,
        )
        self.assertEqual(parents, ["d1", "d2"])
        self.assertEqual(scores[0, 1], 1.0)

    def test_vinewsqa_prompt_uses_medical_news_domain_policy(self):
        profile = get_profile("ViNewsQA")
        prompt = render_system_prompt(profile)
        self.assertIn("healthcare and medical news events with attributed reporting", prompt)
        self.assertIn("drug names", prompt)
        self.assertIn("reported uncertainty", prompt)
        self.assertIn("retain age or place when it is evidence-bearing", prompt)

    def run_result(self, text, *, special_tokens=1):
        source = SourceDocument("ALQAC", "d1", text)
        counter = WhitespaceTokenCounter(special_tokens=special_tokens)
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="mock", checkpoint_path=str(Path(directory) / "checkpoint.sqlite"),
                cache_dir=str(Path(directory) / "cache"), retry_base_seconds=0,
            )
            result = TransformationRunner(get_profile("ALQAC"), config, MockLLMClient(), counter).transform([source])
            build_index_records(result, arm="extraction", counter=counter, max_tokens=512)
            return result

    def test_embedding_boundary_includes_prefix_context_and_special_tokens(self):
        for final_tokens, record_count in ((511, 1), (512, 1), (513, 2)):
            result = self.run_result(" ".join(f"fact{i}" for i in range(final_tokens - 1)))
            self.assertEqual(len(result.records["extraction"]), record_count, final_tokens)

    def test_split_keeps_all_facts_and_source_reference(self):
        facts = [f"fact-{index}" for index in range(700)]
        result = self.run_result(" ".join(facts), special_tokens=1)
        pieces = result.records["extraction"]
        self.assertGreater(len(pieces), 1)
        self.assertEqual(" ".join(record.lexical_text for record in pieces).split(), facts)
        for record in pieces:
            self.assertTrue(record.evidence_refs)
            record.evidence_refs[0].validate(result.sources[0])

    def test_split_across_multiple_evidence_spans_keeps_conservative_provenance(self):
        source = SourceDocument("ALQAC", "d1", "alpha beta gamma delta epsilon zeta")
        first = SourceReference("d1", "text", 0, 16, text_hash(source.text[0:16]), source.source_hash)
        second = SourceReference("d1", "text", 17, len(source.text), text_hash(source.text[17:]), source.source_hash)
        unit = ExtractionUnit(
            "unit-1", "d1", source.text, "", (first, second),
        )
        result = TransformationResult([source], [unit], [], {})

        records = build_index_records(
            result, arm="extraction", counter=WhitespaceTokenCounter(), max_tokens=4,
        )["extraction"]

        self.assertGreater(len(records), 1)
        self.assertEqual(records[0].evidence_refs, (first, second))
        for record in records:
            for ref in record.evidence_refs:
                ref.validate(source)

    def test_anchor_is_independent_record_and_resolves_original_evidence(self):
        result = self.run_result("Một quy định có số 42 và điều kiện rõ ràng.")
        anchors = result.records["anchors"]
        self.assertEqual(len(anchors), 1)
        self.assertEqual(anchors[0].channel, "anchor")
        self.assertNotIn("Question:", anchors[0].lexical_text)
        self.assertEqual(anchors[0].evidence_refs[0].start_char, 0)
        self.assertEqual(anchors[0].evidence_refs[0].end_char, len(result.sources[0].text))

    def test_cache_resume_does_not_duplicate_outputs(self):
        source = SourceDocument("ALQAC", "d1", "một nguồn có dữ kiện")
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="mock", checkpoint_path=str(Path(directory) / "checkpoint.sqlite"),
                cache_dir=str(Path(directory) / "cache"), retry_base_seconds=0,
            )
            runner = TransformationRunner(get_profile("ALQAC"), config, MockLLMClient(), WhitespaceTokenCounter())
            first = runner.transform([source])
            second = runner.transform([source])
            self.assertEqual(first.extractions, second.extractions)
            self.assertEqual(first.usage["requests"], 1)
            self.assertEqual(second.usage["requests"], 0)
            self.assertEqual(second.usage["cache_hits"], 1)

    def test_successful_resume_removes_stale_failure_report(self):
        source = SourceDocument("ALQAC", "d1", "một nguồn có dữ kiện")
        with tempfile.TemporaryDirectory() as directory:
            cache_dir = Path(directory) / "cache"
            cache_dir.mkdir()
            stale_report = cache_dir / "last-failures.jsonl"
            stale_report.write_text('{"error":"old failure"}\n', encoding="utf-8")
            config = TransformationConfig(
                dataset="ALQAC", model="mock", cache_dir=str(cache_dir), retry_base_seconds=0,
            )
            TransformationRunner(
                get_profile("ALQAC"), config, MockLLMClient(), WhitespaceTokenCounter(),
            ).transform([source])
            self.assertFalse(stale_report.exists())

    def test_realtime_workers_process_sources_concurrently_and_preserve_order(self):
        class ConcurrentClient:
            model = "concurrent"
            last_usage = {}

            def __init__(self):
                self.active = 0
                self.max_active = 0
                self.lock = threading.Lock()

            def complete(self, *, system_prompt, user_input, schema):
                import json
                request = json.loads(user_input)
                text = request["source"]["text"]
                with self.lock:
                    self.active += 1
                    self.max_active = max(self.max_active, self.active)
                time.sleep(0.03)
                with self.lock:
                    self.active -= 1
                return {"source_id": request["source"]["source_id"], "units": [{
                    "text": text, "context": "", "context_evidence": [],
                    "evidence": [{"field": "text", "start": 0, "end": len(text)}], "anchors": [],
                }]}

        sources = [SourceDocument("ALQAC", f"d{i}", f"fact {i}") for i in range(6)]
        client = ConcurrentClient()
        config = TransformationConfig(dataset="ALQAC", model="concurrent", workers=4, retry_base_seconds=0)
        result = TransformationRunner(get_profile("ALQAC"), config, client, WhitespaceTokenCounter()).transform(sources)
        self.assertGreaterEqual(client.max_active, 2)
        self.assertEqual([unit.parent_doc_id for unit in result.extractions], [source.parent_doc_id for source in sources])

    def test_batch_mode_maps_custom_ids_and_retries_invalid_output(self):
        class BatchClient:
            model = "batch-mock"

            def __init__(self):
                self.calls = 0
                self.state_paths = []

            def run_batch(self, requests, *, state_path, poll_seconds):
                import json
                self.calls += 1
                self.state_paths.append(str(state_path))
                results = {}
                # Reverse iteration verifies that the runner does not rely on
                # Batch API output order.
                for request in reversed(requests):
                    user = json.loads(request["body"]["input"][1]["content"])
                    text = user["source"]["text"]
                    end = len(text) + 1 if self.calls == 1 else len(text)
                    payload = {"source_id": user["source"]["source_id"], "units": [{
                        "text": text, "context": "", "context_evidence": [],
                        "evidence": [{"field": "text", "start": 0, "end": end}], "anchors": [],
                    }]}
                    results[request["custom_id"]] = {
                        "custom_id": request["custom_id"], "error": None,
                        "response": {"status_code": 200, "body": {
                            "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(payload)}]}],
                            "usage": {"input_tokens": 4, "output_tokens": 3, "total_tokens": 7},
                        }},
                    }
                return results

        source = SourceDocument("ALQAC", "d1", "Không quá 10 triệu đồng.")
        client = BatchClient()
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="batch-mock", llm_mode="batch",
                max_validation_retries=1, cache_dir=str(Path(directory) / "cache"),
                batch_state_path=str(Path(directory) / "batches.json"), batch_poll_seconds=0,
            )
            result = TransformationRunner(get_profile("ALQAC"), config, client, WhitespaceTokenCounter()).transform([source])
            self.assertEqual(client.calls, 2)
            self.assertEqual(result.usage["requests"], 2)
            self.assertEqual(result.usage["retries"], 1)
            self.assertEqual(result.usage["total_tokens"], 14)
            self.assertEqual(client.state_paths, [str(Path(directory) / "batches.json")] * 2)
            self.assertEqual(len(list((Path(directory) / "cache" / "rejected").glob("*.json"))), 1)

    def test_batch_workers_submit_disjoint_shards_concurrently(self):
        class ConcurrentBatchClient:
            model = "batch-mock"

            def __init__(self):
                self.active = 0
                self.max_active = 0
                self.calls = []
                self.lock = threading.Lock()

            def run_batch(self, requests, *, state_path, poll_seconds):
                import json
                custom_ids = [request["custom_id"] for request in requests]
                with self.lock:
                    self.calls.append(custom_ids)
                    self.active += 1
                    self.max_active = max(self.max_active, self.active)
                time.sleep(0.03)
                results = {}
                for request in requests:
                    user = json.loads(request["body"]["input"][1]["content"])
                    text = user["source"]["text"]
                    payload = {"source_id": user["source"]["source_id"], "units": [{
                        "text": text, "context": "", "context_evidence": [],
                        "evidence": [{"field": "text", "start": 0, "end": len(text)}],
                        "anchors": [],
                    }]}
                    results[request["custom_id"]] = {
                        "custom_id": request["custom_id"], "error": None,
                        "response": {"status_code": 200, "body": {
                            "output": [{"type": "message", "content": [
                                {"type": "output_text", "text": json.dumps(payload)},
                            ]}],
                        }},
                    }
                with self.lock:
                    self.active -= 1
                return results

        sources = [SourceDocument("ALQAC", f"d{i}", f"fact {i}") for i in range(8)]
        client = ConcurrentBatchClient()
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="batch-mock", llm_mode="batch", workers=4,
                cache_dir=str(Path(directory) / "cache"),
                batch_state_path=str(Path(directory) / "batches.json"), batch_poll_seconds=0,
            )
            result = TransformationRunner(
                get_profile("ALQAC"), config, client, WhitespaceTokenCounter(),
            ).transform(sources)

        submitted = [custom_id for call in client.calls for custom_id in call]
        self.assertEqual(len(client.calls), 4)
        self.assertGreaterEqual(client.max_active, 2)
        self.assertEqual(len(submitted), 8)
        self.assertEqual(len(set(submitted)), 8)
        self.assertEqual(
            [unit.parent_doc_id for unit in result.extractions],
            [source.parent_doc_id for source in sources],
        )

    def test_batch_resume_rebuilds_correction_round_and_reuses_saved_unsharded_batch(self):
        class InterruptedClient:
            model = "batch-mock"

            def __init__(self):
                self.calls = 0

            def run_batch(self, requests, *, state_path, poll_seconds):
                import json
                self.calls += 1
                if self.calls == 2:
                    raise RuntimeError("simulated terminal interruption")
                results = {}
                for request in requests:
                    user = json.loads(request["body"]["input"][1]["content"])
                    text = user["source"]["text"]
                    invalid = {"source_id": user["source"]["source_id"], "units": [{
                        "text": text, "context": "", "context_evidence": [],
                        "evidence": [{"field": "text", "start": 0, "end": len(text) + 1}],
                        "anchors": [],
                    }]}
                    results[request["custom_id"]] = {
                        "custom_id": request["custom_id"], "error": None,
                        "response": {"status_code": 200, "body": {
                            "output": [{"type": "message", "content": [
                                {"type": "output_text", "text": json.dumps(invalid)},
                            ]}],
                        }},
                    }
                return results

        class ResumedClient:
            model = "batch-mock"

            def __init__(self):
                self.checked = []
                self.calls = []

            def has_saved_batch(self, requests, *, state_path):
                self.checked.append(requests)
                return True

            def run_batch(self, requests, *, state_path, poll_seconds):
                import json
                self.calls.append(requests)
                results = {}
                for request in requests:
                    user = json.loads(request["body"]["input"][1]["content"])
                    self.assert_correction(user)
                    text = user["source"]["text"]
                    valid = {"source_id": user["source"]["source_id"], "units": [{
                        "text": text, "context": "", "context_evidence": [],
                        "evidence": [{"field": "text", "start": 0, "end": len(text)}],
                        "anchors": [],
                    }]}
                    results[request["custom_id"]] = {
                        "custom_id": request["custom_id"], "error": None,
                        "response": {"status_code": 200, "body": {
                            "output": [{"type": "message", "content": [
                                {"type": "output_text", "text": json.dumps(valid)},
                            ]}],
                        }},
                    }
                return results

            @staticmethod
            def assert_correction(user):
                if "correction" not in user:
                    raise AssertionError("resume did not rebuild the correction request")

        sources = [SourceDocument("ALQAC", f"d{i}", f"fact {i}") for i in range(4)]
        with tempfile.TemporaryDirectory() as directory:
            interrupted_config = TransformationConfig(
                dataset="ALQAC", model="batch-mock", llm_mode="batch", workers=1,
                max_validation_retries=1, cache_dir=str(Path(directory) / "cache"),
                batch_state_path=str(Path(directory) / "batches.json"), batch_poll_seconds=0,
            )
            with self.assertRaisesRegex(RuntimeError, "simulated terminal interruption"):
                TransformationRunner(
                    get_profile("ALQAC"), interrupted_config, InterruptedClient(), WhitespaceTokenCounter(),
                ).transform(sources)

            resumed_config = TransformationConfig(
                dataset="ALQAC", model="batch-mock", llm_mode="batch", workers=4,
                max_validation_retries=1, cache_dir=str(Path(directory) / "cache"),
                batch_state_path=str(Path(directory) / "batches.json"), batch_poll_seconds=0,
            )
            resumed = ResumedClient()
            result = TransformationRunner(
                get_profile("ALQAC"), resumed_config, resumed, WhitespaceTokenCounter(),
            ).transform(sources)

        self.assertEqual(len(resumed.checked), 1)
        self.assertEqual(len(resumed.calls), 1)
        self.assertEqual(len(resumed.calls[0]), 4)
        self.assertTrue(all("-v1-" in request["custom_id"] for request in resumed.calls[0]))
        self.assertEqual(len(result.extractions), 4)

    def test_openai_batch_adapter_persists_and_resumes_batch_id(self):
        from types import SimpleNamespace

        output = {"custom_id": "request-1", "response": {"status_code": 200, "body": {}}, "error": None}

        class Files:
            def __init__(self):
                self.creates = 0

            def create(self, *, file, purpose):
                self.creates += 1
                self.uploaded = file.read()
                self.purpose = purpose
                return SimpleNamespace(id="file-1")

            def content(self, file_id):
                self.content_id = file_id
                return SimpleNamespace(text=__import__("json").dumps(output) + "\n")

        class Batches:
            def __init__(self):
                self.creates = 0
                self.retrieves = 0

            def create(self, **kwargs):
                self.creates += 1
                return SimpleNamespace(id="batch-1", status="validating")

            def retrieve(self, batch_id):
                self.retrieves += 1
                counts = SimpleNamespace(completed=1, failed=0, total=1)
                return SimpleNamespace(id=batch_id, status="completed", request_counts=counts, output_file_id="output-1")

        adapter = OpenAIBatchJSONClient.__new__(OpenAIBatchJSONClient)
        adapter.model = "batch-mock"
        adapter.settings = {}
        adapter.client = SimpleNamespace(files=Files(), batches=Batches())
        requests = [{"custom_id": "request-1", "method": "POST", "url": "/v1/responses", "body": {"model": "batch-mock"}}]
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "batch-state.json"
            first = adapter.run_batch(requests, state_path=state, poll_seconds=0)
            second = adapter.run_batch(requests, state_path=state, poll_seconds=0)
            persisted = __import__("json").loads(state.read_text(encoding="utf-8"))
        self.assertIn("request-1", first)
        self.assertEqual(first, second)
        self.assertEqual(adapter.client.files.creates, 1)
        self.assertEqual(adapter.client.batches.creates, 1)
        self.assertEqual(next(iter(persisted["batches"].values()))["batch_id"], "batch-1")

    def test_parent_pooling_preserves_negative_scores(self):
        source = SourceDocument("ALQAC", "d1", "one")
        ref = SourceReference("d1", "text", 0, 3, text_hash("one"), source.source_hash)
        records = [
            IndexRecord("r1", "d1", "extraction", "one", "one", (ref,), "u1", source.source_hash),
            IndexRecord("r2", "d1", "extraction", "one two", "one two", (ref,), "u2", source.source_hash),
        ]
        parents, pooled, positions = max_pool_parent_scores(np.array([[-0.8, -0.2]]), records)
        self.assertEqual(parents, ["d1"])
        self.assertEqual(pooled[0, 0], -0.2)
        self.assertEqual(positions["d1"], [0, 1])

    def test_two_branches_return_parent_and_source_evidence(self):
        source = SourceDocument("ALQAC", "d1", "source evidence")
        ref = SourceReference("d1", "text", 0, len(source.text), text_hash(source.text), source.source_hash)
        extraction_record = IndexRecord("e", "d1", "extraction", "fact", "fact", (ref,), "u", source.source_hash)
        anchor_record = IndexRecord("a", "d1", "anchor", "question", "question", (ref,), "u", source.source_hash)
        extraction = TransformationIndex((extraction_record,), np.array([[1.0, 0.0]]), {"d1": source}, {})
        anchors = TransformationIndex((anchor_record,), np.array([[1.0, 0.0]]), {"d1": source}, {})
        results = retrieve_transformation(extraction, anchors, np.array([[1.0, 0.0]]), candidate_k=1)
        self.assertEqual(results[0][0].parent_doc_id, "d1")
        self.assertEqual(results[0][0].evidence[0][1], "source evidence")
        self.assertEqual(set(results[0][0].channels), {"anchor", "extraction"})

    def test_qrels_and_parent_ids_are_frozen(self):
        dataset = RetrievalDataset(["q"], ["body"], [[0]], ["native-qid"], ["native-context"])
        sources = sources_from_retrieval_dataset(dataset, dataset_name="VixSTORY")
        self.assertEqual(sources[0].parent_doc_id, "native-context")
        assert_qrels_unchanged(dataset, dataset)

    def test_llm_context_windows_are_not_embedding_chunks_and_offsets_resolve(self):
        class WindowClient:
            model = "window-mock"

            def complete(self, *, system_prompt, user_input, schema):
                import json
                request = json.loads(user_input)
                text = request["source"]["text"]
                return {"source_id": "d1", "units": [{
                    "text": text, "context": "", "context_evidence": [],
                    "evidence": [{"field": "text", "start": 0, "end": len(text)}],
                    "anchors": [],
                }]}

        source = SourceDocument("ALQAC", "d1", "one two three four five six seven eight")
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="window-mock", llm_context_limit=5,
                llm_prompt_overhead_tokens=1, checkpoint_path=str(Path(directory) / "c.sqlite"),
                cache_dir=str(Path(directory) / "cache"), retry_base_seconds=0,
            )
            result = TransformationRunner(get_profile("ALQAC"), config, WindowClient(), WhitespaceTokenCounter()).transform([source])
        self.assertGreater(len(result.extractions), 1)
        self.assertEqual(" ".join(unit.text for unit in result.extractions).split(), source.text.split())
        for unit in result.extractions:
            for ref in unit.source_refs:
                ref.validate(source)

    def test_retry_is_bounded_and_usage_is_recorded(self):
        class FlakyClient:
            model = "flaky"

            def __init__(self):
                self.calls = 0
                self.last_usage = {"input_tokens": 4, "output_tokens": 3, "total_tokens": 7}

            def complete(self, *, system_prompt, user_input, schema):
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("temporary")
                import json
                request = json.loads(user_input)
                text = request["source"]["text"]
                return {"source_id": "d1", "units": [{"text": text, "context": "", "context_evidence": [], "evidence": [{"field": "text", "start": 0, "end": len(text)}], "anchors": []}]}

        client = FlakyClient()
        config = TransformationConfig(dataset="ALQAC", model="flaky", max_retries=1, retry_base_seconds=0)
        result = TransformationRunner(get_profile("ALQAC"), config, client, WhitespaceTokenCounter()).transform([SourceDocument("ALQAC", "d1", "fact")])
        self.assertEqual(client.calls, 2)
        self.assertEqual(result.usage["retries"], 1)
        self.assertEqual(result.usage["total_tokens"], 7)

    def test_validation_failure_gets_one_bounded_correction_before_cache(self):
        class CorrectingClient:
            model = "correcting"

            def __init__(self):
                self.calls = 0

            def complete(self, *, system_prompt, user_input, schema):
                import json
                self.calls += 1
                request = json.loads(user_input)
                text = request["source"]["text"]
                if self.calls == 1:
                    self.assert_correction_absent = "correction" not in request
                    end = len(text) + 1
                else:
                    self.assert_correction_present = "correction" in request
                    end = len(text)
                return {"source_id": "d1", "units": [{"text": text, "context": "", "context_evidence": [],
                        "evidence": [{"field": "text", "start": 0, "end": end}], "anchors": []}]}

        source = SourceDocument("ALQAC", "d1", "Không quá 10 triệu đồng.")
        client = CorrectingClient()
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(dataset="ALQAC", model="correcting", max_retries=0,
                                          max_validation_retries=1, retry_base_seconds=0,
                                          cache_dir=str(Path(directory) / "cache"))
            result = TransformationRunner(get_profile("ALQAC"), config, client, WhitespaceTokenCounter()).transform([source])
            rejected = list((Path(directory) / "cache" / "rejected").glob("*.json"))
            self.assertEqual(len(rejected), 1)
            self.assertFalse(__import__("json").loads(rejected[0].read_text(encoding="utf-8"))["cacheable"])
        self.assertEqual(client.calls, 2)
        self.assertTrue(client.assert_correction_absent)
        self.assertTrue(client.assert_correction_present)
        self.assertEqual(result.usage["requests"], 2)

    def test_valid_offsets_do_not_allow_changed_numbers_units_or_negation(self):
        source = SourceDocument("ALQAC", "d1", "Không phạt quá 10 triệu đồng.")
        payload = {"source_id": "d1", "units": [{
            "text": "Mức phạt không được vượt quá 10 triệu đồng.",
            "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        units, _ = canonicalize_payload(payload, source, get_profile("ALQAC"))
        self.assertEqual(len(units), 1)

        for changed in ("Mức phạt không được vượt quá 90 triệu đồng.",
                        "Mức phạt được vượt quá 10 triệu đồng.",
                        "Mức phạt không được vượt quá 10 tỷ đồng."):
            payload["units"][0]["text"] = changed
            with self.assertRaises(ValueError):
                canonicalize_payload(payload, source, get_profile("ALQAC"))

    def test_ambiguous_vietnamese_unit_words_are_not_measurements(self):
        source = SourceDocument("ALQAC", "d1", "Hội đồng xem xét và ra quyết định trong năm nay.")
        payload = {"source_id": "d1", "units": [{
            "text": "Trong năm nay, Hội đồng xem xét, đồng thời Hội đồng ra quyết định.",
            "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        units, _ = canonicalize_payload(payload, source, get_profile("ALQAC"))
        self.assertEqual(len(units), 1)

    def test_obligation_synonyms_do_not_trigger_ambiguous_lexical_failure(self):
        source = SourceDocument("ALQAC", "d1", "Cơ quan có trách nhiệm gửi báo cáo.")
        payload = {"source_id": "d1", "units": [{
            "text": "Cơ quan phải gửi báo cáo.", "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        canonicalize_payload(payload, source, get_profile("ALQAC"))

        plain = SourceDocument("ALQAC", "d2", "Cơ quan gửi báo cáo.")
        payload["source_id"] = "d2"
        payload["units"][0]["evidence"][0]["end"] = len(plain.text)
        with self.assertRaises(ValueError):
            canonicalize_payload(payload, plain, get_profile("ALQAC"))

    def test_repeated_existing_numbers_are_not_treated_as_new_facts(self):
        source = SourceDocument("ALQAC", "d1", "Khoản 1 sửa Điều 2.")
        payload = {"source_id": "d1", "units": [{
            "text": "Khoản 1 được sửa và Điều 2 được sửa; áp dụng Khoản 1 của Điều 2.",
            "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        canonicalize_payload(payload, source, get_profile("ALQAC"))

    def test_equivalent_maximum_wording_is_accepted(self):
        source = SourceDocument("ALQAC", "d1", "Tổng mức không vượt quá dự toán.")
        payload = {"source_id": "d1", "units": [{
            "text": "Tổng mức không vượt dự toán.", "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        canonicalize_payload(payload, source, get_profile("ALQAC"))

    def test_batch_revalidates_quarantine_before_spending_another_request(self):
        class NoCallBatchClient:
            model = "batch-mock"

            def run_batch(self, requests, *, state_path, poll_seconds):
                raise AssertionError("a locally recoverable rejection was sent to the API")

        source = SourceDocument("ALQAC", "d1", "Hội đồng xem xét và ra quyết định trong năm nay.")
        recovered = {"source_id": "d1", "units": [{
            "text": "Trong năm nay, Hội đồng xem xét, đồng thời Hội đồng ra quyết định.",
            "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="batch-mock", llm_mode="batch", workers=4,
                max_validation_retries=2, cache_dir=str(Path(directory) / "cache"),
                batch_state_path=str(Path(directory) / "batches.json"), batch_poll_seconds=0,
            )
            runner = TransformationRunner(
                get_profile("ALQAC"), config, NoCallBatchClient(), WhitespaceTokenCounter(),
            )
            key = runner._cache_key(source, 0)
            rejected_dir = Path(directory) / "cache" / "rejected"
            rejected_dir.mkdir(parents=True)
            rejected_value = __import__("json").dumps({
                "cacheable": False,
                "validation_error": "old ambiguous unit false positive",
                "response": recovered,
            })
            for attempt in (1, 2):
                (rejected_dir / f"{key}-attempt-{attempt}.json").write_text(
                    rejected_value, encoding="utf-8",
                )
            result = runner.transform([source])

        self.assertEqual(result.usage["requests"], 0)
        self.assertEqual(result.usage["cache_hits"], 1)
        self.assertEqual(len(result.extractions), 1)

    def test_realtime_revalidates_quarantine_before_spending_another_request(self):
        class NoCallClient:
            model = "realtime-mock"
            last_usage = {}

            def complete(self, *, system_prompt, user_input, schema):
                raise AssertionError("a locally recoverable rejection was sent to the API")

        source = SourceDocument("ALQAC", "d1", "Khoản 1 sửa Điều 2.")
        recovered = {"source_id": "d1", "units": [{
            "text": "Khoản 1 được sửa và Điều 2 được sửa; áp dụng Khoản 1 của Điều 2.",
            "context": "", "context_evidence": [],
            "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": [],
        }]}
        with tempfile.TemporaryDirectory() as directory:
            config = TransformationConfig(
                dataset="ALQAC", model="realtime-mock", workers=4,
                max_validation_retries=2, cache_dir=str(Path(directory) / "cache"),
            )
            runner = TransformationRunner(
                get_profile("ALQAC"), config, NoCallClient(), WhitespaceTokenCounter(),
            )
            key = runner._cache_key(source, 0)
            rejected_dir = Path(directory) / "cache" / "rejected"
            rejected_dir.mkdir(parents=True)
            rejected_value = __import__("json").dumps({
                "cacheable": False,
                "validation_error": "old repeated-number false positive",
                "response": recovered,
            })
            for attempt in (1, 2, 3):
                (rejected_dir / f"{key}-attempt-{attempt}.json").write_text(
                    rejected_value, encoding="utf-8",
                )
            result = runner.transform([source])

        self.assertEqual(result.usage["requests"], 0)
        self.assertEqual(result.usage["cache_hits"], 1)
        self.assertEqual(len(result.extractions), 1)

    def test_validation_rejects_changed_facts_and_invalid_offsets(self):
        source = SourceDocument("ALQAC", "d1", "Không phạt quá 10 triệu đồng.")
        valid = {"source_id": "d1", "units": [{"text": source.text, "context": "", "context_evidence": [],
                 "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": []}]}
        canonicalize_payload(valid, source, get_profile("ALQAC"))
        changed = {"source_id": "d1", "units": [{"text": "Phạt quá 90 triệu đồng.", "context": "", "context_evidence": [],
                   "evidence": [{"field": "text", "start": 0, "end": len(source.text)}], "anchors": []}]}
        with self.assertRaises(ValueError):
            canonicalize_payload(changed, source, get_profile("ALQAC"))
        for bad in (
            {"source_id": "d1", "units": [{"text": source.text, "context": "", "context_evidence": [], "evidence": [{"field": "text", "start": 0, "end": len(source.text) + 1}], "anchors": []}]},
            {"source_id": "d1", "units": [{"text": source.text, "context": "", "context_evidence": [], "evidence": [{"field": "text", "start": 0, "end": len(source.text), "quote": "sai"}], "anchors": []}]},
        ):
            with self.assertRaises(ValueError):
                canonicalize_payload(bad, source, get_profile("ALQAC"))

    def test_whitespace_recovery_is_unique_and_never_fuzzy(self):
        source = SourceDocument("ALQAC", "d1", "Điều kiện\náp dụng")
        recovered = _find_whitespace_tolerant_quote(source, "Điều kiện  áp dụng")
        self.assertIsNotNone(recovered)
        self.assertEqual(source.text[recovered.start_char:recovered.end_char], source.text)
        self.assertIsNone(_find_whitespace_tolerant_quote(source, "Điều kiện 90 áp dụng"))

    def test_evidence_span_catalog_offsets_are_exact_raw_slices(self):
        text = "Khoản 1. Không quá 10 triệu đồng; nếu vi phạm thì bị xử lý.\nKhoản 2. Kết thúc."
        spans = evidence_span_catalog(text)
        self.assertGreater(len(spans), 2)
        for span in spans:
            self.assertEqual(text[span["start"]:span["end"]], span["text"])

    def test_parent_result_does_not_leak_unmatched_sibling_evidence(self):
        source = SourceDocument("ALQAC", "d1", "alpha beta")
        alpha = SourceReference("d1", "text", 0, 5, text_hash("alpha"), source.source_hash)
        beta = SourceReference("d1", "text", 6, 10, text_hash("beta"), source.source_hash)
        records = (
            IndexRecord("alpha", "d1", "extraction", "alpha", "alpha", (alpha,), "a", source.source_hash),
            IndexRecord("beta", "d1", "extraction", "beta", "beta", (beta,), "b", source.source_hash),
        )
        index = TransformationIndex(records, np.array([[1.0, 0.0], [0.0, 1.0]]), {"d1": source}, {})
        result = retrieve_transformation(index, None, np.array([[1.0, 0.0]]), candidate_k=1)[0][0]
        self.assertEqual([text for _, text in result.evidence], ["alpha"])

    def test_transform_cli_first_run_allows_checkpoint_without_force(self):
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.csv"
            source.write_text("doc_id,context\ndoc-1,alpha beta\n", encoding="utf-8")
            output = root / "artifact"
            # Explicitly recreate the historical failure mode: operational
            # checkpoint beside output must not make the first writer reject it.
            argv = ["viet-rag", "transform", "--dataset", "ALQAC", "--source", str(source),
                    "--llm-backend", "mock", "--output-dir", str(output),
                    "--checkpoint", str(output / "checkpoint.sqlite")]
            with patch("sys.argv", argv):
                self.assertEqual(main(), 0)
            self.assertTrue((output / "manifest.json").exists())

    def test_transform_index_replaces_serialization_prefix_with_model_contract(self):
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.csv"
            source.write_text("doc_id,context\ndoc-1,alpha beta\n", encoding="utf-8")
            transform_dir = root / "transform"
            with patch("sys.argv", [
                "viet-rag", "transform", "--dataset", "ALQAC", "--source", str(source),
                "--llm-backend", "mock", "--arm", "extraction",
                "--embedding-prefix", "passage: ", "--output-dir", str(transform_dir),
            ]):
                self.assertEqual(main(), 0)

            captured = []

            def mock_embedding(texts, *, dimension):
                captured.extend(texts)
                return np.ones((len(texts), dimension))

            with patch("vietraglab.commands.transformation.encode_mock", side_effect=mock_embedding), patch("sys.argv", [
                "viet-rag", "transform-index", "--run-dir", str(transform_dir),
                "--arm", "extraction", "--dense-backend", "mock",
                "--output-dir", str(root / "index"),
            ]):
                self.assertEqual(main(), 0)
            self.assertTrue(captured)
            self.assertTrue(all(not text.startswith("passage: ") for text in captured))

    def test_transform_eval_exports_rerank_artifact(self):
        from vietraglab.artifacts import load_artifact
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.csv"
            dataset.write_text(
                "qid,doc_id,question,context\nq1,d1,alpha,alpha\nq2,d2,beta,beta\n",
                encoding="utf-8",
            )
            sources = {
                "d1": SourceDocument("ALQAC", "d1", "alpha"),
                "d2": SourceDocument("ALQAC", "d2", "beta"),
            }
            records = []
            for ordinal, (doc_id, text) in enumerate((("d1", "alpha"), ("d2", "beta"))):
                source = sources[doc_id]
                ref = SourceReference(doc_id, "text", 0, len(text), text_hash(text), source.source_hash)
                records.append(IndexRecord(
                    f"r{ordinal}", doc_id, "extraction", text, text, (ref,), text, source.source_hash,
                ))
            index_dir = root / "index"
            save_transformation_index(TransformationIndex(
                tuple(records), encode_mock(["alpha", "beta"], dimension=32), sources,
                {"model_name": "mock", "dense_backend": "mock", "dimension": 32, "query_prefix": ""},
            ), index_dir)
            run_dir = root / "run"
            argv = [
                "viet-rag", "transform-eval", "--dataset", "ALQAC", "--csv", str(dataset),
                "--extraction-index", str(index_dir), "--dense-backend", "mock",
                "--candidate-k", "2", "--ks", "1,2", "--run-dir", str(run_dir),
            ]
            with patch("sys.argv", argv):
                self.assertEqual(main(), 0)
            artifact = load_artifact(str(run_dir / "artifact.json.gz"))
            self.assertEqual(artifact.qids, ["q1", "q2"])
            self.assertEqual(artifact.doc_ids, ["d1", "d2"])
            self.assertEqual(len(artifact.rankings[0]), 2)
            self.assertTrue((run_dir / "metrics.json").exists())

    def test_transform_eval_reuses_query_formula_for_retrieval_and_artifact(self):
        from vietraglab.artifacts import load_artifact
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset_path = root / "dataset.csv"
            dataset_path.write_text(
                "qid,doc_id,question,context\nq1,d1,hoc phi bn,học phí bao nhiêu\n",
                encoding="utf-8",
            )
            dataset = load_dataset(str(dataset_path))
            rewrite_path = root / "query_reformulations.json"
            rewrite = reformulate_queries(
                dataset.questions, dataset.qids,
                lambda query: {"vietnamese_query": "Học phí là bao nhiêu?"},
                model="test-model", dataset_identity=dataset_fingerprints(dataset),
            )
            rewrite_path.write_text(json.dumps(rewrite), encoding="utf-8")

            source = SourceDocument("ALQAC", "d1", "học phí bao nhiêu")
            ref = SourceReference(
                "d1", "text", 0, len(source.text), text_hash(source.text), source.source_hash,
            )
            record = IndexRecord(
                "r1", "d1", "extraction", source.text, source.text,
                (ref,), source.text, source.source_hash,
            )
            index_dir = root / "index"
            save_transformation_index(TransformationIndex(
                (record,), encode_mock([source.text], dimension=2), {"d1": source},
                {"model_name": "mock", "dense_backend": "mock", "dimension": 2, "query_prefix": ""},
            ), index_dir)
            run_dir = root / "run"
            argv = [
                "viet-rag", "transform-eval", "--dataset", "ALQAC", "--csv", str(dataset_path),
                "--extraction-index", str(index_dir), "--query-mode", "reformulated",
                "--reformulated-queries-file", str(rewrite_path), "--run-dir", str(run_dir),
            ]

            with patch("vietraglab.commands.transformed_eval.encode_mock", wraps=encode_mock) as encoder, \
                 patch("sys.argv", argv):
                self.assertEqual(main(), 0)
            self.assertEqual(encoder.call_args.args[0], ["Học phí là bao nhiêu?"])
            artifact = load_artifact(str(run_dir / "artifact.json.gz"))
            self.assertEqual(artifact.questions, ["Học phí là bao nhiêu?"])
            self.assertEqual(artifact.original_questions, ["hoc phi bn"])
            self.assertEqual(artifact.dense_questions, artifact.questions)
            self.assertEqual(artifact.metadata["query_mode"], "reformulated")

    def test_transform_eval_fuses_two_model_spaces_after_parent_pooling(self):
        from vietraglab.artifacts import load_artifact
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.csv"
            dataset.write_text(
                "qid,doc_id,question,context\nq1,d1,alpha,alpha\nq2,d2,beta,beta\n",
                encoding="utf-8",
            )
            canonical_sources = {
                "d1": SourceDocument("ALQAC", "d1", "alpha"),
                "d2": SourceDocument("ALQAC", "d2", "beta"),
            }

            def save_pair(name, dimension, source_order):
                sources = {doc_id: canonical_sources[doc_id] for doc_id in source_order}
                vectors = {
                    "d1": np.array([1.0, 0.0] + [0.0] * (dimension - 2)),
                    "d2": np.array([0.0, 1.0] + [0.0] * (dimension - 2)),
                }
                metadata = {
                    "model_name": name, "dense_backend": "mock", "dimension": dimension,
                    "query_prefix": "", "source_fingerprint": "source-v1",
                    "transform_fingerprint": "transform-v1", "serialization_version": "v2",
                    "normalization": "none",
                }
                paths = []
                for arm in ("extraction", "anchor"):
                    records = []
                    embeddings = []
                    for ordinal, doc_id in enumerate(source_order):
                        source = sources[doc_id]
                        ref = SourceReference(
                            doc_id, "text", 0, len(source.text), text_hash(source.text), source.source_hash,
                        )
                        records.append(IndexRecord(
                            f"{name}-{arm}-{ordinal}", doc_id, arm, source.text, source.text,
                            (ref,), source.text, source.source_hash,
                        ))
                        embeddings.append(vectors[doc_id])
                    path = root / f"{name}-{arm}"
                    save_transformation_index(TransformationIndex(
                        tuple(records), np.asarray(embeddings), sources, metadata,
                    ), path)
                    paths.append(path)
                return paths

            first_extraction, first_anchor = save_pair("model-a", 2, ("d1", "d2"))
            second_extraction, second_anchor = save_pair("model-b", 3, ("d2", "d1"))
            run_dir = root / "multi-run"
            argv = [
                "viet-rag", "transform-eval", "--dataset", "ALQAC", "--csv", str(dataset),
                "--extraction-index", str(first_extraction), "--anchor-index", str(first_anchor),
                "--dense-weight", "0.5", "--extraction-index", str(second_extraction),
                "--anchor-index", str(second_anchor), "--dense-weight", "0.5",
                "--candidate-k", "2", "--ks", "1,2", "--run-dir", str(run_dir),
            ]

            def mock_queries(texts, *, dimension):
                self.assertEqual(list(texts), ["alpha", "beta"])
                return np.asarray([
                    [1.0, 0.0] + [0.0] * (dimension - 2),
                    [0.0, 1.0] + [0.0] * (dimension - 2),
                ])

            with patch("vietraglab.commands.transformed_eval.encode_mock", side_effect=mock_queries), patch("sys.argv", argv):
                self.assertEqual(main(), 0)

            artifact = load_artifact(str(run_dir / "artifact.json.gz"))
            self.assertEqual(artifact.rankings, [[0, 1], [1, 0]])
            self.assertEqual(artifact.metadata["method"], "transformed-multi-dense")
            self.assertEqual(len(artifact.metadata["dense_branches"]), 2)

    def test_transform_eval_mixed_falls_back_to_raw_for_untransformed_docs(self):
        from vietraglab.artifacts import load_artifact
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.csv"
            dataset.write_text(
                "qid,doc_id,question,context\nq1,d1,alpha,alpha\nq2,d2,beta,beta\n",
                encoding="utf-8",
            )
            full_sources = {
                "d1": SourceDocument("ALQAC", "d1", "alpha"),
                "d2": SourceDocument("ALQAC", "d2", "beta"),
            }

            def save_branch(model, arm, source_ids):
                sources = {doc_id: full_sources[doc_id] for doc_id in source_ids}
                records = []
                embeddings = []
                for ordinal, doc_id in enumerate(source_ids):
                    source = sources[doc_id]
                    ref = SourceReference(
                        doc_id, "text", 0, len(source.text), text_hash(source.text), source.source_hash,
                    )
                    records.append(IndexRecord(
                        f"{model}-{arm}-{ordinal}", doc_id, arm, source.text, source.text,
                        (ref,), source.text, source.source_hash,
                    ))
                    embeddings.append([1.0, 0.0] if doc_id == "d1" else [0.0, 1.0])
                path = root / f"{model}-{arm}"
                save_transformation_index(TransformationIndex(
                    tuple(records), np.asarray(embeddings), sources,
                    {
                        "model_name": model, "dense_backend": "mock", "dimension": 2,
                        "query_prefix": "",
                        "source_fingerprint": "source-full" if arm == "raw" else "source-partial",
                        "transform_fingerprint": "transform-full" if arm == "raw" else "transform-partial",
                        "serialization_version": "v2", "normalization": "none",
                    },
                ), path)
                return path

            paths = {}
            for model in ("model-a", "model-b"):
                paths[(model, "raw")] = save_branch(model, "raw", ("d1", "d2"))
                paths[(model, "extraction")] = save_branch(model, "extraction", ("d1",))
                paths[(model, "anchors")] = save_branch(model, "anchors", ("d1",))
            run_dir = root / "mixed-run"
            argv = ["viet-rag", "transform-eval", "--dataset", "ALQAC", "--csv", str(dataset)]
            for model in ("model-a", "model-b"):
                argv.extend([
                    "--raw-index", str(paths[(model, "raw")]),
                    "--extraction-index", str(paths[(model, "extraction")]),
                    "--anchor-index", str(paths[(model, "anchors")]),
                    "--dense-weight", "0.5",
                ])
            argv.extend(["--candidate-k", "2", "--ks", "1,2", "--run-dir", str(run_dir)])

            def mock_queries(texts, *, dimension):
                self.assertEqual(dimension, 2)
                return np.asarray([[1.0, 0.0], [0.0, 1.0]])

            with patch("vietraglab.commands.transformed_eval.encode_mock", side_effect=mock_queries), patch("sys.argv", argv):
                self.assertEqual(main(), 0)

            artifact = load_artifact(str(run_dir / "artifact.json.gz"))
            self.assertEqual(artifact.rankings, [[0, 1], [1, 0]])
            self.assertEqual(artifact.metadata["method"], "transformed-mixed-multi-dense")
            self.assertEqual(artifact.metadata["dense_branches"][0]["representation_weights"], {
                "raw": 0.4, "extraction": 0.3, "anchors": 0.3,
            })

            fallback_run = root / "fallback-run"
            fallback_argv = [
                *argv[:-6], "--raw-fallback-only",
                "--candidate-k", "2", "--ks", "1,2", "--run-dir", str(fallback_run),
            ]
            with patch("vietraglab.commands.transformed_eval.encode_mock", side_effect=mock_queries), \
                 patch("sys.argv", fallback_argv):
                self.assertEqual(main(), 0)
            fallback = load_artifact(str(fallback_run / "artifact.json.gz"))
            self.assertEqual(fallback.metadata["method"], "transformed-fallback-multi-dense")
            self.assertTrue(fallback.metadata["raw_fallback_only"])
            self.assertTrue(all(
                branch["representation_weights"] == {
                    "raw": 1.0, "extraction": 0.5, "anchors": 0.5,
                }
                for branch in fallback.metadata["dense_branches"]
            ))

    def test_transform_eval_partial_subset_requires_explicit_opt_in(self):
        from vietraglab.artifacts import load_artifact
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.csv"
            dataset.write_text(
                "qid,doc_id,question,context\nq1,d1,alpha,alpha\nq2,d2,beta,beta\n",
                encoding="utf-8",
            )
            source = SourceDocument("ALQAC", "d1", "alpha")
            ref = SourceReference(
                "d1", "text", 0, len(source.text), text_hash(source.text), source.source_hash,
            )
            paths = []
            for arm in ("extraction", "anchor"):
                record = IndexRecord(
                    f"partial-{arm}", "d1", arm, source.text, source.text,
                    (ref,), source.text, source.source_hash,
                )
                path = root / arm
                save_transformation_index(TransformationIndex(
                    (record,), np.asarray([[1.0, 0.0]]), {"d1": source},
                    {
                        "model_name": "partial-model", "dense_backend": "mock", "dimension": 2,
                        "query_prefix": "", "source_fingerprint": "partial-source",
                        "transform_fingerprint": "partial-transform",
                        "serialization_version": "v2", "normalization": "none",
                    },
                ), path)
                paths.append(path)

            base_argv = [
                "viet-rag", "transform-eval", "--dataset", "ALQAC", "--csv", str(dataset),
                "--extraction-index", str(paths[0]), "--anchor-index", str(paths[1]),
                "--bm25-alpha", "0.7", "--candidate-k", "1", "--ks", "1",
            ]
            with patch("sys.argv", base_argv):
                self.assertEqual(main(), 1)

            run_dir = root / "partial-run"
            argv = [
                *base_argv, "--allow-partial-transform", "--run-dir", str(run_dir),
            ]
            with patch("vietraglab.commands.transformed_eval.encode_mock", return_value=np.asarray([
                [1.0, 0.0], [0.0, 1.0],
            ])), patch("sys.argv", argv):
                self.assertEqual(main(), 0)

            artifact = load_artifact(str(run_dir / "artifact.json.gz"))
            self.assertEqual(artifact.metadata["indexed_num_documents"], 1)
            self.assertTrue(artifact.metadata["allow_partial_transform"])
            self.assertTrue(all(set(row) <= {0} for row in artifact.rankings))

    def test_transform_eval_fuses_single_model_with_bm25(self):
        from vietraglab.artifacts import load_artifact
        from vietraglab.cli import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.csv"
            dataset.write_text(
                "qid,doc_id,question,context\nq1,d1,orchid,orchid flower\nq2,d2,volcano,volcano lava\n",
                encoding="utf-8",
            )
            sources = {
                "d1": SourceDocument("ALQAC", "d1", "orchid flower"),
                "d2": SourceDocument("ALQAC", "d2", "volcano lava"),
            }
            paths = []
            for arm in ("extraction", "anchor"):
                records = []
                for ordinal, source in enumerate(sources.values()):
                    ref = SourceReference(
                        source.parent_doc_id, "text", 0, len(source.text),
                        text_hash(source.text), source.source_hash,
                    )
                    records.append(IndexRecord(
                        f"{arm}-{ordinal}", source.parent_doc_id, arm, source.text,
                        source.text, (ref,), source.text, source.source_hash,
                    ))
                path = root / arm
                save_transformation_index(TransformationIndex(
                    tuple(records), np.ones((2, 2)), sources,
                    {
                        "model_name": "mock", "dense_backend": "mock", "dimension": 2,
                        "query_prefix": "", "source_fingerprint": "source-v1",
                        "transform_fingerprint": "transform-v1", "serialization_version": "v2",
                        "normalization": "none",
                    },
                ), path)
                paths.append(path)

            run_dir = root / "jina-bm25"
            argv = [
                "viet-rag", "transform-eval", "--dataset", "ALQAC", "--csv", str(dataset),
                "--extraction-index", str(paths[0]), "--anchor-index", str(paths[1]),
                "--bm25-alpha", "0", "--candidate-k", "2", "--ks", "1,2",
                "--run-dir", str(run_dir),
            ]
            with patch("sys.argv", argv):
                self.assertEqual(main(), 0)

            artifact = load_artifact(str(run_dir / "artifact.json.gz"))
            self.assertEqual(artifact.rankings, [[0, 1], [1, 0]])
            self.assertEqual(artifact.metadata["method"], "transformed-hybrid")
            self.assertEqual(artifact.metadata["bm25_alpha"], 0.0)


if __name__ == "__main__":
    unittest.main()
