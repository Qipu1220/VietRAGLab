DATASET ?= csconda
CSV ?= eval/datasets/CSConDa.csv
QA_CSV ?=
CONTEXTS_CSV ?=
CONTEXT_ID_COL ?= context_id
CONTEXT_TEXT_COL ?= text
CONTEXT_TITLE_COL ?= title
GOLD_CONTEXT_IDS_COL ?= gold_context_ids
EXPERIMENT ?= e5-v1
ROOT ?= eval/outputs/docker/$(DATASET)/$(EXPERIMENT)
DATASET_DIR ?= $(ROOT)/dataset
INDEX_DIR ?= $(ROOT)/index
OPENAI_INDEX_DIR ?= $(ROOT)/index-openai
RUNS_DIR ?= $(ROOT)/runs
RUN_DIR ?= $(RUNS_DIR)/multi-hybrid$(RUN_SUFFIX)
ES_INDEX ?= vietraglab-$(DATASET)-$(EXPERIMENT)

MAX_QUERIES ?= 1000
SEED ?= 42
MODEL ?= intfloat/multilingual-e5-large
BACKEND ?= sentence-transformers
DOCUMENT_PREFIX ?= $(if $(filter openai,$(BACKEND)),,passage: )
QUERY_PREFIX ?= $(if $(filter openai,$(BACKEND)),,query: )
BATCH_SIZE ?= 16
CANDIDATE_K ?= 100
KS ?= 1,3,5,10,20,50,100
ALPHA ?= 0.7
BETA ?= 0.5

# Canonical workflow switches. "bilingual" remains a deprecated alias for
# "reformulated" so old runner commands still resolve to the new protocol.
FORMULA_MODE ?= reformulated
RERANK_MODE ?= none

TOP_K ?= 50
RERANK_MODEL ?= rerank-v4.0-pro
RERANK_BACKEND ?= cohere
NEMOTRON_MODEL ?= nvidia/llama-nemotron-rerank-1b-v2
QWEN3_MODEL ?= Qwen/Qwen3-Reranker-0.6B
LOCAL_RERANK_DEVICE ?=
LOCAL_RERANK_REVISION ?=
LOCAL_RERANK_DTYPE ?= auto
LOCAL_RERANK_BATCH_SIZE ?= 8
NEMOTRON_MAX_LENGTH ?= 8192
QWEN3_MAX_LENGTH ?= 8192
QWEN3_INSTRUCTION ?= Given a web search query, retrieve relevant passages that answer the query
KEYS_FILE ?= secrets/cohere.txt
BOOTSTRAP_SAMPLES ?= 10000
WINDOW_WORDS ?= 0
WINDOW_OVERLAP ?= 64
MAX_WINDOWS ?= 8
RERANK_MAX_RATE_LIMIT_RETRIES ?= 60
RERANK_MAX_TRANSIENT_RETRIES ?= 8
RERANK_BACKOFF_SECONDS ?= 30
RERANK_MAX_BACKOFF_SECONDS ?= 300

OPENAI_LLM_MODEL ?=
OPENAI_EMBEDDING_MODEL ?= text-embedding-3-large
EMBEDDING_CACHE_DIR ?= .cache/vietraglab/embeddings
OPENAI_MAX_INPUT_TOKENS ?= 8192
OPENAI_LONG_INPUT_STRATEGY ?= error
REFORMULATE_API_KEY_ENV ?= OPENAI_API_KEY
REFORMULATE_BATCH_SIZE ?= 50
REFORMULATE_TIMEOUT_SECONDS ?= 120
REFORMULATE_MAX_RETRIES ?= 2
REFORMULATION_CACHE_DIR ?= .cache/vietraglab/query-reformulations
REFORMULATION_REFRESH ?= 0
SHARED_REWRITES ?= $(ROOT)/reformulations/query_reformulations.json

QRELS ?=
QID_COL ?= qid
QRELS_QID_COL ?= query-id
QRELS_DOCID_COL ?= corpus-id
QRELS_REL_COL ?= score
MULTI_CONFIG ?= eval/configs/benchmark.multi-vector.example.json
MULTI_ALL_CONFIG ?= eval/configs/benchmark.multi-vector.all.json
FORCE ?= 0
VERIFY_SECONDARY_INDEX ?=

# Full Docker transformation protocol for the real ZaloLegalQA corpus. The
# source and qrels remain the frozen files under eval/datasets; only generated
# transformation/index/metric artifacts go under eval/outputs.
ZALO_DATASET ?= ZaloLegalQA
ZALO_ROOT ?= eval/outputs/docker/$(ZALO_DATASET)
ZALO_TRANSFORM_DIR ?= $(ZALO_ROOT)/transform
ZALO_INDEX_EXTRACTION_DIR ?= $(ZALO_ROOT)/index-extraction
ZALO_INDEX_ANCHORS_DIR ?= $(ZALO_ROOT)/index-anchors
ZALO_METRICS ?= $(ZALO_ROOT)/metrics-extraction-anchors.json
ZALO_LOG ?= $(ZALO_ROOT)/pipeline.log
ZALO_RUN_DIR ?= $(ZALO_ROOT)/runs/extraction-anchors
ZALO_CONTAINER_RUN_DIR ?= $(ZALO_CONTAINER_ROOT)/runs/extraction-anchors
ZALO_RERANK_LOG ?= $(ZALO_ROOT)/pipeline-rerank-cohere.log
ZALO_RERANK_TMUX_SESSION ?= vietraglab-zalo-rerank-cohere
ZALO_CONTAINER_ROOT ?= /app/eval/outputs/docker/$(ZALO_DATASET)
ZALO_TMUX_SESSION ?= vietraglab-zalo-transform
ZALO_ATTACH_TARGET ?= zalo-transform-eval-attach
ZALO_LLM_MODE ?= realtime
ZALO_WORKERS ?= 4
ZALO_BATCH_POLL_SECONDS ?= 60
ZALO_MAX_VALIDATION_RETRIES ?= 2
ZALO_MULTI_ROOT ?= $(ZALO_ROOT)/transformed-multi
ZALO_MULTI_CONTAINER_ROOT ?= $(ZALO_CONTAINER_ROOT)/transformed-multi
ZALO_LOCAL_EMBED_BATCH_SIZE ?= 8
ZALO_LOCAL_EMBED_DEVICE ?= cpu
ZALO_AITEAM_JINA_RUN ?= $(ZALO_MULTI_CONTAINER_ROOT)/runs/aiteamvn-jina-multi-dense
ZALO_ALL_MODELS_RUN ?= $(ZALO_MULTI_CONTAINER_ROOT)/runs/all-models-multi-dense
ZALO_MULTI_RERANK_LOG ?= $(ZALO_MULTI_ROOT)/pipeline-cohere.log
ZALO_MULTI_TMUX_SESSION ?= vietraglab-zalo-transformed-multi-cohere
VIXSTORY_DATASET ?= VixSTORY
VIXSTORY_ROOT ?= eval/outputs/docker/$(VIXSTORY_DATASET)
VIXSTORY_CONTAINER_ROOT ?= /app/eval/outputs/docker/$(VIXSTORY_DATASET)
VIXSTORY_PARTIAL_TRANSFORM ?= $(VIXSTORY_ROOT)/transform-over-512
VIXSTORY_RAW_TRANSFORM ?= $(VIXSTORY_ROOT)/raw-all
VIXSTORY_MIXED_ROOT ?= eval/outputs/docker/$(VIXSTORY_DATASET)-mixed-multi
VIXSTORY_MIXED_CONTAINER_ROOT ?= /app/eval/outputs/docker/$(VIXSTORY_DATASET)-mixed-multi
VIXSTORY_REFORMULATIONS ?= $(VIXSTORY_MIXED_CONTAINER_ROOT)/reformulations/query_reformulations.json
VIXSTORY_EMBED_BATCH_SIZE ?= 8
VIXSTORY_EMBED_DEVICE ?= cpu
VIXSTORY_RETRIEVAL_TMUX_SESSION ?= vietraglab-vixstory-mixed-retrieval
VIXSTORY_RETRIEVAL_LOG ?= $(VIXSTORY_MIXED_ROOT)/pipeline-retrieval.log
VLOGQA_REFORMULATED_ROOT ?= eval/outputs/docker/VlogQA/transformed-retrieval
VLOGQA_CONTAINER_ROOT ?= /app/eval/outputs/docker/VlogQA/transformed-retrieval
VLOGQA_DATASET_CONTAINER_DIR ?= /app/eval/outputs/docker/VlogQA/dataset
VLOGQA_TRANSFORM_CONTAINER_DIR ?= /app/eval/outputs/docker/VlogQA/transform
VLOGQA_INDEXES_CONTAINER_DIR ?= $(VLOGQA_CONTAINER_ROOT)/indexes
VLOGQA_MAX_QUERIES ?=
VLOGQA_SAMPLE_SEED ?= 42
VLOGQA_REFORMULATION_SOURCE ?=
VLOGQA_REFORMULATED_TMUX_SESSION ?= vietraglab-vlogqa-qdrant-reformulated
RUN_STATUS_ROOT ?= $(ZALO_MULTI_ROOT)
RUN_STATUS_INTERVAL ?= 5
RUN_STATUS_RERANK_LABEL ?=
ZALO_FORCE_ARG = $(if $(filter 1,$(FORCE)),--force,)

empty :=
space := $(empty) $(empty)
comma := ,
CANONICAL_FORMULA_MODE = $(if $(filter bilingual,$(FORMULA_MODE)),reformulated,$(FORMULA_MODE))
RUN_SUFFIX = $(if $(filter reformulated,$(CANONICAL_FORMULA_MODE)),-reformulated,)
RETRIEVAL_RUNS = bm25$(RUN_SUFFIX) e5-dense$(RUN_SUFFIX) e5-hybrid$(RUN_SUFFIX) openai-dense$(RUN_SUFFIX) openai-hybrid$(RUN_SUFFIX) multi-dense$(RUN_SUFFIX) multi-hybrid$(RUN_SUFFIX)
# Preserve all seven baselines, but rerank only fused hybrid results. This avoids
# spending API quota on BM25-only or dense-only ablations.
RERANK_RETRIEVAL_RUNS = e5-hybrid$(RUN_SUFFIX) openai-hybrid$(RUN_SUFFIX) multi-hybrid$(RUN_SUFFIX)
EXPECTED_RETRIEVAL_RUNS = $(subst $(space),$(comma),$(strip $(RETRIEVAL_RUNS)))
FORMULA_ARGS = --query-mode "$(CANONICAL_FORMULA_MODE)" $(if $(filter reformulated,$(CANONICAL_FORMULA_MODE)),--reformulated-queries-file "$(SHARED_REWRITES)",)

COHERE_RERANK_DIR = $(subst /,__,$(RERANK_MODEL))-top$(TOP_K)
NEMOTRON_RERANK_DIR = nemotron_rerank_1b-top$(TOP_K)
QWEN3_RERANK_DIR = qwen3_reranker_0_6b-top$(TOP_K)
COHERE_RUNS = $(foreach run,$(RERANK_RETRIEVAL_RUNS),$(run)/rerank/$(COHERE_RERANK_DIR))
NEMOTRON_RUNS = $(foreach run,$(RERANK_RETRIEVAL_RUNS),$(run)/rerank/$(NEMOTRON_RERANK_DIR))
QWEN3_RUNS = $(foreach run,$(RERANK_RETRIEVAL_RUNS),$(run)/rerank/$(QWEN3_RERANK_DIR))
SELECTED_RERANK_RUNS = $(if $(filter cohere all,$(RERANK_MODE)),$(COHERE_RUNS)) $(if $(filter nemotron all,$(RERANK_MODE)),$(NEMOTRON_RUNS)) $(if $(filter qwen3 all,$(RERANK_MODE)),$(QWEN3_RUNS))
PIPELINE_EXPECTED_RUNS = $(subst $(space),$(comma),$(strip $(RETRIEVAL_RUNS) $(SELECTED_RERANK_RUNS)))

FORCE_ARG = $(if $(filter 1,$(FORCE)),--force,)
REFORMULATION_REFRESH_ARG = $(if $(filter 1,$(REFORMULATION_REFRESH)),--refresh-cache,)
QRELS_ARGS = $(if $(strip $(QRELS)),--qrels "$(QRELS)" --qrels-qid-col "$(QRELS_QID_COL)" --qrels-docid-col "$(QRELS_DOCID_COL)" --qrels-rel-col "$(QRELS_REL_COL)",)
PREPARE_CSV = $(if $(strip $(QA_CSV)),$(QA_CSV),$(CSV))
CONTEXTS_ARGS = $(if $(strip $(CONTEXTS_CSV)),--contexts-csv "$(CONTEXTS_CSV)" --context-id-col "$(CONTEXT_ID_COL)" --context-text-col "$(CONTEXT_TEXT_COL)" --context-title-col "$(CONTEXT_TITLE_COL)" --gold-context-ids-col "$(GOLD_CONTEXT_IDS_COL)",)
OPENAI_INPUT_ARGS = --openai-max-input-tokens "$(OPENAI_MAX_INPUT_TOKENS)" --openai-long-input-strategy "$(OPENAI_LONG_INPUT_STRATEGY)"
RAG_ARGS = --index-dir "$(INDEX_DIR)" --candidate-k "$(CANDIDATE_K)" --ks "$(KS)" --query-prefix "$(QUERY_PREFIX)" --batch-size "$(BATCH_SIZE)" --elasticsearch-url http://elasticsearch:9200 $(OPENAI_INPUT_ARGS) $(FORCE_ARG)
VERIFY_SECONDARY_ARG = $(if $(strip $(VERIFY_SECONDARY_INDEX)),--secondary-index-dir "$(VERIFY_SECONDARY_INDEX)",)
LOCAL_REVISION_ARG = $(if $(strip $(LOCAL_RERANK_REVISION)),--revision "$(LOCAL_RERANK_REVISION)",)
LOCAL_DEVICE_ARG = $(if $(strip $(LOCAL_RERANK_DEVICE)),--device "$(LOCAL_RERANK_DEVICE)",)

.PHONY: validate-pipeline-options prepare index index-openai query-formula query-formula-original query-formula-reformulated reformulate-dataset retrieval pipeline-retrieval pipeline-rerank pipeline eval eval-bm25 eval-dense eval-hybrid eval-bilingual eval-multi-original eval-multi-reformulated eval-multi-bilingual rerank rerank-cohere rerank-nemotron rerank-qwen3 rerank-cohere-all rerank-nemotron-all rerank-qwen3-all rerank-selected rerank-selected-none rerank-selected-cohere rerank-selected-nemotron rerank-selected-qwen3 rerank-selected-all summary verify-eval verify-pipeline benchmark benchmark-multi benchmark-multi-all benchmark-matrix benchmark-matrix-all run-status run-status-watch vlogqa-reformulated-qdrant-rerank vlogqa-reformulated-qdrant-rerank-tmux vlogqa-reformulated-qdrant-rerank-attach vlogqa-reformulated-status zalo-transform-eval zalo-transform-eval-tmux zalo-transform-eval-batch-tmux zalo-transform-eval-attach zalo-transform-eval-batch-attach zalo-transform-eval-batch-status zalo-transform-eval-batch-watch zalo-retrieval-artifact zalo-rerank-cohere zalo-rerank-cohere-tmux zalo-rerank-cohere-attach zalo-transform-multi-indexes zalo-transform-multi-retrieval zalo-transform-multi-cohere zalo-transform-multi-rerank-only zalo-transform-multi-cohere-tmux zalo-transform-multi-cohere-attach zalo-transform-multi-status zalo-transform-multi-status-watch vixstory-mixed-indexes vixstory-mixed-retrieval vixstory-mixed-retrieval-tmux vixstory-mixed-retrieval-attach vixstory-mixed-status vixstory-mixed-status-watch
.PHONY: vire4mrc-full vire4mrc-full-tmux vire4mrc-full-attach vire4mrc-full-status
.PHONY: zalo-full-methods zalo-full-methods-tmux zalo-full-methods-attach zalo-full-methods-status

ZALO_FULL_ROOT ?= eval/outputs/docker/ZaloLegalQA/full-methods-q1000
ZALO_FULL_CONTAINER_ROOT ?= /app/eval/outputs/docker/ZaloLegalQA/full-methods-q1000
ZALO_FULL_WORKERS ?= 4
ZALO_FULL_DEVICE ?= cpu
ZALO_FULL_TMUX_SESSION ?= zalolegalqa-full-methods-q1000

