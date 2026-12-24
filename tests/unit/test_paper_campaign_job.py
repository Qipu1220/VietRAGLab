import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from vietraglab.data import RetrievalDataset, dataset_fingerprints, save_dataset
from vietraglab.evaluation.experiment_matrix import build_matrix
from vietraglab.evaluation.experiment_search import FrozenSearch
from vietraglab.evaluation.paper_campaign_job import (
    EmbeddingReuse,
    Heartbeat,
    Job,
    canonical_threadpools,
    encode_configuration,
)
from vietraglab.retrieval.presets import resolve_embedding_contract
from vietraglab.transformations.factuality import AUDIT_VERSION, VALIDATION_VERSION
from vietraglab.transformations.models import (
    ExtractionUnit,
    GroundedAnchor,
    SourceDocument,
    SourceReference,
    TransformationResult,
    stable_hash,
    text_hash,
)
from vietraglab.transformations.profiles import get_profile
from vietraglab.transformations.serialization import build_index_records, write_transformation_artifacts
from vietraglab.transformations.tokenizer import WhitespaceTokenCounter


class PaperJobTests(unittest.TestCase):
    def test_threadpool_order_is_stable_without_hiding_configuration_changes(self):
        first = {"filepath": "/lib/torch.so", "internal_api": "openmp", "num_threads": 8}
        second = {"filepath": "/lib/numpy.so", "internal_api": "openblas", "num_threads": 8}
        pools = [first, second]
        normalized = canonical_threadpools(pools)
        self.assertEqual(normalized, canonical_threadpools(list(reversed(pools))))
        self.assertEqual(pools, [first, second])
        self.assertNotEqual(normalized, canonical_threadpools([first, {**second, "num_threads": 56}]))

    def test_audited_transform_and_raw_fusion_use_same_query_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ds = RetrievalDataset(["question"], ["document"], [[0]], ["q1"], ["d1"])
            prepared = root / "dataset.json.gz"
            save_dataset(ds, str(prepared))
            contract = resolve_embedding_contract(preset="e5", long_input_strategy="right_truncate")
            binding = {"prepared_dataset": str(prepared), "dataset_identity": dataset_fingerprints(ds),
                "scope": {"queries": "sampled-pairs", "corpus": "sampled-pairs"},
                "indexes": {"e5": {arm: str(root / arm) for arm in ("raw", "extraction")}},
                "query_vectors": {"original": {"e5": {"vectors": str(root / "q.npy"), "metadata": str(root / "q.json")}}},
                "query_encoding_contracts": {"e5": contract.to_dict()},
                "required_transform_validation": {"factual_validation_version": VALIDATION_VERSION, "audit_version": AUDIT_VERSION}}
            job = Job.__new__(Job)
            job.bindings = {"CSConDa": binding}
            job.encode = lambda texts, contract, role, branch: (np.asarray([[1, 0]], dtype=np.float32), encode_configuration(texts, contract, role))
            from vietraglab.transformations.serialization import build_raw_records
            source = SourceDocument("CSConDa", "d1", "document")
            raw = build_raw_records([source])
            derived = [replace(raw[0], channel="extraction")]
            job.budget = Mock()
            job.budget.validate.return_value = {"version": "actual-encoder-no-loss-v1", "model": contract.model_id,
                "records": 1, "texts_sha256": stable_hash(["document"]), "overlong_records": 0}
            audit = root / "assets/transform-audited-v2/factual-audit.json"
            audit.parent.mkdir(parents=True)
            audit.write_text(json.dumps({"contract": {"version": AUDIT_VERSION},
                "identities": {"d1": {"source_hash": source.source_hash}}}))
            job.make_index("CSConDa", "e5", "raw", [source], raw, {})
            job.query_cache("CSConDa", "e5", "original", ds.questions)
            job.make_index("CSConDa", "e5", "extraction", [source], derived,
                {"source_metadata": {"factual_validation_version": VALIDATION_VERSION}})
            row = next(r for r in build_matrix({"datasets": ["CSConDa"], "paper_champions": False})
                if r["id"] == "p3-e5-raw-extraction-original-dense")
            search = FrozenSearch(binding)
            search.prepare(row, {"bm25_k1": 1.5, "bm25_b": .75})
            self.assertEqual(search.indexes["e5", "extraction"][2]["embedding_contract"]["long_input_strategy"], "error")
            self.assertIn(str(audit), search.prepare(row, {"bm25_k1": 1.5, "bm25_b": .75}))
            audit.write_text(audit.read_text().replace(source.source_hash, 'changed'))
            with self.assertRaises(ValueError):
                FrozenSearch(binding).prepare(row, {"bm25_k1": 1.5, "bm25_b": .75})

    def test_prepared_raw_index_and_query_cache_pass_campaign_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ds = RetrievalDataset(["question"], ["document"], [[0]], ["q1"], ["d1"])
            prepared = root / "dataset.json.gz"
            save_dataset(ds, str(prepared))
            binding = {"prepared_dataset": str(prepared), "dataset_identity": dataset_fingerprints(ds),
                "scope": {"queries": "sampled-pairs", "corpus": "sampled-pairs"},
                "indexes": {"e5": {"raw": str(root / "index")}},
                "query_vectors": {"original": {"e5": {"vectors": str(root / "query.npy"),
                    "metadata": str(root / "query.json")}}}}
            job = Job.__new__(Job)
            job.bindings = {"CSConDa": binding}

            def encode(texts, contract, role, branch):
                return np.asarray([[1, 0]], dtype=np.float32), encode_configuration(texts, contract, role)

            job.encode = encode
            from vietraglab.transformations.serialization import build_raw_records
            sources = [SourceDocument("CSConDa", "d1", "document")]
            job.make_index("CSConDa", "e5", "raw", sources, build_raw_records(sources),
                           {"source_fingerprint": "source", "transform_fingerprint": "raw"})
            job.query_cache("CSConDa", "e5", "original", ds.questions)
            row = next(r for r in build_matrix({"datasets": ["CSConDa"], "paper_champions": False}) if r["id"] == "p1-e5-dense")
            search = FrozenSearch(binding)
            evidence = search.prepare(row, {"bm25_k1": 1.5, "bm25_b": .75})
            self.assertIn(str(prepared), evidence)

    def test_reuse_requires_same_role_prefix_revision_and_preserves_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contract = resolve_embedding_contract(model_id="test", dimension=2, query_prefix="query: ")
            original = encode_configuration(["b", "a"], contract, "query")
            (root / "cache.json").write_text(json.dumps({"configuration": original}))
            np.save(root / "cache.npy", np.eye(2, dtype=np.float32))
            cache = EmbeddingReuse(root)
            requested = encode_configuration(["a", "missing", "b", "a"], contract, "query")
            found = cache.rows(["a", "missing", "b", "a"], requested)
            self.assertEqual(set(found), {0, 2, 3})
            np.testing.assert_array_equal(found[0][0], [0, 1])
            np.testing.assert_array_equal(found[2][0], [1, 0])
            for setting in ("role", "prefix", "revision"):
                changed = {**requested, setting: "changed"}
                self.assertEqual(cache.rows(["a", "missing", "b", "a"], changed), {})

    def test_openai_truncation_revision_is_checked_per_oversized_row(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contract = resolve_embedding_contract(preset="openai", long_input_strategy="right_truncate")
            with patch("vietraglab.retrieval.store.token_count", return_value=9000):
                config = encode_configuration(["short", "long"], contract, "document")
            old = {k: v for k, v in config.items() if k != "truncation_revision"}
            (root / "old.json").write_text(json.dumps({"configuration": old}))
            np.save(root / "old.npy", np.eye(2, dtype=np.float32))
            with patch("vietraglab.evaluation.paper_campaign_job.token_count", side_effect=lambda text, model: 9000 if text == "long" else 1):
                rows = EmbeddingReuse(root).rows(["short", "long"], config)
            self.assertEqual(set(rows), {0})

    def test_heartbeat_keeps_stage_without_overwriting_campaign_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with Heartbeat(root) as heartbeat:
                heartbeat.update(dataset="CSConDa", stage="embedding", completed=64, total=1000)
                status = json.loads((root / "process.json").read_text())
                self.assertEqual(status["completed"], 64)
                self.assertEqual(status["stage"], "embedding")
                self.assertIn("64/1000", (root / "STATUS.md").read_text())

    def test_transform_reuses_grounded_parents_and_only_generates_missing_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = SourceDocument("CSConDa", "d1", "one fact.", source_file="old.csv")
            counter = WhitespaceTokenCounter()
            profile = get_profile("CSConDa")

            def extraction(s):
                ref = SourceReference(s.parent_doc_id, "text", 0, len(s.text), text_hash(s.text), s.source_hash)
                unit = ExtractionUnit("unit-" + s.parent_doc_id, s.parent_doc_id, s.text, "", (ref,))
                anchor = GroundedAnchor("anchor-" + s.parent_doc_id, s.parent_doc_id, unit.retrieval_unit_id, "Which fact?", "fact", (ref,))
                return unit, anchor

            unit, anchor = extraction(source)
            old = TransformationResult([source], [unit], [anchor], {})
            build_index_records(old, arm="extraction-anchors", counter=counter)
            old_root = root / "old"
            write_transformation_artifacts(old, old_root, dataset="CSConDa", transform_version="test",
                profile_version=profile.prompt_version, schema_version=profile.schema_version,
                model="test-model", model_settings={}, tokenizer_revision=counter.revision)
            sampled = [SourceDocument("CSConDa", "d1", "one fact.", source_file="sample.gz"),
                       SourceDocument("CSConDa", "d2", "two facts.", source_file="sample.gz")]
            new_unit, new_anchor = extraction(sampled[1])
            generated = TransformationResult([sampled[1]], [new_unit], [new_anchor], {})
            runner = Mock()
            runner.transform.return_value = generated
            job = Job.__new__(Job)
            job.bindings = {"CSConDa": {}}
            job.model = "test-model"
            job.transform_candidates = [(old_root, json.loads((old_root / "manifest.json").read_text()))]
            job.heartbeat = Mock()
            job.record = Mock()
            job.auditor = Mock()
            job.auditor.contract = {"version": "test"}
            job.auditor.usage = {}
            job.auditor.validate.side_effect = lambda source, payload, **kw: {
                "source_hash": source.source_hash, "payload_hash": stable_hash(payload)}
            job.budget = Mock(wraps=counter)
            job.budget.contract = {"test": True}
            job.budget.revision = counter.revision
            job.budget.validate = Mock()
            with patch("vietraglab.evaluation.paper_campaign_job.TiktokenTokenCounter", return_value=counter), patch(
                    "vietraglab.evaluation.paper_campaign_job.OpenAIJSONClient"), patch(
                    "vietraglab.evaluation.paper_campaign_job.TransformationRunner", return_value=runner):
                destination = job.transform("CSConDa", sampled, root / "assets")
            runner.transform.assert_called_once_with([sampled[1]])
            units = [json.loads(line) for line in (destination / "units.jsonl").read_text().splitlines()]
            self.assertEqual({u["parent_doc_id"] for u in units}, {"d1", "d2"})
            metadata = json.loads((destination / "manifest.json").read_text())
            self.assertEqual(metadata["source_metadata"]["reused_parent_transforms"], {"d1": str(old_root)})
            self.assertEqual(job.transform("CSConDa", sampled, root / "assets"), destination)
            runner.transform.assert_called_once()
            saved = (destination / "units.jsonl").read_text()
            (destination / "units.jsonl").write_text(saved.replace('two facts.', 'three facts.'))
            with self.assertRaisesRegex(ValueError, 'differ from factual-audit'):
                job.transform("CSConDa", sampled, root / "assets")


if __name__ == "__main__":
    unittest.main()
