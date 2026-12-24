validate-pipeline-options:
	$(if $(filter $(FORMULA_MODE),original reformulated bilingual),@echo Formula mode: $(CANONICAL_FORMULA_MODE),$(error FORMULA_MODE must be original or reformulated (legacy alias: bilingual)))
	$(if $(filter $(RERANK_MODE),none cohere nemotron qwen3 all),@echo Rerank mode: $(RERANK_MODE),$(error RERANK_MODE must be none, cohere, nemotron, qwen3 or all))

prepare:
	$(CLI) prepare --csv "$(PREPARE_CSV)" --qid-col "$(QID_COL)" $(CONTEXTS_ARGS) $(QRELS_ARGS) --max-queries "$(MAX_QUERIES)" --prefer-unique-docs --sample-seed "$(SEED)" --output-dir "$(DATASET_DIR)" $(FORCE_ARG)

index: up
	$(CLI) index --dataset-dir "$(DATASET_DIR)" --model "$(MODEL)" --dense-backend "$(BACKEND)" --document-prefix "$(DOCUMENT_PREFIX)" --batch-size "$(BATCH_SIZE)" --embedding-cache-dir "$(EMBEDDING_CACHE_DIR)" --elasticsearch-url http://elasticsearch:9200 --elasticsearch-index "$(ES_INDEX)" --output-dir "$(INDEX_DIR)" $(FORCE_ARG)

index-openai: up
	$(CLI) index --dataset-dir "$(DATASET_DIR)" --model "$(OPENAI_EMBEDDING_MODEL)" --dense-backend openai --document-prefix "" --batch-size "$(BATCH_SIZE)" --embedding-cache-dir "$(EMBEDDING_CACHE_DIR)" $(OPENAI_INPUT_ARGS) --elasticsearch-url http://elasticsearch:9200 --elasticsearch-index "$(ES_INDEX)" --output-dir "$(OPENAI_INDEX_DIR)" $(FORCE_ARG)

reformulate-dataset:
	$(if $(strip $(OPENAI_LLM_MODEL)),,$(error Set OPENAI_LLM_MODEL in .env to an OpenAI model supporting structured output))
	$(CLI) reformulate-dataset --dataset-dir "$(DATASET_DIR)" --model "$(OPENAI_LLM_MODEL)" --api-key-env "$(REFORMULATE_API_KEY_ENV)" --env-file ".env" --batch-size "$(REFORMULATE_BATCH_SIZE)" --timeout-seconds "$(REFORMULATE_TIMEOUT_SECONDS)" --max-retries "$(REFORMULATE_MAX_RETRIES)" --cache-dir "$(REFORMULATION_CACHE_DIR)" $(REFORMULATION_REFRESH_ARG) --output "$(SHARED_REWRITES)"

# Every canonical retrieval run passes through this stage. Original mode is an
# explicit no-op; reformulated mode creates or validates the one shared artifact.
query-formula: validate-pipeline-options query-formula-$(CANONICAL_FORMULA_MODE)

query-formula-original:
	@echo Query formula: original pass-through (no LLM call)

query-formula-reformulated:
	$(MAKE) reformulate-dataset FORMULA_MODE="$(FORMULA_MODE)"

# Legacy seven-method raw-corpus retrieval. This remains a comparable baseline,
# but it is not the transformed four-model Full Solution defined in AGENTS.md.
retrieval: up query-formula
	$(CLI) rag $(RAG_ARGS) --method bm25 $(FORMULA_ARGS) --output-dir "$(RUNS_DIR)/bm25$(RUN_SUFFIX)"
	$(CLI) rag $(RAG_ARGS) --method dense $(FORMULA_ARGS) --output-dir "$(RUNS_DIR)/e5-dense$(RUN_SUFFIX)"
	$(CLI) rag $(RAG_ARGS) --method hybrid $(FORMULA_ARGS) --alpha "$(ALPHA)" --output-dir "$(RUNS_DIR)/e5-hybrid$(RUN_SUFFIX)"
	$(CLI) rag --index-dir "$(OPENAI_INDEX_DIR)" --method dense $(FORMULA_ARGS) --query-prefix "" --candidate-k "$(CANDIDATE_K)" --ks "$(KS)" --batch-size "$(BATCH_SIZE)" --embedding-cache-dir "$(EMBEDDING_CACHE_DIR)" $(OPENAI_INPUT_ARGS) $(FORCE_ARG) --output-dir "$(RUNS_DIR)/openai-dense$(RUN_SUFFIX)"
	$(CLI) rag --index-dir "$(OPENAI_INDEX_DIR)" --method hybrid $(FORMULA_ARGS) --query-prefix "" --alpha "$(ALPHA)" --candidate-k "$(CANDIDATE_K)" --ks "$(KS)" --batch-size "$(BATCH_SIZE)" --embedding-cache-dir "$(EMBEDDING_CACHE_DIR)" $(OPENAI_INPUT_ARGS) --elasticsearch-url http://elasticsearch:9200 $(FORCE_ARG) --output-dir "$(RUNS_DIR)/openai-hybrid$(RUN_SUFFIX)"
	$(CLI) rag $(RAG_ARGS) --method multi-dense $(FORMULA_ARGS) --secondary-index-dir "$(OPENAI_INDEX_DIR)" --secondary-query-prefix "" --beta "$(BETA)" --embedding-cache-dir "$(EMBEDDING_CACHE_DIR)" --output-dir "$(RUNS_DIR)/multi-dense$(RUN_SUFFIX)"
	$(CLI) rag $(RAG_ARGS) --method multi-hybrid $(FORMULA_ARGS) --secondary-index-dir "$(OPENAI_INDEX_DIR)" --secondary-query-prefix "" --alpha "$(ALPHA)" --beta "$(BETA)" --embedding-cache-dir "$(EMBEDDING_CACHE_DIR)" --output-dir "$(RUNS_DIR)/multi-hybrid$(RUN_SUFFIX)"
	$(MAKE) verify-eval EXPECTED_RUNS="$(EXPECTED_RETRIEVAL_RUNS)" VERIFY_SECONDARY_INDEX="$(OPENAI_INDEX_DIR)"
	$(MAKE) summary

# Low-level single-method targets still obey FORMULA_MODE. Use `retrieval` for a
# comparable benchmark because it always emits the complete seven-method set.
eval-bm25: up query-formula
	$(CLI) rag $(RAG_ARGS) --method bm25 $(FORMULA_ARGS) --output-dir "$(RUNS_DIR)/bm25$(RUN_SUFFIX)"

eval-dense: query-formula
	$(CLI) rag $(RAG_ARGS) --method dense $(FORMULA_ARGS) --output-dir "$(RUNS_DIR)/e5-dense$(RUN_SUFFIX)"

eval-hybrid: up query-formula
	$(CLI) rag $(RAG_ARGS) --method hybrid $(FORMULA_ARGS) --alpha "$(ALPHA)" --output-dir "$(RUNS_DIR)/e5-hybrid$(RUN_SUFFIX)"

# Backward-compatible aliases. New artifacts use the canonical
# *-reformulated names rather than *-bilingual.
eval: retrieval
eval-multi-original: FORMULA_MODE=original
eval-multi-original: retrieval
eval-multi-reformulated: FORMULA_MODE=reformulated
eval-multi-reformulated: retrieval
eval-multi-bilingual: FORMULA_MODE=reformulated
eval-multi-bilingual: retrieval
eval-bilingual: FORMULA_MODE=reformulated
eval-bilingual: retrieval

rerank:
	$(CLI) rerank --backend "$(RERANK_BACKEND)" --run-dir "$(RUN_DIR)" --model "$(RERANK_MODEL)" --api-keys-file "$(KEYS_FILE)" --top-k "$(TOP_K)" --ks "$(KS)" --bootstrap-samples "$(BOOTSTRAP_SAMPLES)" --seed "$(SEED)" --window-words "$(WINDOW_WORDS)" --window-overlap "$(WINDOW_OVERLAP)" --max-windows "$(MAX_WINDOWS)" --max-rate-limit-retries "$(RERANK_MAX_RATE_LIMIT_RETRIES)" --rate-limit-backoff-seconds "$(RERANK_BACKOFF_SECONDS)" --rate-limit-max-backoff-seconds "$(RERANK_MAX_BACKOFF_SECONDS)" $(FORCE_ARG)

rerank-cohere:
	$(MAKE) rerank RERANK_BACKEND=cohere RERANK_MODEL="$(RERANK_MODEL)"

rerank-nemotron:
	$(CLI) rerank --backend nemotron --run-dir "$(RUN_DIR)" --model "$(NEMOTRON_MODEL)" $(LOCAL_REVISION_ARG) $(LOCAL_DEVICE_ARG) --dtype "$(LOCAL_RERANK_DTYPE)" --batch-size "$(LOCAL_RERANK_BATCH_SIZE)" --max-length "$(NEMOTRON_MAX_LENGTH)" --top-k "$(TOP_K)" --ks "$(KS)" --bootstrap-samples "$(BOOTSTRAP_SAMPLES)" --seed "$(SEED)" --window-words "$(WINDOW_WORDS)" --window-overlap "$(WINDOW_OVERLAP)" --max-windows "$(MAX_WINDOWS)" $(FORCE_ARG)

rerank-qwen3:
	$(CLI) rerank --backend qwen3 --run-dir "$(RUN_DIR)" --model "$(QWEN3_MODEL)" $(LOCAL_REVISION_ARG) $(LOCAL_DEVICE_ARG) --dtype "$(LOCAL_RERANK_DTYPE)" --batch-size "$(LOCAL_RERANK_BATCH_SIZE)" --max-length "$(QWEN3_MAX_LENGTH)" --instruction "$(QWEN3_INSTRUCTION)" --top-k "$(TOP_K)" --ks "$(KS)" --bootstrap-samples "$(BOOTSTRAP_SAMPLES)" --seed "$(SEED)" --window-words "$(WINDOW_WORDS)" --window-overlap "$(WINDOW_OVERLAP)" --max-windows "$(MAX_WINDOWS)" $(FORCE_ARG)

rerank-cohere-all: validate-pipeline-options
	$(MAKE) rerank-cohere RUN_DIR="$(RUNS_DIR)/$(word 1,$(RERANK_RETRIEVAL_RUNS))"
	$(MAKE) rerank-cohere RUN_DIR="$(RUNS_DIR)/$(word 2,$(RERANK_RETRIEVAL_RUNS))"
	$(MAKE) rerank-cohere RUN_DIR="$(RUNS_DIR)/$(word 3,$(RERANK_RETRIEVAL_RUNS))"

rerank-nemotron-all: validate-pipeline-options
	$(MAKE) rerank-nemotron RUN_DIR="$(RUNS_DIR)/$(word 1,$(RERANK_RETRIEVAL_RUNS))"
	$(MAKE) rerank-nemotron RUN_DIR="$(RUNS_DIR)/$(word 2,$(RERANK_RETRIEVAL_RUNS))"
	$(MAKE) rerank-nemotron RUN_DIR="$(RUNS_DIR)/$(word 3,$(RERANK_RETRIEVAL_RUNS))"

rerank-qwen3-all: validate-pipeline-options
	$(MAKE) rerank-qwen3 RUN_DIR="$(RUNS_DIR)/$(word 1,$(RERANK_RETRIEVAL_RUNS))"
	$(MAKE) rerank-qwen3 RUN_DIR="$(RUNS_DIR)/$(word 2,$(RERANK_RETRIEVAL_RUNS))"
	$(MAKE) rerank-qwen3 RUN_DIR="$(RUNS_DIR)/$(word 3,$(RERANK_RETRIEVAL_RUNS))"

# Backends and the three hybrid sources are sequential. Separate local-model processes
# guarantee Nemotron is released before Qwen3 is loaded.
rerank-selected: validate-pipeline-options rerank-selected-$(RERANK_MODE)

rerank-selected-none:
	@echo Rerank: disabled

rerank-selected-cohere: rerank-cohere-all
rerank-selected-nemotron: rerank-nemotron-all
rerank-selected-qwen3: rerank-qwen3-all

rerank-selected-all:
	$(MAKE) rerank-cohere-all
	$(MAKE) rerank-nemotron-all
	$(MAKE) rerank-qwen3-all

summary:
	$(RUN) python eval/scripts/reporting/summarize_runs.py --runs-dir "$(RUNS_DIR)" --output "$(ROOT)/summary.csv"

verify-eval:
	$(RUN) python eval/scripts/validation/verify_eval.py --dataset-dir "$(DATASET_DIR)" --index-dir "$(INDEX_DIR)" $(VERIFY_SECONDARY_ARG) --runs-dir "$(RUNS_DIR)" --expected-runs "$(EXPECTED_RUNS)" --output "$(ROOT)/pipeline.status.json"

verify-pipeline:
	$(MAKE) verify-eval EXPECTED_RUNS="$(PIPELINE_EXPECTED_RUNS)" VERIFY_SECONDARY_INDEX="$(OPENAI_INDEX_DIR)"

pipeline-retrieval: validate-pipeline-options
	$(MAKE) prepare
	$(MAKE) index
	$(MAKE) index-openai
	$(MAKE) retrieval FORMULA_MODE="$(FORMULA_MODE)"

pipeline-rerank: validate-pipeline-options
	$(MAKE) rerank-selected FORMULA_MODE="$(FORMULA_MODE)" RERANK_MODE="$(RERANK_MODE)"
	$(MAKE) verify-pipeline FORMULA_MODE="$(FORMULA_MODE)" RERANK_MODE="$(RERANK_MODE)"
	$(MAKE) summary

pipeline: validate-pipeline-options
	$(MAKE) pipeline-retrieval FORMULA_MODE="$(FORMULA_MODE)"
	$(MAKE) pipeline-rerank FORMULA_MODE="$(FORMULA_MODE)" RERANK_MODE="$(RERANK_MODE)"

benchmark: benchmark-multi

benchmark-multi: up
	$(RUN) python eval/scripts/runners/benchmark.py --config "$(MULTI_CONFIG)" $(FORCE_ARG)

benchmark-multi-all: up
	$(RUN) python eval/scripts/runners/benchmark.py --config "$(MULTI_ALL_CONFIG)" $(FORCE_ARG)

benchmark-matrix: benchmark-multi
benchmark-matrix-all: benchmark-multi-all

