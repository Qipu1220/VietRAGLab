"""Corpus extraction and grounded-anchor transformation infrastructure."""

from .embeddings import encode_mock
from .models import (
    ExtractionUnit,
    GroundedAnchor,
    IndexRecord,
    SourceDocument,
    SourceReference,
    TransformationResult,
    stable_hash,
)
from .profiles import DATASET_NAMES, DatasetProfile, default_profiles, get_profile
from .protocol import assert_qrels_unchanged, qrels_identity, sources_from_retrieval_dataset, validate_parent_coverage
from .qdrant import fuse_parent_score_rows, qdrant_parent_scores, transformation_collection_name
from .retrieval import (
    ParentResult,
    TransformationIndex,
    combine_parent_channels,
    load_transformation_index,
    max_pool_parent_scores,
    rank_parent_scores,
    retrieve_transformation,
    save_transformation_index,
)
from .runner import MockLLMClient, OpenAIBatchJSONClient, OpenAIJSONClient, TransformationConfig, TransformationRunner
from .serialization import ARMS, build_index_records, build_raw_records, write_transformation_artifacts
from .tokenizer import TiktokenTokenCounter, TokenizerTokenCounter, WhitespaceTokenCounter, split_text_with_context

__all__ = [
    "ARMS", "DATASET_NAMES", "DatasetProfile", "ExtractionUnit", "GroundedAnchor", "IndexRecord",
    "MockLLMClient", "OpenAIBatchJSONClient", "OpenAIJSONClient", "ParentResult", "SourceDocument", "SourceReference",
    "TiktokenTokenCounter", "TokenizerTokenCounter", "TransformationConfig", "TransformationIndex", "TransformationResult",
    "TransformationRunner", "WhitespaceTokenCounter", "build_index_records", "build_raw_records",
    "combine_parent_channels", "default_profiles", "get_profile", "load_transformation_index",
    "fuse_parent_score_rows", "qdrant_parent_scores", "transformation_collection_name",
    "rank_parent_scores",
    "max_pool_parent_scores", "retrieve_transformation", "save_transformation_index",
    "split_text_with_context", "write_transformation_artifacts",
    "stable_hash", "assert_qrels_unchanged", "qrels_identity", "sources_from_retrieval_dataset",
    "validate_parent_coverage", "encode_mock",
]
