"""Parser stage handlers."""

from __future__ import annotations

import argparse
import os

from ..retrieval import (
    PRESETS,
)
from ..transformations import (
    ARMS,
    DATASET_NAMES,
)
from .common import _ks


def _add_transform_source_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dataset", required=True, choices=DATASET_NAMES)
    parser.add_argument("--source", default=None, help="Raw corpus CSV/JSONL; only source fields are read")
    parser.add_argument("--prepared-dataset", default=None, help="Prepared RetrievalDataset from prepare; preserves its deduplicated parent IDs")
    parser.add_argument("--text-col", default="context", help="Raw source text column")
    parser.add_argument("--id-col", default="doc_id", help="Frozen evaluation/source document ID column")
    parser.add_argument("--title-col", default="title", help="Optional title column; pass an empty value to disable")
    parser.add_argument("--metadata-cols", default="", help="Comma-separated allowlisted metadata columns")
    parser.add_argument("--max-sources", type=int, default=None,
                        help="Process only the first N frozen sources for a bounded smoke run")


def _add_raw_dataset_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--csv", required=True, help="Flat CSV/JSONL, or the QA file when --contexts-csv is supplied")
    parser.add_argument("--contexts-csv", default=None, help="Optional independent corpus CSV for QA + corpus datasets")
    parser.add_argument("--question-col", default="question", help="Question column for --contexts-csv mode")
    parser.add_argument("--gold-context-ids-col", default="gold_context_ids", help="JSON-list qrels column for --contexts-csv mode")
    parser.add_argument("--context-id-col", default="context_id", help="Corpus document ID column for --contexts-csv mode")
    parser.add_argument("--context-text-col", default="text", help="Corpus text column for --contexts-csv mode")
    parser.add_argument("--context-title-col", default="title", help="Optional corpus title column for --contexts-csv mode")
    parser.add_argument("--qrels", default=None, help="Optional CSV/JSONL relevance labels")
    parser.add_argument("--qid-col", default="qid")
    parser.add_argument("--docid-col", default="doc_id")
    parser.add_argument("--rel-col", default="rel")
    parser.add_argument("--qrels-qid-col", default=None)
    parser.add_argument("--qrels-docid-col", default=None)
    parser.add_argument("--qrels-rel-col", default=None)
    parser.add_argument("--normalize", action="store_true", help="Opt-in NFKC/lowercase/space normalization")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="VietRAGLab: reproducible Vietnamese retrieval experiments")
    commands = parser.add_subparsers(dest="command", required=True)

    prepare_parser = commands.add_parser("prepare", help="freeze raw rows into a sampled benchmark dataset")
    _add_raw_dataset_options(prepare_parser)
    prepare_parser.add_argument("--max-queries", "--max-samples", dest="max_queries", type=int, default=None)
    prepare_parser.add_argument("--prefer-unique-docs", "--prefer-unique", dest="prefer_unique_docs", action="store_true")
    prepare_parser.add_argument(
        "--retain-corpus", action="store_true",
        help="Keep the complete corpus when sampling queries so existing full-corpus indexes remain valid",
    )
    prepare_parser.add_argument("--seed", "--sample-seed", dest="sample_seed", type=int, default=42)
    prepare_parser.add_argument("--output-dir", required=True)
    prepare_parser.add_argument("--force", action="store_true")

    index_parser = commands.add_parser("index", help="encode the prepared corpus once into a vector store")
    index_parser.add_argument("--dataset-dir", required=True, help="Directory created by viet-rag prepare")
    index_parser.add_argument("--embedding-preset", choices=tuple(PRESETS), default=None)
    index_parser.add_argument("--model", default=None, help="Embedding model identifier; optional with --embedding-preset")
    index_parser.add_argument("--dense-backend", choices=("sentence-transformers", "openai"), default=None)
    index_parser.add_argument("--model-revision", default=None)
    index_parser.add_argument("--code-revision", default=None)
    index_parser.add_argument("--document-prefix", default=None)
    index_parser.add_argument("--embedding-max-length", type=int, default=None)
    index_parser.add_argument("--embedding-long-input-strategy", choices=("error", "right_truncate"), default=None)
    index_parser.add_argument("--batch-size", type=int, default=64)
    index_parser.add_argument("--device", default=None)
    index_parser.add_argument("--openai-api-key-env", default="OPENAI_API_KEY")
    index_parser.add_argument("--elasticsearch-url", default="http://localhost:9200")
    index_parser.add_argument("--elasticsearch-index", required=True, help="Dedicated Elasticsearch index for this frozen corpus")
    index_parser.add_argument("--elasticsearch-api-key-env", default="ELASTICSEARCH_API_KEY")
    index_parser.add_argument("--env-file", default=".env")
    index_parser.add_argument("--embedding-cache-dir", default=".cache/vietraglab/embeddings")
    index_parser.add_argument("--embedding-dimension", type=int, default=None)
    index_parser.add_argument("--openai-max-input-tokens", type=int, default=8192)
    index_parser.add_argument(
        "--openai-long-input-strategy", choices=("error", "right_truncate"), default="error",
        help="Fail on overlong inputs, or explicitly right-truncate them by OpenAI tokens",
    )
    index_parser.add_argument("--openai-max-batch-tokens", type=int, default=300_000)
    index_parser.add_argument("--openai-max-retries", type=int, default=3)
    index_parser.add_argument("--bm25-k1", type=float, default=1.5)
    index_parser.add_argument("--bm25-b", type=float, default=0.75)
    index_parser.add_argument("--output-dir", required=True)
    index_parser.add_argument("--force", action="store_true")

    transform_parser = commands.add_parser("transform", help="extract grounded information and/or anchor questions from a raw corpus")
    _add_transform_source_options(transform_parser)
    transform_parser.add_argument("--arm", choices=ARMS, default="extraction-anchors", help="raw baseline, extraction only, anchors only, or both")
    transform_parser.add_argument("--llm-backend", choices=("mock", "openai"), default="mock")
    transform_parser.add_argument("--model", default=None, help="LLM model; defaults to OPENAI_LLM_MODEL from --env-file")
    transform_parser.add_argument("--openai-api-key-env", default="OPENAI_API_KEY")
    transform_parser.add_argument("--env-file", default=".env")
    transform_parser.add_argument(
        "--temperature", type=float, default=None,
        help="Optional sampling temperature; omit by default for reasoning models that reject this parameter",
    )
    transform_parser.add_argument("--transform-version", default="corpus-transform-v1")
    transform_parser.add_argument("--embedding-limit", type=int, default=512)
    transform_parser.add_argument("--embedding-prefix", default="")
    transform_parser.add_argument("--query-prefix", default="")
    transform_parser.add_argument("--tokenizer-model", default=None, help="Tokenizer used by the selected embedding model; omit for offline whitespace smoke tests")
    transform_parser.add_argument("--tokenizer-backend", choices=("auto", "huggingface", "tiktoken"), default="auto")
    transform_parser.add_argument("--tokenizer-revision", default=None)
    transform_parser.add_argument("--llm-tokenizer-model", default=None)
    transform_parser.add_argument("--llm-tokenizer-revision", default=None)
    transform_parser.add_argument("--special-tokens", type=int, default=0)
    transform_parser.add_argument("--llm-context-limit", type=int, default=32_000)
    transform_parser.add_argument("--llm-prompt-overhead-tokens", type=int, default=1_000)
    transform_parser.add_argument("--max-retries", type=int, default=3)
    transform_parser.add_argument("--max-validation-retries", type=int, default=1,
                                  help="Bounded correction attempts for schema/provenance-invalid LLM output")
    transform_parser.add_argument("--max-consecutive-failures", type=int, default=20,
                                  help="Abort a paid run after this many consecutive failed sources; 0 disables")
    transform_parser.add_argument("--workers", type=int, default=1,
                                  help="Concurrent source requests in realtime mode or concurrent Batch API shards; does not change base token count")
    transform_parser.add_argument("--llm-mode", choices=("realtime", "batch"), default="realtime",
                                  help="Direct Responses API calls or resumable 24-hour Batch API")
    transform_parser.add_argument("--batch-poll-seconds", type=float, default=60.0,
                                  help="Seconds between Batch API status checks")
    transform_parser.add_argument("--batch-state", default=None,
                                  help="Resumable Batch API state JSON; defaults under --cache-dir")
    transform_parser.add_argument("--retry-base-seconds", type=float, default=0.25)
    transform_parser.add_argument("--checkpoint", default=None)
    transform_parser.add_argument("--cache-dir", default=None)
    transform_parser.add_argument("--allow-failures", action="store_true", help="Write a quarantined partial artifact; never treats failures as successful coverage")
    transform_parser.add_argument("--output-dir", default=None)
    transform_parser.add_argument("--force", action="store_true")

    transform_index_parser = commands.add_parser("transform-index", help="embed one transformation representation with the fixed encoder")
    transform_index_parser.add_argument("--run-dir", required=True)
    transform_index_parser.add_argument("--arm", choices=ARMS, required=True)
    transform_index_parser.add_argument("--embedding-preset", choices=tuple(PRESETS), default=None)
    transform_index_parser.add_argument("--model", default=None, help="Embedding model; defaults to OPENAI_EMBEDDING_MODEL from --env-file")
    transform_index_parser.add_argument("--dense-backend", choices=("sentence-transformers", "openai", "mock"), default=None)
    transform_index_parser.add_argument("--model-revision", default=None)
    transform_index_parser.add_argument("--code-revision", default=None)
    transform_index_parser.add_argument("--batch-size", type=int, default=64)
    transform_index_parser.add_argument("--device", default=None)
    transform_index_parser.add_argument("--embedding-cache-dir", default=".cache/vietraglab/embeddings")
    transform_index_parser.add_argument("--embedding-dimension", type=int, default=None)
    transform_index_parser.add_argument("--openai-api-key-env", default="OPENAI_API_KEY")
    transform_index_parser.add_argument("--env-file", default=".env")
    transform_index_parser.add_argument("--openai-max-input-tokens", type=int, default=8192)
    transform_index_parser.add_argument("--openai-max-batch-tokens", type=int, default=300_000)
    transform_index_parser.add_argument("--openai-max-retries", type=int, default=3)
    transform_index_parser.add_argument("--embedding-max-length", type=int, default=None)
    transform_index_parser.add_argument("--embedding-long-input-strategy", choices=("error", "right_truncate"), default="error")
    transform_index_parser.add_argument("--output-dir", required=True)
    transform_index_parser.add_argument("--force", action="store_true")

    transform_rag_parser = commands.add_parser("transform-rag", help="retrieve source evidence through extraction and anchor indexes")
    transform_rag_parser.add_argument("--extraction-index", default=None)
    transform_rag_parser.add_argument("--anchor-index", default=None)
    transform_rag_parser.add_argument("--query-file", required=True, help="One user query per line; benchmark qrels are not read")
    transform_rag_parser.add_argument("--model", default=None)
    transform_rag_parser.add_argument("--dense-backend", choices=("sentence-transformers", "openai", "mock"), default="sentence-transformers")
    transform_rag_parser.add_argument("--batch-size", type=int, default=64)
    transform_rag_parser.add_argument("--device", default=None)
    transform_rag_parser.add_argument("--embedding-cache-dir", default=".cache/vietraglab/embeddings")
    transform_rag_parser.add_argument("--openai-api-key-env", default="OPENAI_API_KEY")
    transform_rag_parser.add_argument("--env-file", default=".env")
    transform_rag_parser.add_argument("--openai-max-input-tokens", type=int, default=8192)
    transform_rag_parser.add_argument("--openai-max-batch-tokens", type=int, default=300_000)
    transform_rag_parser.add_argument("--openai-max-retries", type=int, default=3)
    transform_rag_parser.add_argument("--candidate-k", type=int, default=10)

    transform_eval_parser = commands.add_parser("transform-eval", help="evaluate transformed indexes with frozen questions and qrels")
    transform_eval_parser.add_argument("--dataset", required=True, choices=DATASET_NAMES)
    transform_eval_parser.add_argument("--csv", required=True, help="Frozen QA/corpus CSV; used only for evaluation")
    transform_eval_parser.add_argument("--qrels", default=None, help="Frozen qrels CSV/JSONL; optional for inline qrels")
    transform_eval_parser.add_argument("--contexts-csv", default=None)
    transform_eval_parser.add_argument("--question-col", default="question")
    transform_eval_parser.add_argument("--gold-context-ids-col", default="gold_context_ids")
    transform_eval_parser.add_argument("--context-id-col", default="context_id")
    transform_eval_parser.add_argument("--context-text-col", default="text")
    transform_eval_parser.add_argument("--context-title-col", default="title")
    transform_eval_parser.add_argument("--qid-col", default="qid")
    transform_eval_parser.add_argument("--docid-col", default="doc_id")
    transform_eval_parser.add_argument("--rel-col", default="rel")
    transform_eval_parser.add_argument("--qrels-qid-col", default="query-id")
    transform_eval_parser.add_argument("--qrels-docid-col", default="corpus-id")
    transform_eval_parser.add_argument("--qrels-rel-col", default="score")
    transform_eval_parser.add_argument("--max-queries", type=int, default=None)
    transform_eval_parser.add_argument("--prefer-unique-docs", action="store_true")
    transform_eval_parser.add_argument("--sample-seed", type=int, default=42)
    transform_eval_parser.add_argument(
        "--retain-corpus", action="store_true",
        help="Keep the complete corpus while deterministically sampling evaluation queries",
    )
    transform_eval_parser.add_argument(
        "--query-mode", choices=("original", "reformulated", "bilingual"), default=None,
        help="Query formula mode. 'bilingual' is a deprecated alias for 'reformulated'",
    )
    transform_eval_parser.add_argument(
        "--save-reformulations-file", default=None,
        help="Save generated or cache-reused Vietnamese queries before retrieval",
    )
    transform_rewriting = transform_eval_parser.add_mutually_exclusive_group()
    transform_rewriting.add_argument(
        "--reformulate-model", help="Rewrite every query once in Vietnamese before retrieval",
    )
    transform_rewriting.add_argument(
        "--reformulated-queries-file", default=None,
        help="Reuse a validated query_reformulations.json without calling OpenAI",
    )
    transform_eval_parser.add_argument("--reformulate-api-key-env", default="OPENAI_API_KEY")
    transform_eval_parser.add_argument("--reformulate-batch-size", type=int, default=50)
    transform_eval_parser.add_argument("--reformulate-timeout-seconds", type=float, default=120.0)
    transform_eval_parser.add_argument("--reformulate-max-retries", type=int, default=2)
    transform_eval_parser.add_argument(
        "--reformulation-cache-dir", default=".cache/vietraglab/query-reformulations",
    )
    transform_eval_parser.add_argument("--refresh-reformulation-cache", action="store_true")
    transform_eval_parser.add_argument("--extraction-index", action="append", default=None,
                                       help="Extraction index; repeat in model order for multi-vector fusion")
    transform_eval_parser.add_argument("--anchor-index", action="append", default=None,
                                       help="Anchor index; repeat in the same model order")
    transform_eval_parser.add_argument("--raw-index", action="append", default=None,
                                       help="Full-corpus raw index; repeat in model order for partial-transform fallback")
    transform_eval_parser.add_argument(
        "--allow-partial-transform", action="store_true",
        help=(
            "Evaluate only parents present in extraction/anchor indexes; missing frozen corpus "
            "parents remain unavailable and therefore count as misses"
        ),
    )
    transform_eval_parser.add_argument(
        "--raw-fallback-only", action="store_true",
        help=(
            "Use extraction+anchors for transformed parents and raw vectors only for parents "
            "missing from the transformed subset"
        ),
    )
    transform_eval_parser.add_argument("--dense-weight", action="append", type=float, default=None,
                                       help="One model-space weight; defaults to equal weights")
    transform_eval_parser.add_argument("--raw-weight", type=float, default=0.4)
    transform_eval_parser.add_argument("--extraction-weight", type=float, default=0.3)
    transform_eval_parser.add_argument("--anchor-weight", type=float, default=0.3)
    transform_eval_parser.add_argument("--model", default=None)
    transform_eval_parser.add_argument("--dense-backend", choices=("sentence-transformers", "openai", "mock"), default="sentence-transformers")
    transform_eval_parser.add_argument("--batch-size", type=int, default=64)
    transform_eval_parser.add_argument("--device", default=None)
    transform_eval_parser.add_argument("--embedding-cache-dir", default=".cache/vietraglab/embeddings")
    transform_eval_parser.add_argument("--openai-api-key-env", default="OPENAI_API_KEY")
    transform_eval_parser.add_argument("--env-file", default=".env")
    transform_eval_parser.add_argument("--openai-max-input-tokens", type=int, default=8192)
    transform_eval_parser.add_argument("--openai-max-batch-tokens", type=int, default=300_000)
    transform_eval_parser.add_argument("--openai-max-retries", type=int, default=3)
    transform_eval_parser.add_argument("--candidate-k", type=int, default=100)
    transform_eval_parser.add_argument(
        "--vector-search-backend", choices=("numpy", "qdrant"), default="numpy",
        help="Search transformed units exhaustively with NumPy or by parent group with Qdrant",
    )
    transform_eval_parser.add_argument("--qdrant-url", default=os.environ.get("QDRANT_URL", "http://localhost:6333"))
    transform_eval_parser.add_argument("--qdrant-grpc-port", type=int, default=int(os.environ.get("QDRANT_GRPC_PORT", "6334")))
    transform_eval_parser.add_argument(
        "--qdrant-prefetch-k", type=int, default=500,
        help="Parent groups retained per representation before fusion",
    )
    transform_eval_parser.add_argument("--qdrant-workers", type=int, default=16)
    transform_eval_parser.add_argument("--qdrant-hnsw-ef", type=int, default=128)
    transform_eval_parser.add_argument("--qdrant-exact", action="store_true")
    transform_eval_parser.add_argument(
        "--qdrant-cache-dir", default=".cache/vietraglab/qdrant-search",
        help="Cache grouped parent candidates so dense/hybrid runs reuse the same searches",
    )
    transform_eval_parser.add_argument(
        "--bm25-alpha", type=float, default=None,
        help="Fuse transformed dense scores with local BM25 using this dense-score weight",
    )
    transform_eval_parser.add_argument("--bm25-k1", type=float, default=1.5)
    transform_eval_parser.add_argument("--bm25-b", type=float, default=0.75)
    transform_eval_parser.add_argument("--ks", type=_ks, default=_ks("1,3,5,10,20,50,100"))
    transform_eval_parser.add_argument("--output", default=None)
    transform_eval_parser.add_argument("--run-dir", default=None,
                                       help="Optional retrieval artifact directory consumable by the rerank command")
    transform_eval_parser.add_argument("--force", action="store_true")

    rag_parser = commands.add_parser("rag", help="retrieve and evaluate evidence from an existing vector store")
    rag_parser.add_argument("--index-dir", required=True, help="Directory created by viet-rag index")
    rag_parser.add_argument("--method", choices=("bm25", "dense", "hybrid", "multi-dense", "multi-hybrid"), default="hybrid")
    rag_parser.add_argument("--secondary-index-dir", default=None, help="Legacy second vector space for multi-* methods")
    rag_parser.add_argument("--dense-index-dir", action="append", default=None,
                            help="Additional vector index; repeat for 2- or 4-branch fusion")
    rag_parser.add_argument("--dense-weight", action="append", type=float, default=None,
                            help="One weight per dense index, including --index-dir")
    rag_parser.add_argument("--query-prefix", default=None)
    rag_parser.add_argument("--secondary-query-prefix", default=None)
    rag_parser.add_argument("--batch-size", type=int, default=64)
    rag_parser.add_argument("--device", default=None)
    rag_parser.add_argument("--openai-api-key-env", default=None, help="Optional override; defaults to the key variable recorded at index time")
    rag_parser.add_argument("--alpha", type=float, default=0.7)
    rag_parser.add_argument("--beta", type=float, default=None)
    rag_parser.add_argument("--bm25-k1", type=float, default=1.5)
    rag_parser.add_argument("--bm25-b", type=float, default=0.75)
    rag_parser.add_argument("--bm25-backend", choices=("elasticsearch", "local"), default="elasticsearch")
    rag_parser.add_argument("--elasticsearch-url", default=None, help="Optional URL override; otherwise uses the index manifest")
    rag_parser.add_argument("--elasticsearch-api-key-env", default="ELASTICSEARCH_API_KEY")
    rag_parser.add_argument("--env-file", default=".env")
    rag_parser.add_argument("--embedding-cache-dir", default=".cache/vietraglab/embeddings")
    rag_parser.add_argument("--openai-max-input-tokens", type=int, default=8192)
    rag_parser.add_argument(
        "--openai-long-input-strategy", choices=("error", "right_truncate"), default="error",
    )
    rag_parser.add_argument("--openai-max-batch-tokens", type=int, default=300_000)
    rag_parser.add_argument("--openai-max-retries", type=int, default=3)
    rag_parser.add_argument("--candidate-k", type=int, default=100)
    rag_parser.add_argument("--ks", type=_ks, default=_ks("1,3,5,10,20,50,100"))
    rag_parser.add_argument("--output-dir", required=True)
    rag_parser.add_argument("--force", action="store_true")
    rag_parser.add_argument(
        "--query-mode", choices=("original", "reformulated", "bilingual"), default=None,
        help="Query formula mode. 'bilingual' is a deprecated alias for 'reformulated'",
    )
    rag_parser.add_argument("--save-reformulations-file", default=None, help="Shared output path for newly generated Vietnamese queries")
    rewriting = rag_parser.add_mutually_exclusive_group()
    rewriting.add_argument("--reformulate-model", help="Rewrite each query once in Vietnamese for both dense and BM25")
    rewriting.add_argument("--reformulated-queries-file", help="Reuse a saved query_reformulations.json without calling OpenAI")
    rag_parser.add_argument("--reformulate-api-key-env", default="OPENAI_API_KEY")
    rag_parser.add_argument("--reformulate-batch-size", type=int, default=50)
    rag_parser.add_argument("--reformulate-timeout-seconds", type=float, default=120.0)
    rag_parser.add_argument("--reformulate-max-retries", type=int, default=2)

    reformulate_parser = commands.add_parser("reformulate", help="normalize a query into Vietnamese in one LLM call")
    reformulate_parser.add_argument("--query", required=True)
    reformulate_parser.add_argument("--model", required=True, help="OpenAI model supporting Responses structured output")
    reformulate_parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    reformulate_parser.add_argument("--env-file", default=".env")

    reformulate_dataset_parser = commands.add_parser(
        "reformulate-dataset", help="create or validate one shared Vietnamese query artifact",
    )
    reformulate_dataset_parser.add_argument("--dataset-dir", required=True)
    reformulate_dataset_parser.add_argument("--model", required=True)
    reformulate_dataset_parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    reformulate_dataset_parser.add_argument("--env-file", default=".env")
    reformulate_dataset_parser.add_argument("--batch-size", type=int, default=50)
    reformulate_dataset_parser.add_argument("--timeout-seconds", type=float, default=120.0)
    reformulate_dataset_parser.add_argument("--max-retries", type=int, default=2)
    reformulate_dataset_parser.add_argument(
        "--cache-dir", default=".cache/vietraglab/query-reformulations",
        help="Content-addressed cache shared by datasets, methods and experiment roots",
    )
    reformulate_dataset_parser.add_argument(
        "--refresh-cache", action="store_true",
        help="Call the LLM again and replace the matching cached reformulation",
    )
    reformulate_dataset_parser.add_argument("--output", required=True)

    rerank_parser = commands.add_parser("rerank", help="rerank an existing retrieval artifact")
    rerank_parser.add_argument("--run-dir", required=True)
    rerank_parser.add_argument("--backend", choices=("cohere", "nemotron", "qwen3"), default="cohere")
    rerank_parser.add_argument("--model", default=None, help="Defaults to the selected backend's canonical model")
    rerank_parser.add_argument("--revision", default=None, help="Optional Hugging Face model revision")
    rerank_parser.add_argument("--device", default=None, help="Local model device, for example cuda:0 or cpu")
    rerank_parser.add_argument("--dtype", choices=("auto", "float32", "float16", "bfloat16"), default="auto")
    rerank_parser.add_argument("--batch-size", type=int, default=8)
    rerank_parser.add_argument("--max-length", type=int, default=8192)
    rerank_parser.add_argument("--instruction", default=None, help="Optional Qwen3 retrieval instruction")
    rerank_parser.add_argument("--top-k", type=int, default=50)
    credentials = rerank_parser.add_mutually_exclusive_group()
    credentials.add_argument("--api-key-env", default=None, help="Use one named environment key instead of round-robin")
    credentials.add_argument("--api-keys-file", default="secrets/cohere.txt", help="Round-robin key file, one key per line (default: secrets/cohere.txt)")
    rerank_parser.add_argument("--env-file", default=".env", help="Optional dotenv-style file; its value is never logged")
    rerank_parser.add_argument("--window-words", type=int, default=0)
    rerank_parser.add_argument("--window-overlap", type=int, default=64)
    rerank_parser.add_argument("--max-windows", type=int, default=8)
    rerank_parser.add_argument("--max-rate-limit-retries", type=int, default=60)
    rerank_parser.add_argument("--max-transient-retries", type=int, default=8,
                               help="Retries for connection resets, timeouts, and HTTP 5xx failures")
    rerank_parser.add_argument("--rate-limit-backoff-seconds", type=float, default=30.0)
    rerank_parser.add_argument("--rate-limit-max-backoff-seconds", type=float, default=300.0)
    rerank_parser.add_argument("--ks", type=_ks, default=_ks("1,3,5,10,20,50,100"))
    rerank_parser.add_argument("--bootstrap-samples", type=int, default=10_000)
    rerank_parser.add_argument("--seed", type=int, default=42)
    rerank_parser.add_argument("--output-dir", default=None)
    rerank_parser.add_argument("--force", action="store_true")
    return parser.parse_args()
