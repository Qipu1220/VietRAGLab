import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from vietraglab.data import RetrievalDataset
from vietraglab.retrieval import (
    PRESETS,
    VectorStore,
    contract_from_manifest,
    load_vector_store,
    save_vector_store,
)
from vietraglab.retrieval.e5 import encode_e5
from vietraglab.retrieval.store import _cache_key, encode_texts


class EmbeddingPresetTests(unittest.TestCase):
    def test_new_presets_have_distinct_query_document_contracts(self):
        aiteamvn = PRESETS["aiteamvn"]
        self.assertEqual(aiteamvn.model_id, "AITeamVN/Vietnamese_Embedding_v2")
        self.assertEqual(aiteamvn.query_prefix, "")
        self.assertEqual(aiteamvn.document_prefix, "")
        self.assertEqual(aiteamvn.dimension, 1024)
        self.assertEqual(aiteamvn.max_length, 2048)
        self.assertNotIn("query: ", (aiteamvn.query_prefix, aiteamvn.document_prefix))

        jina = PRESETS["jina"]
        self.assertTrue(jina.trust_remote_code)
        self.assertEqual(jina.query_task, "retrieval.query")
        self.assertEqual(jina.document_task, "retrieval.passage")
        self.assertEqual(jina.query_prompt_name, "retrieval.query")
        self.assertEqual(jina.document_prompt_name, "retrieval.passage")
        self.assertNotEqual(jina.revision, jina.code_revision)
        self.assertEqual(jina.code_repository, "jinaai/xlm-roberta-flash-implementation")

    def test_jina_sentence_transformers_receives_task_and_prompt(self):
        class Tokenizer:
            def __call__(self, text, **kwargs):
                ids = list(range(len(text.split()) or 1))
                if kwargs.get("truncation"):
                    ids = ids[:kwargs["max_length"]]
                return {"input_ids": ids}

            def decode(self, ids, **kwargs):
                return " ".join("x" for _ in ids)

        class Model:
            max_seq_length = 8192
            prompts = {"retrieval.query": "Represent query: ", "retrieval.passage": "Represent passage: "}
            tokenizer = Tokenizer()

            def __getitem__(self, index):
                inner = type("Inner", (), {})
                inner.__module__ = (
                    "transformers_modules.jinaai.xlm_roberta_flash_implementation."
                    + PRESETS["jina"].code_revision + ".modeling_lora"
                )
                return SimpleNamespace(auto_model=inner())

            def encode(self, texts, **kwargs):
                self.called = kwargs
                return np.ones((len(texts), 1024), dtype=np.float32)

        model = Model()

        def factory(*args, **kwargs):
            return model

        module = SimpleNamespace(SentenceTransformer=factory)
        with patch.dict(sys.modules, {"sentence_transformers": module}), patch(
            "vietraglab.retrieval.e5._hydrate_pinned_remote_code",
        ) as hydrate:
            vectors, usage = encode_e5(
                ["xin chào"], model_name=PRESETS["jina"].model_id,
                batch_size=1, device="cpu", dimension=1024,
                revision=PRESETS["jina"].revision,
                code_revision=PRESETS["jina"].code_revision,
                code_repository=PRESETS["jina"].code_repository,
                trust_remote_code=True, task="retrieval.query",
                prompt_name="retrieval.query", max_length=8192,
            )
        hydrate.assert_called_once_with(
            PRESETS["jina"].code_repository, PRESETS["jina"].code_revision,
        )
        self.assertEqual(vectors.shape, (1, 1024))
        self.assertEqual(model.called["task"], "retrieval.query")
        self.assertEqual(model.called["prompt_name"], "retrieval.query")
        self.assertEqual(usage["truncated_inputs"], 0)

    def test_jina_role_is_applied_at_index_and_query_time(self):
        captured = []

        def fake_encode(texts, **kwargs):
            captured.append(kwargs)
            return np.ones((len(texts), 1024), dtype=np.float32), {}

        with patch("vietraglab.retrieval.store.encode_e5", side_effect=fake_encode):
            for role in ("document", "query"):
                encode_texts(
                    ["văn bản"], model_name=PRESETS["jina"].model_id,
                    backend="sentence-transformers", batch_size=1,
                    contract=PRESETS["jina"], role=role,
                )
        self.assertEqual(captured[0]["task"], "retrieval.passage")
        self.assertEqual(captured[0]["prompt_name"], "retrieval.passage")
        self.assertEqual(captured[1]["task"], "retrieval.query")
        self.assertEqual(captured[1]["prompt_name"], "retrieval.query")

    def test_local_truncation_checks_decoded_model_input_before_encoding(self):
        class Tokenizer:
            def __call__(self, text, **kwargs):
                size = (int(text.split("-")[1]) + 1 if text.startswith("decoded-") else 8) if text else 0
                ids = list(range(size))
                if kwargs.get("truncation"):
                    ids = ids[:kwargs["max_length"]]
                if kwargs.get("add_special_tokens"):
                    ids += [-1, -2]
                return {"input_ids": ids}

            def decode(self, ids, **kwargs):
                return f"decoded-{len(ids)}"

        class Model:
            max_seq_length = 6
            prompts = {}
            tokenizer = Tokenizer()

            def encode(self, texts, **kwargs):
                self.inputs = texts
                self.kwargs = kwargs
                return np.ones((len(texts), 2), dtype=np.float32)

        model = Model()
        with patch.dict(sys.modules, {"sentence_transformers": SimpleNamespace(
            SentenceTransformer=lambda *args, **kwargs: model,
        )}):
            _, usage = encode_e5(["source"], model_name="m", batch_size=1, device="cpu",
                                dimension=2, max_length=6, long_input_strategy="right_truncate")
        self.assertEqual(model.inputs, ["decoded-3"])
        self.assertEqual(usage["max_tokens_after"], 6)
        self.assertEqual(usage["truncated_inputs"], 1)

    def test_cache_separates_revision_role_task_and_max_length(self):
        base = dict(texts=["same"], backend="sentence-transformers", model_name="m",
                    prefix="", dimension=1024)
        keys = {
            _cache_key(**base, revision="a", role="query", task="retrieval.query", max_length=512)[0],
            _cache_key(**base, revision="b", role="query", task="retrieval.query", max_length=512)[0],
            _cache_key(**base, revision="a", role="document", task="retrieval.passage", max_length=512)[0],
            _cache_key(**base, revision="a", role="query", task="retrieval.query", max_length=1024)[0],
        }
        self.assertEqual(len(keys), 4)
        self.assertNotEqual(_cache_key(**base)[0], _cache_key(**base, cpu_attention_backend="torch-sdpa-v1")[0])

    def test_v2_manifest_round_trip_and_v1_legacy_defaults(self):
        dataset = RetrievalDataset(["q"], ["d"], [[0]], ["q0"], ["d0"])
        store = VectorStore(dataset, np.ones((1, 1024), dtype=np.float32), {
            "model_name": PRESETS["aiteamvn"].model_id,
            "dense_backend": "sentence-transformers", "dimension": 1024,
            "embedding_contract": PRESETS["aiteamvn"].to_dict(),
        })
        with tempfile.TemporaryDirectory() as directory:
            save_vector_store(store, directory)
            loaded = load_vector_store(directory)
            self.assertEqual(contract_from_manifest(loaded.metadata), PRESETS["aiteamvn"])
            manifest_path = Path(directory) / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest.pop("embedding_contract")
            manifest["version"] = 1
            manifest["document_prefix"] = "passage: "
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            legacy = load_vector_store(directory)
            self.assertEqual(contract_from_manifest(legacy.metadata).preset, "legacy")
            self.assertEqual(contract_from_manifest(legacy.metadata).document_prefix, "passage: ")


if __name__ == "__main__":
    unittest.main()
