import csv
import hashlib
import itertools
import json
import os
import select
import signal
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import weakref
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import numpy as np

from vietraglab.artifacts import load_artifact
from vietraglab.data import RetrievalDataset, dataset_fingerprints, save_dataset
from vietraglab.evaluation.benchmark_timing import benchmark_queries
from vietraglab.evaluation.campaign_inventory import write_inventory
from vietraglab.evaluation.campaign_progress import QueryCheckpoint, process_status
from vietraglab.evaluation.experiment_campaign import plan_campaign, run_campaign, summarize
from vietraglab.evaluation.experiment_matrix import MODELS, REPRESENTATIONS, build_matrix
from vietraglab.evaluation.experiment_search import FrozenSearch, reciprocal_rank_scores, sha256
from vietraglab.query_formula import reformulate_queries
from vietraglab.retrieval.bm25 import bm25_scores
from vietraglab.retrieval.lexical_index import LexicalIndex
from vietraglab.retrieval.presets import PRESETS
from vietraglab.transformations.models import IndexRecord, SourceDocument
from vietraglab.transformations.retrieval import TransformationIndex, save_transformation_index


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ds = RetrievalDataset(["alpha", "beta"], ["alpha alpha", "beta"], [[0], [1]], ["q0", "q1"], ["a", "b"])
        self.identity = dataset_fingerprints(self.ds)
        save_dataset(self.ds, str(self.root / "dataset.json.gz"))
        self.contract = PRESETS["e5"].to_dict()
        self.binding = {"prepared_dataset": str(self.root / "dataset.json.gz"),
                        "dataset_identity": self.identity, "scope": {"queries": "full", "corpus": "full"},
                        "indexes": {"e5": {}}, "query_vectors": {}}
        for arm in ["raw", "extraction", "anchors"]:
            sources = [SourceDocument("EduCoQA", doc, text) for doc, text in zip(self.ds.doc_ids, self.ds.contexts)]
            # Reverse record order to exercise native parent ID alignment.
            records = [IndexRecord(f"{s.parent_doc_id}-{arm}", s.parent_doc_id, "anchor" if arm == "anchors" else arm,
                                   s.text, s.text, (), None, s.source_hash) for s in reversed(sources)]
            path = self.root / arm
            save_transformation_index(TransformationIndex(
                tuple(records), np.array([[0., 1.], [1., 0.]], dtype=np.float32),
                {s.parent_doc_id: s for s in sources}, {"embedding_contract": self.contract}), path)
            self.binding["indexes"]["e5"][arm] = str(path)
        rewrites = reformulate_queries(self.ds.questions, self.ds.qids,
                                       lambda q: {"vietnamese_query": q + " rewritten"},
                                       model="fixture", dataset_identity=self.identity)
        rewrite_path = self.root / "rewrites.json"
        rewrite_path.write_text(json.dumps(rewrites))
        self.binding["reformulations"] = str(rewrite_path)
        for mode, questions in [("original", self.ds.questions), ("reformulated", [r["vietnamese_query"] for r in rewrites["queries"]])]:
            path = self.root / mode
            np.save(path.with_suffix(".npy"), np.eye(2, dtype=np.float32))
            config = {"role": "query", "model": self.contract["model_id"],
                      "text_sha256": [hashlib.sha256(q.encode()).hexdigest() for q in questions]}
            for cache, contract in [("prefix", "query_prefix"), ("task", "query_task"),
                                    ("prompt_name", "query_prompt_name"), ("revision", "revision"),
                                    ("code_revision", "code_revision"), ("max_length", "max_length"),
                                    ("backend", "backend"), ("long_input_strategy", "long_input_strategy")]:
                config[cache] = self.contract[contract]
            path.with_suffix(".json").write_text(json.dumps({"configuration": config}))
            self.binding["query_vectors"][mode] = {"e5": {"vectors": str(path.with_suffix(".npy")),
                                                           "metadata": str(path.with_suffix(".json"))}}
        self.config = {"campaign_id": "fixture", "datasets": ["EduCoQA"], "paper_champions": False,
                       "protocol": {"repeats": 2, "warmup_queries": 1}}
        self.campaign = plan_campaign(self.config, self.root / "campaigns")

    def test_matrix_covers_every_cell_once_with_independent_and_combined_partitions(self):
        rows = build_matrix({})
        self.assertEqual(Counter(r["plan"] for r in rows), {"paper": 101, "individual": 410, "combinations": 3720})
        core = build_matrix({"paper_champions": False})
        self.assertEqual(len(core), 4220)
        def subsets(values):
            return [tuple(value for i, value in enumerate(values) if mask & (1 << i))
                    for mask in range(1, 1 << len(values))]
        dense_expected = set(itertools.product(subsets(MODELS), subsets(REPRESENTATIONS),
                                               ("original", "reformulated"), (None, "bm25")))
        for dataset in {r["dataset"] for r in core}:
            cells = [r for r in core if r["dataset"] == dataset]
            actual = [(tuple(r["models"]), tuple(r["representations"]), r["query_mode"], r["lexical"])
                      for r in cells if r["models"]]
            self.assertEqual(len(actual), 420)
            self.assertEqual(set(actual), dense_expected)
            lexical_only = [r for r in cells if not r["models"]]
            self.assertEqual({r["query_mode"] for r in lexical_only}, {"original", "reformulated"})
            self.assertEqual(len(lexical_only), 2)
            self.assertEqual(len({r["id"] for r in cells}), 422)
            for row in cells:
                if row["plan"] == "individual" and row["models"]:
                    self.assertEqual(len(row["models"]), 1)
                    self.assertEqual(len(row["representations"]), 1)
                if row["plan"] == "combinations":
                    self.assertTrue(len(row["models"]) > 1 or len(row["representations"]) > 1)
                if row["models"]:
                    self.assertAlmostEqual(sum(row["model_weights"]), 1)
                self.assertAlmostEqual(sum(row["representation_weights"].values()), 1)
                self.assertAlmostEqual(row["dense_weight"] + row["lexical_weight"], 1)
                self.assertIsNone(row["reranker"])
        with self.assertRaises(ValueError):
            build_matrix({"datasets": ["VixSTORY"]})
        with self.assertRaisesRegex(ValueError, "matrix_version"):
            build_matrix({"matrix_version": "old"})

    def test_plan1_methods_are_unchanged_from_preserved_inventory(self):
        archive = Path(__file__).resolve().parents[2] / "eval/plans/retrieval-ablation-2026-10-10/archive/v2/methods.csv"
        with archive.open(newline="") as stream:
            before = [r for r in csv.DictReader(stream) if r["plan"] == "paper"]
        after = []
        for row in build_matrix({}):
            if row["plan"] == "paper":
                after.append({k: json.dumps(v) if isinstance(v, (list, tuple, dict)) else "" if v is None else str(v)
                              for k, v in row.items()})
        self.assertEqual(before, after)

    def test_generated_inventory_and_checklist_match_executable_matrix(self):
        target = self.root / "review"
        rows = write_inventory(self.config, target)
        import re
        checklist = (target / "CHECKLIST.md").read_text()
        items = re.findall(r"^- \[ \] `([^`]+)`", checklist, re.MULTILINE)
        self.assertEqual(len(items), len(rows))
        self.assertEqual(set(items), {f"{r['dataset']}/{r['id']}" for r in rows})
        with (target / "coverage.csv").open() as stream:
            coverage = list(csv.DictReader(stream))
        self.assertEqual(len(coverage), 422)
        self.assertEqual(sum(r["reused_from_plan1"] == "True" for r in coverage), 9)
        self.assertNotIn(b"\r\n", (target / "methods.csv").read_bytes())
        (target / "CHECKLIST.md").write_text(checklist.replace("- [ ]", "- [x]", 1))
        with self.assertRaisesRegex(ValueError, "recorded evidence"):
            write_inventory(self.config, target)
        (target / "CHECKLIST.md").write_text(checklist.replace("Evidence: _pending_.", "Evidence: /tmp/result.", 1))
        with self.assertRaisesRegex(ValueError, "recorded evidence"):
            write_inventory(self.config, target)

    def test_immutable_manifest_missing_rows_and_preserved_attempts(self):
        self.assertEqual(plan_campaign(self.config, self.root / "campaigns"), self.campaign)
        with self.assertRaisesRegex(ValueError, "new campaign_id"):
            plan_campaign({**self.config, "paper_champions": True}, self.root / "campaigns")
        self.assertEqual(len(summarize(self.campaign)), 422)
        self.assertTrue(all(r["status"] == "PLANNED" for r in summarize(self.campaign)))
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25"), 0)
        path = self.campaign / "datasets/EduCoQA/paper/p1-e5-bm25/attempt-0001"
        before = (path / "artifact.json.gz").read_bytes()
        self.assertEqual(load_artifact(str(path / "artifact.json.gz")).rankings, [[0, 1], [1, 0]])
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25"), 0)
        self.assertFalse(path.with_name("attempt-0002").exists())
        self.assertEqual((path / "artifact.json.gz").read_bytes(), before)
        timing = json.loads((path / "timing.json").read_text())
        self.assertEqual(timing["sample_count"], 4)
        self.assertIsNone(timing["live_end_to_end_latency"])
        self.assertTrue(all(r["status"] == "PLANNED" for r in summarize(self.campaign) if r["method"] != "p1-e5-bm25"))

    def test_changed_assets_cannot_silently_resume_success(self):
        bindings = {"EduCoQA": self.binding}
        run_campaign(self.campaign, bindings, method="p1-e5-bm25")
        path = self.root / "original.npy"
        np.save(path, np.array([[0., 1.], [1., 0.]], dtype=np.float32))
        with self.assertRaisesRegex(ValueError, "assets changed"):
            run_campaign(self.campaign, bindings, method="p1-e5-bm25")
        self.assertFalse(process_status(self.campaign)["writer_active"])

    def test_missing_assets_are_blocked_and_reformulated_cache_cannot_be_original(self):
        binding = json.loads(json.dumps(self.binding))
        del binding["indexes"]["e5"]["raw"]
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": binding}, method="p1-e5-bm25"), 2)
        row = next(r for r in summarize(self.campaign) if r["method"] == "p1-e5-bm25")
        self.assertEqual(row["status"], "BLOCKED")
        self.assertNotIn("nDCG@10", row)
        binding = json.loads(json.dumps(self.binding))
        binding["query_vectors"]["original"] = binding["query_vectors"]["reformulated"]
        search = FrozenSearch(binding)
        row = next(r for r in build_matrix(self.config) if r["id"] == "p1-e5-bm25")
        with self.assertRaisesRegex(ValueError, "text/order"):
            search.prepare(row, json.loads((self.campaign / "campaign.json").read_text())["protocol"])

    def test_reformulated_extraction_anchor_combination_keeps_provenance(self):
        identifier = "p3-e5-extraction-anchors-reformulated-bm25"
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": self.binding}, method=identifier), 0)
        path = self.campaign / f"datasets/EduCoQA/combinations/{identifier}/attempt-0001"
        artifact = load_artifact(str(path / "artifact.json.gz"))
        self.assertEqual(artifact.questions, ["alpha rewritten", "beta rewritten"])
        self.assertEqual(artifact.original_questions, self.ds.questions)
        self.assertEqual(artifact.metadata["dataset_identity"], self.identity)
        self.assertEqual(artifact.metadata["method_spec"]["representation_weights"], {"extraction": .5, "anchors": .5})
        (path / "metrics.json").write_text('{}')
        self.assertEqual(next(r for r in summarize(self.campaign) if r["method"] == identifier)["status"], "INVALID")

    def test_index_text_and_contract_are_validated_before_measurement(self):
        path = self.root / "raw/manifest.json"
        payload = json.loads(path.read_text())
        payload["embedding_contract"]["model_id"] = "different-model"
        path.write_text(json.dumps(payload))
        search = FrozenSearch(self.binding)
        with self.assertRaisesRegex(ValueError, "matching normalized"):
            search.index("e5", "raw")

    def add_other_models(self):
        for dimension, model in enumerate(("openai", "aiteamvn", "jina"), 3):
            contract = {**PRESETS[model].to_dict(), "dimension": dimension}
            vector = np.eye(dimension, dtype=np.float32)[:2]
            sources = [SourceDocument("EduCoQA", p, t) for p, t in zip(self.ds.doc_ids, self.ds.contexts)]
            self.binding["indexes"][model] = {}
            for arm in REPRESENTATIONS:
                path = self.root / f"{arm}-{model}"
                records = [IndexRecord(s.parent_doc_id, s.parent_doc_id, "anchor" if arm == "anchors" else arm,
                                       s.text, s.text, (), None, s.source_hash) for s in reversed(sources)]
                save_transformation_index(TransformationIndex(
                    tuple(records), vector[::-1], {s.parent_doc_id: s for s in sources},
                    {"embedding_contract": contract}), path)
                self.binding["indexes"][model][arm] = str(path)
            for mode in ("original", "reformulated"):
                cache_path = self.root / f"query-{mode}-{model}"
                np.save(cache_path.with_suffix(".npy"), vector)
                config = json.loads(Path(self.binding["query_vectors"][mode]["e5"]["metadata"]).read_text())["configuration"]
                config.update({"model": contract["model_id"], "backend": contract["backend"],
                               "prefix": contract["query_prefix"], "task": contract["query_task"],
                               "prompt_name": contract["query_prompt_name"], "revision": contract["revision"],
                               "code_revision": contract["code_revision"], "max_length": contract["max_length"]})
                cache_path.with_suffix(".json").write_text(json.dumps({"configuration": config}))
                self.binding["query_vectors"][mode][model] = {
                    "vectors": str(cache_path.with_suffix(".npy")), "metadata": str(cache_path.with_suffix(".json"))}

    def test_multi_model_spaces_are_fused_by_parents_without_concatenation(self):
        self.add_other_models()
        identifier = "p3-e5-openai-aiteamvn-jina-raw-original-bm25"
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": self.binding}, method=identifier), 0)
        path = self.campaign / f"datasets/EduCoQA/combinations/{identifier}/attempt-0001/artifact.json.gz"
        artifact = load_artifact(str(path))
        self.assertEqual(artifact.rankings, [[0, 1], [1, 0]])
        self.assertEqual(artifact.metadata["method_spec"]["model_weights"], [.25] * 4)

    def test_all_422_core_methods_execute_on_synthetic_assets(self):
        self.add_other_models()
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": self.binding}), 0)
        rows = summarize(self.campaign)
        self.assertEqual(len(rows), 422)
        self.assertTrue(all(r["status"] == "SUCCEEDED" for r in rows))
        self.assertEqual(json.loads((self.campaign / "campaign.status.json").read_text())["status"], "SUCCEEDED")
        primary = next(r for r in rows if r["method"] == "p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25")
        raw_added = next(r for r in rows if r["method"] == "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25")
        self.assertEqual(primary["representation_group"], "transformed-only")
        self.assertEqual(raw_added["representation_group"], "raw-plus-transformed")

    def test_dataset_assets_are_released_between_execution_blocks(self):
        config = {**self.config, "campaign_id": "three-corpora", "datasets": ["CSConDa", "EduCoQA", "VlogQA"]}
        campaign = plan_campaign(config, self.root / "campaigns")
        live = weakref.WeakSet()
        resident_counts = []

        def factory(binding):
            search = FrozenSearch(binding)
            live.add(search)
            resident_counts.append(len(live))
            return search

        with patch("vietraglab.evaluation.experiment_campaign.FrozenSearch", side_effect=factory):
            run_campaign(campaign, {dataset: self.binding for dataset in config["datasets"]}, method="p1-e5-bm25")
        self.assertEqual(len(resident_counts), 3)
        self.assertLessEqual(max(resident_counts), 2)  # old local binding can overlap the next allocation
        self.assertEqual(len(live), 0)

    def test_quality_score_cache_matches_every_core_cell_and_keeps_search_timing_uncached(self):
        self.add_other_models()
        search = FrozenSearch(self.binding)
        protocol = json.loads((self.campaign / "campaign.json").read_text())["protocol"]
        quality = {**protocol, "measurement_kind": "cached-score-fusion"}
        cache = self.root / "score-cache"
        computes = []
        original = search.atomic_dense_scores

        def counted(*args):
            computes.append(args)
            return original(*args)

        with patch.object(search, "atomic_dense_scores", side_effect=counted):
            for row in build_matrix(self.config):
                evidence = search.prepare(row, protocol)
                search.prepare_score_cache(row, quality, cache, evidence)
                for qi in range(2):
                    expected = search.search(qi, row, quality)
                    # Direct-search comparison happens outside the counted cache-preparation calls.
                    with patch.object(search, "atomic_dense_scores", original):
                        self.assertEqual(expected, search.search(qi, row, protocol))
        self.assertEqual(len(computes), 24 * 2)  # one row per query in each atomic branch
        primary = next(r for r in build_matrix(self.config) if r["id"] == "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25")
        fresh = FrozenSearch(self.binding)
        evidence = fresh.prepare(primary, quality)
        with patch.object(fresh, "atomic_dense_scores", side_effect=AssertionError("cache must persist across processes")):
            info = fresh.prepare_score_cache(primary, quality, cache, evidence)
            self.assertTrue(all(v["cache_hit"] for v in info.values()))
            self.assertEqual(fresh.search(0, primary, quality), search.search(0, primary, quality))
        with patch.object(fresh, "atomic_dense_scores", wraps=fresh.atomic_dense_scores) as measured:
            fresh.search(0, primary, protocol)
            self.assertEqual(measured.call_count, 12)

    def test_quality_campaign_is_labeled_as_fusion_timing(self):
        config = {**self.config, "campaign_id": "quality", "protocol": {
            **self.config["protocol"], "measurement_kind": "cached-score-fusion", "repeats": 1, "warmup_queries": 0}}
        directory = plan_campaign(config, self.root / "campaigns")
        run_campaign(directory, {"EduCoQA": self.binding}, method="p1-e5-bm25")
        row = next(r for r in summarize(directory) if r["method"] == "p1-e5-bm25")
        self.assertIn("quality_fusion_latency_ms_mean", row)
        self.assertNotIn("cached_search_latency_ms_mean", row)
        timing = json.loads((Path(row["evidence"]) / "timing.json").read_text())
        self.assertFalse(timing["search_latency_measured"])

    def test_loaded_asset_fingerprints_are_reused_and_changes_are_rejected(self):
        search = FrozenSearch(self.binding)
        path = self.root / "original.npy"
        with patch("vietraglab.evaluation.experiment_search.sha256", wraps=sha256) as hashed:
            search.input_digest(path)
            search.input_digest(path)
            self.assertEqual(hashed.call_count, 1)
        path.write_bytes(path.read_bytes() + b"tamper")
        with self.assertRaisesRegex(ValueError, "frozen input changed"):
            search.input_digest(path)

    def test_explicit_raw_channel_contributes_and_transformed_provenance_stays_strict(self):
        raw = self.root / "plain-raw"
        raw.mkdir()
        np.save(raw / "embeddings.npy", np.array([[0., 1.], [1., 0.]], dtype=np.float32))
        (raw / "records.json").write_text(json.dumps([{"parent_doc_id": p} for p in self.ds.doc_ids]))
        (raw / "manifest.json").write_text(json.dumps({
            "embedding_contract": self.contract, "dataset_identity": self.identity,
            "source_fingerprint": "raw-catalog", "serialization_version": "raw-version",
            "transform_fingerprint": None}))
        self.binding["indexes"]["e5"]["raw"] = str(raw)
        identifier = "p3-e5-raw-extraction-anchors-original-dense"
        row = next(r for r in build_matrix(self.config) if r["id"] == identifier)
        search = FrozenSearch(self.binding)
        protocol = json.loads((self.campaign / "campaign.json").read_text())["protocol"]
        search.prepare(row, protocol)
        ranks, scores = search.search(0, row, protocol)
        self.assertEqual(ranks, [0, 1])
        np.testing.assert_allclose(scores, [2 / 3, 1 / 3])
        anchors = self.root / "anchors/manifest.json"
        data = json.loads(anchors.read_text())
        data["transform_fingerprint"] = "different-transform"
        anchors.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "representation source/serialization mismatch"):
            FrozenSearch(self.binding).prepare(row, protocol)

    def interrupt_method(self):
        original = FrozenSearch.search
        calls = []

        def fail(search, *args):
            calls.append(args[0])
            if len(calls) == 3:  # one warmup, one committed measurement
                raise RuntimeError("simulated search failure")
            return original(search, *args)

        with patch.object(FrozenSearch, "search", fail), self.assertRaisesRegex(RuntimeError, "simulated"):
            run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25")
        return self.campaign / "datasets/EduCoQA/paper/p1-e5-bm25/attempt-0001"

    def test_failed_method_resumes_committed_samples_and_preserves_history(self):
        attempt = self.interrupt_method()
        with sqlite3.connect(attempt / "checkpoint.sqlite") as connection:
            saved = connection.execute("SELECT payload FROM samples").fetchall()
        self.assertEqual(len(saved), 1)
        self.assertEqual(process_status(self.campaign)["effective_status"], "FAILED")
        original = FrozenSearch.search
        calls = []

        def counted(search, *args):
            calls.append(args[0])
            return original(search, *args)

        with patch.object(FrozenSearch, "search", counted):
            run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25")
        self.assertEqual(len(calls), 4)  # one warmup plus three remaining measurements
        self.assertFalse(attempt.with_name("attempt-0002").exists())
        with sqlite3.connect(attempt / "checkpoint.sqlite") as connection:
            self.assertEqual(connection.execute("SELECT payload FROM samples ORDER BY ordinal LIMIT 1").fetchall(), saved)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM samples").fetchone()[0], 4)
        timing = json.loads((attempt / "timing.json").read_text())
        self.assertEqual(timing["resumed_sample_count"], 1)
        self.assertEqual(len((attempt / "latency.jsonl").read_text().splitlines()), 4)
        events = [json.loads(line)["event"] for line in (self.campaign / "execution.log.jsonl").read_text().splitlines()]
        self.assertIn("method-failed", events)
        self.assertIn("method-resumed", events)
        self.assertEqual(process_status(self.campaign)["effective_status"], "SUCCEEDED")
        self.assertEqual(json.loads((self.campaign / "campaign.status.json").read_text())["status"], "PARTIAL")

    def test_changed_inputs_reject_partial_checkpoint_reuse(self):
        attempt = self.interrupt_method()
        np.save(self.root / "original.npy", np.array([[0., 1.], [1., 0.]], dtype=np.float32))
        with self.assertRaisesRegex(ValueError, "checkpoint identity changed"):
            run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25")
        with sqlite3.connect(attempt / "checkpoint.sqlite") as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM samples").fetchone()[0], 1)

    def test_missing_asset_during_resume_does_not_hide_checkpoint(self):
        attempt = self.interrupt_method()
        vector = self.root / "original.npy"
        saved = vector.read_bytes()
        vector.unlink()
        self.assertEqual(run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25"), 2)
        self.assertEqual(process_status(self.campaign)["effective_status"], "BLOCKED")
        vector.write_bytes(saved)
        run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25")
        self.assertFalse(attempt.with_name("attempt-0002").exists())
        self.assertEqual(json.loads((attempt / "timing.json").read_text())["resumed_sample_count"], 1)

    @unittest.skipIf(os.name == "nt", "SIGKILL and pipe select require POSIX")
    def test_real_sigkill_releases_lock_and_resumes_same_attempt(self):
        bindings = self.root / "assets.json"
        bindings.write_text(json.dumps({"EduCoQA": self.binding}))
        script = '''
import json, signal, sys
from pathlib import Path
from vietraglab.evaluation.experiment_campaign import run_campaign
from vietraglab.evaluation.experiment_search import FrozenSearch
original = FrozenSearch.search
calls = 0
def pause(search, *args):
    global calls
    calls += 1
    if calls == 3:
        print("READY", flush=True)
        signal.pause()
    return original(search, *args)
FrozenSearch.search = pause
run_campaign(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), method="p1-e5-bm25")
'''
        child = subprocess.Popen([sys.executable, "-c", script, str(self.campaign), str(bindings)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertTrue(select.select([child.stdout], [], [], 10)[0], "child did not reach checkpoint")
            self.assertEqual(child.stdout.readline().strip(), "READY")
            before = (self.campaign / "process.json").read_bytes()
            self.assertTrue(process_status(self.campaign)["writer_active"])
            with self.assertRaisesRegex(RuntimeError, "active writer"):
                run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25")
            self.assertEqual((self.campaign / "process.json").read_bytes(), before)
            child.kill()
            child.wait(timeout=5)
            self.assertEqual(child.returncode, -signal.SIGKILL)
        finally:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=5)
        self.assertEqual(process_status(self.campaign)["effective_status"], "INTERRUPTED")
        self.assertEqual(next(r for r in summarize(self.campaign) if r["method"] == "p1-e5-bm25")["status"], "INTERRUPTED")
        run_campaign(self.campaign, {"EduCoQA": self.binding}, method="p1-e5-bm25")
        attempt = self.campaign / "datasets/EduCoQA/paper/p1-e5-bm25/attempt-0001"
        self.assertFalse(attempt.with_name("attempt-0002").exists())
        self.assertEqual(json.loads((attempt / "timing.json").read_text())["resumed_sample_count"], 1)
        self.assertEqual(load_artifact(str(attempt / "artifact.json.gz")).rankings, [[0, 1], [1, 0]])


class MeasurementTests(unittest.TestCase):
    def test_complete_checkpoint_rebuilds_outputs_without_any_search_calls(self):
        with tempfile.TemporaryDirectory() as root:
            with QueryCheckpoint(Path(root) / "checkpoint.sqlite", {"fixture": 1}) as checkpoint:
                results, timing, samples = benchmark_queries(lambda i: ([i], [1.]), ["q0", "q1"],
                                                            repeats=2, checkpoint=checkpoint)
            with QueryCheckpoint(Path(root) / "checkpoint.sqlite", {"fixture": 1}) as checkpoint:
                def forbidden(i):
                    self.fail("finished measurements must not replay")
                progress = []
                resumed, resumed_timing, resumed_samples = benchmark_queries(forbidden, ["q0", "q1"],
                                                                            repeats=2, checkpoint=checkpoint,
                                                                            progress=lambda done, total: progress.append((done, total)))
            self.assertEqual(results, resumed)
            self.assertEqual(samples, resumed_samples)
            self.assertEqual(timing["measured_wall_seconds"], resumed_timing["measured_wall_seconds"])
            self.assertEqual(resumed_timing["resumed_sample_count"], 4)
            self.assertEqual(progress, [(4, 4)])

    def test_checkpoint_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            with QueryCheckpoint(Path(root) / "checkpoint.sqlite", {"fixture": 1}) as checkpoint:
                benchmark_queries(lambda i: ([i], [1.]), ["q0"], repeats=1, checkpoint=checkpoint)
                checkpoint.connection.execute("UPDATE samples SET payload = '{}' WHERE ordinal = 0")
                checkpoint.connection.commit()
                with self.assertRaisesRegex(ValueError, "corrupt"):
                    checkpoint.load()

    def test_warmup_excluded_repeats_and_changed_rankings_rejected(self):
        calls = []
        results, timing, samples = benchmark_queries(lambda i: calls.append(i) or ([i], [1.]),
                                                    ["q0", "q1"], repeats=3, warmup_queries=2)
        self.assertEqual(len(calls), 8)
        self.assertEqual(results, [([0], [1.]), ([1], [1.])])
        self.assertEqual(len(samples), 6)
        self.assertGreater(timing["latency_ms_p95"], 0)
        with self.assertRaisesRegex(ValueError, "changed"):
            benchmark_queries(lambda i: ([i], [float(len(calls.append(i) or calls))]),
                              ["q0"], repeats=2, warmup_queries=0)

    def test_prepared_bm25_matches_existing_scores_including_duplicate_terms(self):
        contexts = ["alpha alpha beta", "beta", "gamma", ""]
        queries = ["alpha beta beta", "unknown", ""]
        index = LexicalIndex(contexts)
        np.testing.assert_allclose(np.concatenate([index.score(q) for q in queries]), bm25_scores(queries, contexts), atol=1e-12)
        tfidf = LexicalIndex(["alpha", "beta"], kind="tfidf")
        np.testing.assert_allclose(tfidf.score("alpha"), [[1, 0]])
        np.testing.assert_allclose(tfidf.score("unknown"), [[0, 0]])

    def test_rrf_uses_union_depth_and_stable_ties(self):
        dense = np.array([[3., 2., 1.]])
        lexical = np.array([[2., 1., 3.]])
        fused = reciprocal_rank_scores(dense, lexical, depth=2)
        np.testing.assert_allclose(fused, [[1 / 61 + 1 / 62, 1 / 62, 1 / 61]])
        with self.assertRaises(ValueError):
            reciprocal_rank_scores(dense, lexical[:, :2])


if __name__ == "__main__":
    unittest.main()
