"""First-stage retrieval models and score fusion."""

from ..transformations.retrieval import (
                     ParentResult,
                     TransformationIndex,
                     combine_parent_channels,
                     max_pool_parent_scores,
                     retrieve_transformation,
)
from .bm25 import bm25_scores, bm25_top_scores, tokenize
from .e5 import encode_e5
from .elasticsearch import build_bm25_index, validate_bm25_index
from .fusion import (
                     hybrid_scores,
                     minmax_rows,
                     multi_dense_scores,
                     multi_hybrid_scores,
                     weighted_multi_dense_scores,
                     weighted_multi_hybrid_scores,
)
from .openai import encode_openai
from .pipeline import retrieve
from .presets import PRESETS, EmbeddingContract, contract_from_manifest, resolve_embedding_contract
from .ranking import rankings_from_scores
from .store import (
                     VectorStore,
                     compatible_doc_mapping,
                     create_vector_store,
                     encode_texts,
                     load_vector_store,
                     save_vector_store,
)

__all__ = ["VectorStore", "bm25_scores", "bm25_top_scores", "build_bm25_index", "compatible_doc_mapping",
           "create_vector_store", "encode_e5", "encode_openai", "encode_texts", "hybrid_scores",
           "load_vector_store", "minmax_rows", "multi_dense_scores", "multi_hybrid_scores",
           "rankings_from_scores", "retrieve", "save_vector_store", "tokenize",
           "EmbeddingContract", "PRESETS", "contract_from_manifest", "resolve_embedding_contract",
           "weighted_multi_dense_scores", "weighted_multi_hybrid_scores",
           "validate_bm25_index", "ParentResult", "TransformationIndex",
           "combine_parent_channels", "max_pool_parent_scores", "retrieve_transformation"]
