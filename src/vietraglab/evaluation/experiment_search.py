"""Offline search adapters over explicitly bound, validated frozen assets."""

import hashlib
import json
from pathlib import Path

import numpy as np

from ..data import dataset_fingerprints, load_prepared_dataset
from ..query_formula.reformulation import load_reformulations
from ..retrieval.fusion import hybrid_scores
from ..retrieval.lexical_index import LexicalIndex
from ..transformations.models import stable_hash
from ..transformations.retrieval import (
    combine_parent_channels,
    load_transformation_index,
    max_pool_parent_scores,
    rank_parent_scores,
)

MODEL_IDS = {
    "e5": "intfloat/multilingual-e5-large", "openai": "text-embedding-3-large",
    "aiteamvn": "AITeamVN/Vietnamese_Embedding_v2", "jina": "jinaai/jina-embeddings-v3",
    "bge-m3": "BAAI/bge-m3", "embeddinggemma": "google/EmbeddingGemma-300m",
    "snowflake": "Snowflake/snowflake-arctic-embed-l-v2.0",
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def reciprocal_rank_scores(dense, lexical, *, depth=100, constant=60):
    if dense.shape != lexical.shape or depth <= 0 or constant <= 0:
        raise ValueError("invalid RRF inputs")
    result = np.full_like(dense, -np.inf, dtype=np.float64)
    for channel in (dense, lexical):
        for qi, row in enumerate(channel):
            positions = [int(i) for i in np.argsort(-row, kind="stable") if np.isfinite(row[i])][:depth]
            for rank, i in enumerate(positions, 1):
                if not np.isfinite(result[qi, i]):
                    result[qi, i] = 0
                result[qi, i] += 1 / (constant + rank)
    return result


class FrozenSearch:
    """Cached query vectors only: no inference, refresh, network or reranking."""

    def __init__(self, binding: dict):
        self.binding = binding
        self.dataset, self.dataset_metadata = load_prepared_dataset(binding["prepared_dataset"])
        self.identity = dataset_fingerprints(self.dataset)
        declared = binding.get("dataset_identity")
        if declared != self.identity:
            raise ValueError("binding must declare the exact frozen dataset/corpus hashes")
        if not binding.get("scope"):
            raise ValueError("binding must explicitly declare full/sample corpus and query scope")
        self.questions = {"original": self.dataset.questions}
        self.reformulation = None
        self.indexes, self.vectors, self.lexical = {}, {}, {}
        self.parent_scores, self.lexical_scores = {}, {}
        self.input_hashes = {}

    def input_digest(self, path):
        path = Path(path)
        stat = path.stat()
        stamp = (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino)
        previous = self.input_hashes.get(str(path))
        if previous is not None:
            if previous[0] != stamp:
                raise ValueError(f"frozen input changed while loaded: {path}")
            return previous[1]
        value = sha256(path)
        self.input_hashes[str(path)] = (stamp, value)
        return value

    def queries(self, mode):
        if mode not in self.questions:
            payload = load_reformulations(
                self.binding["reformulations"], self.dataset.questions,
                self.dataset.qids, dataset_identity=self.identity)
            self.questions["reformulated"] = [q["vietnamese_query"] for q in payload["queries"]]
            self.reformulation = payload["metadata"]
        return self.questions[mode]

    def index(self, model, arm):
        key = (model, arm)
        if key in self.indexes:
            return self.indexes[key]
        path = Path(self.binding["indexes"][model][arm])
        metadata = json.loads((path / "manifest.json").read_text())
        if arm == "raw" and (path / "records.json").exists() and not (path / "artifact.json.gz").exists():
            if metadata.get("dataset_identity") != self.identity:
                raise ValueError("raw index has a different frozen dataset/corpus")
            records = json.loads((path / "records.json").read_text())
            parents = [r["parent_doc_id"] for r in records]
            if len(parents) != len(self.dataset.doc_ids) or set(parents) != set(self.dataset.doc_ids):
                raise ValueError("raw index must contain exactly one record per frozen parent")
            vectors = np.load(path / "embeddings.npy", allow_pickle=False)
            positions = {parent: i for i, parent in enumerate(parents)}
            vectors = vectors[[positions[p] for p in self.dataset.doc_ids]]
            loaded = (vectors, None, metadata)
        else:
            index = load_transformation_index(path)
            expected_channel = "anchor" if arm == "anchors" else arm
            if any(record.channel != expected_channel for record in index.records):
                raise ValueError("index records belong to a different representation")
            if set(index.sources) != set(self.dataset.doc_ids):
                raise ValueError("index source catalog differs from frozen corpus")
            for parent, text in zip(self.dataset.doc_ids, self.dataset.contexts):
                if index.sources[parent].text != text:
                    raise ValueError("index source text differs from frozen corpus")
            loaded = (index.embeddings, index.records, metadata)
        contract = metadata.get("embedding_contract") or {}
        required = self.binding.get("required_transform_validation")
        if arm != "raw" and required:
            token = metadata.get("token_budget_validation", {})
            provenance = metadata.get("source_metadata", {})
            if token.get("version") != "actual-encoder-no-loss-v1" or token.get("overlong_records") != 0 or contract.get("long_input_strategy") != "error":
                raise ValueError("transformed index lacks actual-encoder no-loss validation")
            records = loaded[1]
            if token.get("model") != contract.get("model_id") or token.get("records") != len(records) or token.get("texts_sha256") != stable_hash([r.embedding_text for r in records]):
                raise ValueError("token validation does not describe these transformed inputs")
            missing = set(self.dataset.doc_ids) - {r.parent_doc_id for r in records}
            if required.get("corpus_output_policy"):
                if (provenance.get("corpus_output_policy") != required["corpus_output_policy"]
                        or set(provenance.get("missing_representation_parents", {}).get(arm, [])) != missing):
                    raise ValueError("model-output representation gaps lack exact provenance")
            elif missing:
                raise ValueError("transformed representation does not cover every frozen parent")
            if provenance.get("factual_validation_version") != required["factual_validation_version"]:
                raise ValueError("transformed index lacks required factual validation")
            if required.get("numeric_coverage_policy") and provenance.get("numeric_coverage_policy") != required["numeric_coverage_policy"]:
                raise ValueError("transformed index lacks required parent numeric coverage policy")
            audit_path = metadata.get("factual_audit_path")
            if not audit_path or sha256(audit_path) != metadata.get("factual_audit_sha256"):
                raise ValueError("transformed factual-audit evidence changed or is missing")
            audit = json.loads(Path(audit_path).read_text())
            if audit["contract"]["version"] != required["audit_version"] or set(audit["identities"]) != set(self.dataset.doc_ids):
                raise ValueError("transformed factual audit does not cover every frozen parent")
            for parent, text in zip(self.dataset.doc_ids, self.dataset.contexts):
                if audit["identities"][parent].get("source_hash") != hashlib.sha256(text.encode()).hexdigest():
                    raise ValueError("factual audit refers to different source content")
        if contract.get("model_id") != MODEL_IDS[model] or not contract.get("normalize"):
            raise ValueError("index requires an explicit matching normalized embedding contract")
        vectors = loaded[0]
        if vectors.ndim != 2 or not np.isfinite(vectors).all():
            raise ValueError("invalid index vectors")
        if contract.get("dimension") is not None and vectors.shape[1] != contract["dimension"]:
            raise ValueError("index dimension differs from embedding contract")
        if len(vectors) and not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4):
            raise ValueError("index vectors are not normalized")
        self.indexes[key] = loaded
        return loaded

    def query_vectors(self, model, mode, contract, dimension):
        key = (model, mode)
        binding = self.binding["query_vectors"][mode][model]
        metadata = json.loads(Path(binding["metadata"]).read_text())
        config = metadata["configuration"]
        query_contract = self.binding.get("query_encoding_contracts", {}).get(model, contract)
        questions = self.queries(mode)
        if config.get("role") != "query" or config.get("model") != MODEL_IDS[model]:
            raise ValueError("query cache has a different role/model")
        if config.get("text_sha256") != [hashlib.sha256(q.encode()).hexdigest() for q in questions]:
            raise ValueError("query cache text/order differs from frozen queries")
        for cache_key, index_key in (
            ("prefix", "query_prefix"), ("task", "query_task"), ("prompt_name", "query_prompt_name"),
            ("revision", "revision"), ("code_revision", "code_revision"),
            ("max_length", "max_length"), ("backend", "backend"),
            ("long_input_strategy", "long_input_strategy"),
        ):
            if config.get(cache_key) != query_contract.get(index_key):
                raise ValueError(f"query/index embedding contract mismatch: {cache_key}")
            if index_key != "long_input_strategy" and query_contract.get(index_key) != contract.get(index_key):
                raise ValueError(f"query/document embedding space differs: {index_key}")
        if key not in self.vectors:
            vectors = np.load(binding["vectors"], allow_pickle=False)
            if vectors.shape != (len(questions), dimension) or not np.isfinite(vectors).all():
                raise ValueError("query cache has invalid shape/values")
            if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4):
                raise ValueError("query vectors are not normalized")
            self.vectors[key] = vectors
        return self.vectors[key]

    def prepare(self, row, protocol):
        self.queries(row["query_mode"])
        evidence = {self.binding["prepared_dataset"]: self.input_digest(self.binding["prepared_dataset"])}
        if row["query_mode"] == "reformulated":
            path = self.binding["reformulations"]
            evidence[path] = self.input_digest(path)
        for model in row["models"]:
            first_contract = None
            transformed_metadata = None
            for arm in row["representations"]:
                vectors, _, meta = self.index(model, arm)
                contract = meta["embedding_contract"]
                def comparable(value):
                    return {k: v for k, v in value.items()
                        if k != "long_input_strategy" or model not in self.binding.get("query_encoding_contracts", {})}
                if first_contract is not None and comparable(contract) != comparable(first_contract):
                    raise ValueError("representation indexes have different embedding contracts")
                # Raw and derived indexes have different serialization/transform
                # fingerprints by design. Their frozen sources were checked by
                # index(); E/A must still belong to the same transformation.
                if arm != "raw" and transformed_metadata is not None:
                    for key in ("source_fingerprint", "transform_fingerprint", "serialization_version", "normalization"):
                        if meta.get(key) != transformed_metadata.get(key):
                            raise ValueError(f"representation source/serialization mismatch: {key}")
                first_contract = contract
                if arm != "raw":
                    transformed_metadata = meta
                self.query_vectors(model, row["query_mode"], contract, vectors.shape[1])
                path = Path(self.binding["indexes"][model][arm])
                for name in ("manifest.json", "embeddings.npy", "records.json", "records.jsonl", "sources.json.gz"):
                    if (path / name).exists():
                        evidence[str(path / name)] = self.input_digest(path / name)
                if meta.get("factual_audit_path"):
                    evidence[meta["factual_audit_path"]] = self.input_digest(meta["factual_audit_path"])
            binding = self.binding["query_vectors"][row["query_mode"]][model]
            for path in binding.values():
                evidence[path] = self.input_digest(path)
        if row["lexical"] and row["lexical"] not in self.lexical:
            self.lexical[row["lexical"]] = LexicalIndex(
                self.dataset.contexts, kind=row["lexical"], k1=protocol["bm25_k1"], b=protocol["bm25_b"])
        return evidence

    def atomic_dense_scores(self, qi, model, arm, mode):
        vectors, records, _ = self.indexes[model, arm]
        query = self.vectors[model, mode][qi:qi + 1]
        scores = query @ vectors.T
        if records is not None:
            _, scores, _ = max_pool_parent_scores(scores, records, source_order=self.dataset.doc_ids)
        return scores

    def prepare_score_cache(self, row, protocol, directory, evidence, progress=lambda done, total: None):
        from .benchmark_timing import environment
        from .score_cache import ScoreCache

        cache = ScoreCache(directory)
        code_root = Path(__file__).resolve().parents[1]
        base = {"dataset_identity": self.identity, "qids": self.dataset.qids,
                "parents": self.dataset.doc_ids, "query_mode": row["query_mode"],
                "backend": "numpy-exhaustive", "environment": environment(),
                "prepared_dataset_sha256": evidence[self.binding["prepared_dataset"]],
                "reformulations_sha256": evidence.get(self.binding.get("reformulations")),
                "source_hashes": {p: sha256(code_root / p) for p in (
                    "evaluation/experiment_search.py", "evaluation/score_cache.py",
                    "transformations/retrieval.py", "retrieval/lexical_index.py", "retrieval/bm25.py")}}
        stats = {}
        for model in row["models"]:
            for arm in row["representations"]:
                key = (model, arm, row["query_mode"])
                path = Path(self.binding["indexes"][model][arm])
                query_files = self.binding["query_vectors"][row["query_mode"]][model].values()
                identity = {**base, "model": model, "arm": arm,
                            "inputs": {p: h for p, h in evidence.items()
                                       if Path(p).parent == path or p in query_files}}
                reused = key in self.parent_scores
                if not reused:
                    scores, info = cache.get_or_build(identity, (len(self.dataset.qids), len(self.dataset.doc_ids)),
                        lambda qi: self.atomic_dense_scores(qi, model, arm, row["query_mode"]), progress)
                    self.parent_scores[key] = scores, info
                stats[f"{model}/{arm}"] = {**self.parent_scores[key][1], "memory_reuse": reused}
        if row["lexical"]:
            key = (row["lexical"], row["query_mode"])
            identity = {**base, "lexical": row["lexical"], "k1": protocol["bm25_k1"], "b": protocol["bm25_b"]}
            reused = key in self.lexical_scores
            if not reused:
                scores, info = cache.get_or_build(identity, (len(self.dataset.qids), len(self.dataset.doc_ids)),
                    lambda qi: self.lexical[row["lexical"]].score(self.questions[row["query_mode"]][qi]), progress)
                self.lexical_scores[key] = scores, info
            stats[row["lexical"]] = {**self.lexical_scores[key][1], "memory_reuse": reused}
        return stats

    def search(self, qi, row, protocol):
        parents = self.dataset.doc_ids
        models = {}
        use_scores = protocol["measurement_kind"] == "cached-score-fusion"
        for model in row["models"]:
            arms = {}
            for arm in row["representations"]:
                scores = (self.parent_scores[model, arm, row["query_mode"]][0][qi:qi + 1] if use_scores else
                          self.atomic_dense_scores(qi, model, arm, row["query_mode"]))
                arms[arm] = (parents, scores)
            if len(arms) == 1:
                models[model] = next(iter(arms.values()))
            else:
                models[model] = combine_parent_channels(arms, weights=row["representation_weights"])
        dense = (next(iter(models.values()))[1] if len(models) == 1 else
                 combine_parent_channels(models, weights=dict(zip(row["models"], row["model_weights"])))[1]
                 if models else None)
        lexical = ((self.lexical_scores[row["lexical"], row["query_mode"]][0][qi:qi + 1] if use_scores else
                    self.lexical[row["lexical"]].score(self.questions[row["query_mode"]][qi]))
                   if row["lexical"] else None)
        if dense is None:
            fused = lexical
        elif lexical is None:
            fused = dense
        elif row["fusion"] == "rrf":
            fused = reciprocal_rank_scores(dense, lexical, depth=protocol["rrf_depth"],
                                           constant=protocol["rrf_constant"])
        elif np.isfinite(dense).all():
            fused = hybrid_scores(dense, lexical, alpha=row["dense_weight"])
        else:
            _, fused = combine_parent_channels(
                {"dense": (parents, dense), "lexical": (parents, lexical)},
                weights={"dense": row["dense_weight"], "lexical": 1 - row["dense_weight"]})
        ranks = [int(i) for i in rank_parent_scores(parents, fused, protocol["candidate_k"])[0]]
        return ranks, [float(fused[0, i]) for i in ranks]
