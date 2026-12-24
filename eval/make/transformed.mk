zalo-full-methods: build
	$(COMPOSE) run --rm --no-deps \
		-e BENCHMARK_DATASET=ZaloLegalQA \
		-e BENCHMARK_ROOT="$(ZALO_FULL_CONTAINER_ROOT)" \
		-e BENCHMARK_RAW=/app/eval/datasets/ZaloLegalQA/dataset.csv \
		-e BENCHMARK_QRELS=/app/eval/datasets/ZaloLegalQA/all.jsonl \
		-e BENCHMARK_QRELS_QID_COL=query-id \
		-e BENCHMARK_QRELS_DOCID_COL=corpus-id \
		-e BENCHMARK_QRELS_REL_COL=score \
		-e BENCHMARK_DATASET_DIR="$(ZALO_FULL_CONTAINER_ROOT)/dataset" \
		-e BENCHMARK_EXPECTED_QUERIES=1000 \
		-e BENCHMARK_EXPECTED_DOCUMENTS=2232 \
		-e BENCHMARK_MAX_QUERIES=1000 \
		-e BENCHMARK_PREFER_UNIQUE_DOCS=1 \
		-e BENCHMARK_RETAIN_CORPUS=1 \
		-e BENCHMARK_SAMPLE_SEED=42 \
		-e BENCHMARK_REUSE_TRANSFORM=/app/eval/outputs/docker/ZaloLegalQA/transform \
		-e BENCHMARK_REUSE_INDEXES=1 \
		-e BENCHMARK_E5_EXTRACTION_INDEX=/app/eval/outputs/docker/ZaloLegalQA/transformed-multi/indexes/e5-extraction \
		-e BENCHMARK_E5_ANCHORS_INDEX=/app/eval/outputs/docker/ZaloLegalQA/transformed-multi/indexes/e5-anchors \
		-e BENCHMARK_OPENAI_EXTRACTION_INDEX=/app/eval/outputs/docker/ZaloLegalQA/index-extraction \
		-e BENCHMARK_OPENAI_ANCHORS_INDEX=/app/eval/outputs/docker/ZaloLegalQA/index-anchors \
		-e BENCHMARK_AITEAMVN_EXTRACTION_INDEX=/app/eval/outputs/docker/ZaloLegalQA/transformed-multi/indexes/aiteamvn-extraction \
		-e BENCHMARK_AITEAMVN_ANCHORS_INDEX=/app/eval/outputs/docker/ZaloLegalQA/transformed-multi/indexes/aiteamvn-anchors \
		-e BENCHMARK_JINA_EXTRACTION_INDEX=/app/eval/outputs/docker/ZaloLegalQA/transformed-multi/indexes/jina-extraction \
		-e BENCHMARK_JINA_ANCHORS_INDEX=/app/eval/outputs/docker/ZaloLegalQA/transformed-multi/indexes/jina-anchors \
		-e BENCHMARK_WORKERS="$(ZALO_FULL_WORKERS)" \
		-e BENCHMARK_DEVICE="$(ZALO_FULL_DEVICE)" \
		-v "$(CURDIR)/eval/scripts/runners/run_full_methods.sh:/app/run-zalo-full-methods.sh:ro" \
		app bash /app/run-zalo-full-methods.sh

zalo-full-methods-tmux:
	@command -v tmux >/dev/null 2>&1 || { echo "tmux is required" >&2; exit 1; }
	@if tmux has-session -t "$(ZALO_FULL_TMUX_SESSION)" 2>/dev/null; then echo "tmux session already exists: $(ZALO_FULL_TMUX_SESSION)" >&2; echo "Attach with: make zalo-full-methods-attach"; exit 1; fi
	@tmux new-session -d -s "$(ZALO_FULL_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'make --no-print-directory zalo-full-methods ZALO_FULL_WORKERS=$(ZALO_FULL_WORKERS) ZALO_FULL_DEVICE=$(ZALO_FULL_DEVICE); rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started tmux session: $(ZALO_FULL_TMUX_SESSION)"
	@echo "Attach with: make zalo-full-methods-attach"

zalo-full-methods-attach:
	@tmux attach -t "$(ZALO_FULL_TMUX_SESSION)"

zalo-full-methods-status:
	@python3 eval/scripts/status/run_status.py "$(ZALO_FULL_ROOT)" --rerank-label rerank-v4.0-pro-top50

VIRE4MRC_ROOT ?= eval/outputs/docker/vire4mrc/full-solution-q1000
VIRE4MRC_CONTAINER_ROOT ?= /app/eval/outputs/docker/vire4mrc/full-solution-q1000
VIRE4MRC_DATASET_DIR ?= /app/eval/outputs/docker/vire4mrc/full-reformulated/dataset
VIRE4MRC_WORKERS ?= 4
VIRE4MRC_DEVICE ?= cpu
VIRE4MRC_TMUX_SESSION ?= vire4mrc-full
VIRE4MRC_SELECTION_METRICS ?= Precision@1,Recall@10,MRR@10,nDCG@10,Recall@20

vire4mrc-full:
	$(COMPOSE) run --rm --no-deps \
		-e BENCHMARK_DATASET=ViRe4MRC \
		-e BENCHMARK_ROOT="$(VIRE4MRC_CONTAINER_ROOT)" \
		-e BENCHMARK_RAW=/app/eval/datasets/ViRe4MRC_v2.csv \
		-e BENCHMARK_DATASET_DIR="$(VIRE4MRC_DATASET_DIR)" \
		-e BENCHMARK_EXPECTED_QUERIES=1000 \
		-e BENCHMARK_EXPECTED_DOCUMENTS=1000 \
		-e BENCHMARK_MAX_QUERIES=1000 \
		-e BENCHMARK_PREFER_UNIQUE_DOCS=1 \
		-e BENCHMARK_WORKERS="$(VIRE4MRC_WORKERS)" \
		-e BENCHMARK_DEVICE="$(VIRE4MRC_DEVICE)" \
		-e BENCHMARK_SELECTION_METRICS="$(VIRE4MRC_SELECTION_METRICS)" \
		-e BENCHMARK_SELECTION_FILE="$(VIRE4MRC_CONTAINER_ROOT)/retrieval-metric-winners-five-metric.json" \
		-v "$(CURDIR)/eval/scripts/runners/run_full_methods.sh:/app/run-vire4mrc-full.sh:ro" \
		app bash /app/run-vire4mrc-full.sh

vire4mrc-full-tmux:
	@command -v tmux >/dev/null 2>&1 || { echo "tmux is required" >&2; exit 1; }
	@if tmux has-session -t "$(VIRE4MRC_TMUX_SESSION)" 2>/dev/null; then echo "tmux session already exists: $(VIRE4MRC_TMUX_SESSION)" >&2; echo "Attach with: make vire4mrc-full-attach"; exit 1; fi
	@tmux new-session -d -s "$(VIRE4MRC_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'make --no-print-directory vire4mrc-full VIRE4MRC_WORKERS=$(VIRE4MRC_WORKERS) VIRE4MRC_DEVICE=$(VIRE4MRC_DEVICE); rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started tmux session: $(VIRE4MRC_TMUX_SESSION)"
	@echo "Attach with: make vire4mrc-full-attach"

vire4mrc-full-attach:
	@tmux attach -t "$(VIRE4MRC_TMUX_SESSION)"

vire4mrc-full-status:
	@python3 eval/scripts/status/run_status.py "$(VIRE4MRC_ROOT)" --rerank-label rerank-v4.0-pro-top50

vlogqa-reformulated-qdrant-rerank: build
	$(COMPOSE) up -d qdrant
	$(COMPOSE) run --rm --no-deps \
		-e VLOGQA_OUTPUT_ROOT="$(VLOGQA_CONTAINER_ROOT)" \
		-e VLOGQA_DATASET_DIR="$(VLOGQA_DATASET_CONTAINER_DIR)" \
		-e VLOGQA_TRANSFORM_DIR="$(VLOGQA_TRANSFORM_CONTAINER_DIR)" \
		-e VLOGQA_INDEXES_DIR="$(VLOGQA_INDEXES_CONTAINER_DIR)" \
		-e VLOGQA_MAX_QUERIES="$(VLOGQA_MAX_QUERIES)" \
		-e VLOGQA_SAMPLE_SEED="$(VLOGQA_SAMPLE_SEED)" \
		-e VLOGQA_REFORMULATION_SOURCE="$(VLOGQA_REFORMULATION_SOURCE)" \
		app bash eval/scripts/runners/run_vlogqa_retrieval_rerank.sh

vlogqa-reformulated-qdrant-rerank-tmux:
	@if tmux has-session -t "$(VLOGQA_REFORMULATED_TMUX_SESSION)" 2>/dev/null; then echo "tmux session already exists: $(VLOGQA_REFORMULATED_TMUX_SESSION)" >&2; exit 1; fi
	@tmux new-session -d -s "$(VLOGQA_REFORMULATED_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'set -o pipefail; make --no-print-directory vlogqa-reformulated-qdrant-rerank; rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started $(VLOGQA_REFORMULATED_TMUX_SESSION)"
	@echo "Attach with: tmux attach -t '$(VLOGQA_REFORMULATED_TMUX_SESSION)'"

vlogqa-reformulated-qdrant-rerank-attach:
	@tmux attach -t "$(VLOGQA_REFORMULATED_TMUX_SESSION)"

# One-command real Zalo run. This intentionally does not start Elasticsearch:
# the transformation indexes and evaluation are file-based and use only the
# API credentials/models already injected into the app service from .env.
zalo-transform-eval: build
	@mkdir -p "$(ZALO_ROOT)"
	$(CLI) transform \
		--dataset "$(ZALO_DATASET)" \
		--source "/app/eval/datasets/$(ZALO_DATASET)/dataset.csv" \
		--text-col context \
		--id-col doc_id \
		--title-col title \
		--arm extraction-anchors \
		--llm-backend openai \
		--llm-mode "$(ZALO_LLM_MODE)" \
		--workers "$(ZALO_WORKERS)" \
		--max-validation-retries "$(ZALO_MAX_VALIDATION_RETRIES)" \
		--batch-poll-seconds "$(ZALO_BATCH_POLL_SECONDS)" \
		--batch-state "$(ZALO_CONTAINER_ROOT)/cache/batch-state.json" \
		--tokenizer-backend tiktoken \
		--env-file .env \
		--output-dir "$(ZALO_CONTAINER_ROOT)/transform" \
		--cache-dir "$(ZALO_CONTAINER_ROOT)/cache" \
		--checkpoint "$(ZALO_CONTAINER_ROOT)/transform/checkpoint.sqlite" \
		$(ZALO_FORCE_ARG)
	$(CLI) transform-index \
		--run-dir "$(ZALO_CONTAINER_ROOT)/transform" \
		--arm extraction \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--output-dir "$(ZALO_CONTAINER_ROOT)/index-extraction" \
		$(ZALO_FORCE_ARG)
	$(CLI) transform-index \
		--run-dir "$(ZALO_CONTAINER_ROOT)/transform" \
		--arm anchors \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--output-dir "$(ZALO_CONTAINER_ROOT)/index-anchors" \
		$(ZALO_FORCE_ARG)
	$(CLI) transform-eval \
		--dataset "$(ZALO_DATASET)" \
		--csv "/app/eval/datasets/$(ZALO_DATASET)/dataset.csv" \
		--qrels "/app/eval/datasets/$(ZALO_DATASET)/all.jsonl" \
		--qrels-qid-col query-id \
		--qrels-docid-col corpus-id \
		--qrels-rel-col score \
		--extraction-index "$(ZALO_CONTAINER_ROOT)/index-extraction" \
		--anchor-index "$(ZALO_CONTAINER_ROOT)/index-anchors" \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--candidate-k "$(CANDIDATE_K)" \
		--ks "$(KS)" \
		--output "$(ZALO_CONTAINER_ROOT)/metrics-extraction-anchors.json"
	@echo "Zalo metrics: $(ZALO_METRICS)"

# Resume after a completed transform artifact without rerunning the LLM stage.
zalo-index-eval: build
	$(CLI) transform-index \
		--run-dir "$(ZALO_CONTAINER_ROOT)/transform" \
		--arm extraction \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--output-dir "$(ZALO_CONTAINER_ROOT)/index-extraction" \
		$(ZALO_FORCE_ARG)
	$(CLI) transform-index \
		--run-dir "$(ZALO_CONTAINER_ROOT)/transform" \
		--arm anchors \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--output-dir "$(ZALO_CONTAINER_ROOT)/index-anchors" \
		$(ZALO_FORCE_ARG)
	$(CLI) transform-eval \
		--dataset "$(ZALO_DATASET)" \
		--csv "/app/eval/datasets/$(ZALO_DATASET)/dataset.csv" \
		--qrels "/app/eval/datasets/$(ZALO_DATASET)/all.jsonl" \
		--qrels-qid-col query-id \
		--qrels-docid-col corpus-id \
		--qrels-rel-col score \
		--extraction-index "$(ZALO_CONTAINER_ROOT)/index-extraction" \
		--anchor-index "$(ZALO_CONTAINER_ROOT)/index-anchors" \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--candidate-k "$(CANDIDATE_K)" \
		--ks "$(KS)" \
		--output "$(ZALO_CONTAINER_ROOT)/metrics-extraction-anchors.json"
	@echo "Zalo metrics: $(ZALO_METRICS)"

# Export the transformed retrieval candidates in the common RunArtifact format,
# then let the existing backend-neutral rerank command score them with Cohere.
zalo-retrieval-artifact: build
	$(CLI) transform-eval \
		--dataset "$(ZALO_DATASET)" \
		--csv "/app/eval/datasets/$(ZALO_DATASET)/dataset.csv" \
		--qrels "/app/eval/datasets/$(ZALO_DATASET)/all.jsonl" \
		--qrels-qid-col query-id \
		--qrels-docid-col corpus-id \
		--qrels-rel-col score \
		--extraction-index "$(ZALO_CONTAINER_ROOT)/index-extraction" \
		--anchor-index "$(ZALO_CONTAINER_ROOT)/index-anchors" \
		--dense-backend openai \
		--env-file .env \
		--embedding-cache-dir /app/.cache/vietraglab/embeddings \
		--candidate-k "$(CANDIDATE_K)" \
		--ks "$(KS)" \
		--output "$(ZALO_CONTAINER_ROOT)/metrics-extraction-anchors.json" \
		--run-dir "$(ZALO_CONTAINER_RUN_DIR)" \
		$(ZALO_FORCE_ARG)

zalo-rerank-cohere: zalo-retrieval-artifact
	$(CLI) rerank \
		--backend cohere \
		--run-dir "$(ZALO_CONTAINER_RUN_DIR)" \
		--model "$(RERANK_MODEL)" \
		--api-keys-file /app/$(KEYS_FILE) \
		--top-k "$(TOP_K)" \
		--ks "$(KS)" \
		--bootstrap-samples "$(BOOTSTRAP_SAMPLES)" \
		--seed "$(SEED)" \
		--window-words "$(WINDOW_WORDS)" \
		--window-overlap "$(WINDOW_OVERLAP)" \
		--max-windows "$(MAX_WINDOWS)" \
		--max-rate-limit-retries "$(RERANK_MAX_RATE_LIMIT_RETRIES)" \
		--max-transient-retries "$(RERANK_MAX_TRANSIENT_RETRIES)" \
		--rate-limit-backoff-seconds "$(RERANK_BACKOFF_SECONDS)" \
		--rate-limit-max-backoff-seconds "$(RERANK_MAX_BACKOFF_SECONDS)" \
		$(ZALO_FORCE_ARG)

zalo-rerank-cohere-tmux:
	@command -v tmux >/dev/null 2>&1 || { echo "tmux is required" >&2; exit 1; }
	@if tmux has-session -t "$(ZALO_RERANK_TMUX_SESSION)" 2>/dev/null; then \
		echo "tmux session already exists: $(ZALO_RERANK_TMUX_SESSION)" >&2; \
		echo "Attach with: make zalo-rerank-cohere-attach"; \
		exit 1; \
	fi
	@mkdir -p "$(ZALO_ROOT)"
	@tmux new-session -d -s "$(ZALO_RERANK_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'set -o pipefail; make --no-print-directory zalo-rerank-cohere FORCE=$(FORCE) TOP_K=$(TOP_K) RERANK_MODEL=$(RERANK_MODEL) 2>&1 | tee \"$(ZALO_RERANK_LOG)\"; rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started tmux session: $(ZALO_RERANK_TMUX_SESSION)"
	@echo "Attach with: make zalo-rerank-cohere-attach"

zalo-rerank-cohere-attach:
	@tmux attach -t "$(ZALO_RERANK_TMUX_SESSION)"

# The transformed corpus is immutable and shared across embedding spaces. Build
# only the missing local model indexes; the existing OpenAI indexes are reused.
zalo-transform-multi-indexes: build
	@test -f "$(ZALO_TRANSFORM_DIR)/manifest.json" || { echo "Missing transformed Zalo artifact: $(ZALO_TRANSFORM_DIR)/manifest.json" >&2; exit 1; }
	@test -f "$(ZALO_INDEX_EXTRACTION_DIR)/manifest.json" || { echo "Missing existing OpenAI extraction index: $(ZALO_INDEX_EXTRACTION_DIR)/manifest.json" >&2; exit 1; }
	@test -f "$(ZALO_INDEX_ANCHORS_DIR)/manifest.json" || { echo "Missing existing OpenAI anchor index: $(ZALO_INDEX_ANCHORS_DIR)/manifest.json" >&2; exit 1; }
	@mkdir -p "$(ZALO_MULTI_ROOT)/indexes" "$(ZALO_MULTI_ROOT)/runs"
	@if test -f "$(ZALO_MULTI_ROOT)/indexes/e5-extraction/manifest.json"; then echo "Reusing completed e5-extraction index"; else $(CLI) transform-index --run-dir "$(ZALO_CONTAINER_ROOT)/transform" --arm extraction --embedding-preset e5 --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/e5-extraction" --force; fi
	@if test -f "$(ZALO_MULTI_ROOT)/indexes/e5-anchors/manifest.json"; then echo "Reusing completed e5-anchors index"; else $(CLI) transform-index --run-dir "$(ZALO_CONTAINER_ROOT)/transform" --arm anchors --embedding-preset e5 --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/e5-anchors" --force; fi
	@if test -f "$(ZALO_MULTI_ROOT)/indexes/aiteamvn-extraction/manifest.json"; then echo "Reusing completed aiteamvn-extraction index"; else $(CLI) transform-index --run-dir "$(ZALO_CONTAINER_ROOT)/transform" --arm extraction --embedding-preset aiteamvn --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/aiteamvn-extraction" --force; fi
	@if test -f "$(ZALO_MULTI_ROOT)/indexes/aiteamvn-anchors/manifest.json"; then echo "Reusing completed aiteamvn-anchors index"; else $(CLI) transform-index --run-dir "$(ZALO_CONTAINER_ROOT)/transform" --arm anchors --embedding-preset aiteamvn --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/aiteamvn-anchors" --force; fi
	@if test -f "$(ZALO_MULTI_ROOT)/indexes/jina-extraction/manifest.json"; then echo "Reusing completed jina-extraction index"; else $(CLI) transform-index --run-dir "$(ZALO_CONTAINER_ROOT)/transform" --arm extraction --embedding-preset jina --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/jina-extraction" --force; fi
	@if test -f "$(ZALO_MULTI_ROOT)/indexes/jina-anchors/manifest.json"; then echo "Reusing completed jina-anchors index"; else $(CLI) transform-index --run-dir "$(ZALO_CONTAINER_ROOT)/transform" --arm anchors --embedding-preset jina --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/jina-anchors" --force; fi

# Produce exactly two transformed multi-vector retrieval artifacts. This Zalo
# adapter is ORIGINAL_QUERY and DENSE_ONLY; it is not the Full Solution.
# AITeamVN+Jina, and the complete E5+OpenAI+AITeamVN+Jina ensemble.
zalo-transform-multi-retrieval: zalo-transform-multi-indexes
	$(CLI) transform-eval \
		--dataset "$(ZALO_DATASET)" --csv "/app/eval/datasets/$(ZALO_DATASET)/dataset.csv" \
		--qrels "/app/eval/datasets/$(ZALO_DATASET)/all.jsonl" --qrels-qid-col query-id --qrels-docid-col corpus-id --qrels-rel-col score \
		--extraction-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/aiteamvn-extraction" --anchor-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/aiteamvn-anchors" --dense-weight 0.5 \
		--extraction-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/jina-extraction" --anchor-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/jina-anchors" --dense-weight 0.5 \
		--env-file .env --embedding-cache-dir /app/.cache/vietraglab/embeddings --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" \
		--candidate-k "$(CANDIDATE_K)" --ks "$(KS)" --run-dir "$(ZALO_AITEAM_JINA_RUN)" $(ZALO_FORCE_ARG)
	$(CLI) transform-eval \
		--dataset "$(ZALO_DATASET)" --csv "/app/eval/datasets/$(ZALO_DATASET)/dataset.csv" \
		--qrels "/app/eval/datasets/$(ZALO_DATASET)/all.jsonl" --qrels-qid-col query-id --qrels-docid-col corpus-id --qrels-rel-col score \
		--extraction-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/e5-extraction" --anchor-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/e5-anchors" --dense-weight 0.25 \
		--extraction-index "$(ZALO_CONTAINER_ROOT)/index-extraction" --anchor-index "$(ZALO_CONTAINER_ROOT)/index-anchors" --dense-weight 0.25 \
		--extraction-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/aiteamvn-extraction" --anchor-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/aiteamvn-anchors" --dense-weight 0.25 \
		--extraction-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/jina-extraction" --anchor-index "$(ZALO_MULTI_CONTAINER_ROOT)/indexes/jina-anchors" --dense-weight 0.25 \
		--env-file .env --embedding-cache-dir /app/.cache/vietraglab/embeddings --batch-size "$(ZALO_LOCAL_EMBED_BATCH_SIZE)" --device "$(ZALO_LOCAL_EMBED_DEVICE)" \
		--candidate-k "$(CANDIDATE_K)" --ks "$(KS)" --run-dir "$(ZALO_ALL_MODELS_RUN)" $(ZALO_FORCE_ARG)

# Cohere is intentionally applied only to the two multi-vector artifacts above.
zalo-transform-multi-cohere: zalo-transform-multi-retrieval
	$(MAKE) --no-print-directory zalo-transform-multi-rerank-only FORCE=$(FORCE)

# Resume Cohere checkpoints without regenerating their source artifacts.
zalo-transform-multi-rerank-only:
	@test -f "$(ZALO_MULTI_ROOT)/runs/aiteamvn-jina-multi-dense/artifact.json.gz" || { echo "Missing AITeamVN+Jina retrieval artifact" >&2; exit 1; }
	@test -f "$(ZALO_MULTI_ROOT)/runs/all-models-multi-dense/artifact.json.gz" || { echo "Missing four-model retrieval artifact" >&2; exit 1; }
	$(CLI) rerank --backend cohere --run-dir "$(ZALO_AITEAM_JINA_RUN)" --model "$(RERANK_MODEL)" --api-keys-file /app/$(KEYS_FILE) --top-k "$(TOP_K)" --ks "$(KS)" --bootstrap-samples "$(BOOTSTRAP_SAMPLES)" --seed "$(SEED)" --window-words "$(WINDOW_WORDS)" --window-overlap "$(WINDOW_OVERLAP)" --max-windows "$(MAX_WINDOWS)" --max-rate-limit-retries "$(RERANK_MAX_RATE_LIMIT_RETRIES)" --max-transient-retries "$(RERANK_MAX_TRANSIENT_RETRIES)" --rate-limit-backoff-seconds "$(RERANK_BACKOFF_SECONDS)" --rate-limit-max-backoff-seconds "$(RERANK_MAX_BACKOFF_SECONDS)" $(ZALO_FORCE_ARG)
	$(CLI) rerank --backend cohere --run-dir "$(ZALO_ALL_MODELS_RUN)" --model "$(RERANK_MODEL)" --api-keys-file /app/$(KEYS_FILE) --top-k "$(TOP_K)" --ks "$(KS)" --bootstrap-samples "$(BOOTSTRAP_SAMPLES)" --seed "$(SEED)" --window-words "$(WINDOW_WORDS)" --window-overlap "$(WINDOW_OVERLAP)" --max-windows "$(MAX_WINDOWS)" --max-rate-limit-retries "$(RERANK_MAX_RATE_LIMIT_RETRIES)" --max-transient-retries "$(RERANK_MAX_TRANSIENT_RETRIES)" --rate-limit-backoff-seconds "$(RERANK_BACKOFF_SECONDS)" --rate-limit-max-backoff-seconds "$(RERANK_MAX_BACKOFF_SECONDS)" $(ZALO_FORCE_ARG)

zalo-transform-multi-cohere-tmux:
	@command -v tmux >/dev/null 2>&1 || { echo "tmux is required" >&2; exit 1; }
	@if tmux has-session -t "$(ZALO_MULTI_TMUX_SESSION)" 2>/dev/null; then echo "tmux session already exists: $(ZALO_MULTI_TMUX_SESSION)" >&2; echo "Attach with: make zalo-transform-multi-cohere-attach"; exit 1; fi
	@mkdir -p "$(ZALO_MULTI_ROOT)"
	@tmux new-session -d -s "$(ZALO_MULTI_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'set -o pipefail; make --no-print-directory zalo-transform-multi-cohere FORCE=$(FORCE) TOP_K=$(TOP_K) CANDIDATE_K=$(CANDIDATE_K) RERANK_MODEL=$(RERANK_MODEL) ZALO_LOCAL_EMBED_BATCH_SIZE=$(ZALO_LOCAL_EMBED_BATCH_SIZE) ZALO_LOCAL_EMBED_DEVICE=$(ZALO_LOCAL_EMBED_DEVICE) KEYS_FILE=$(KEYS_FILE) 2>&1 | tee \"$(ZALO_MULTI_RERANK_LOG)\"; rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started tmux session: $(ZALO_MULTI_TMUX_SESSION)"
	@echo "Attach with: make zalo-transform-multi-cohere-attach"

zalo-transform-multi-cohere-attach:
	@tmux attach -t "$(ZALO_MULTI_TMUX_SESSION)"

# Transformed parents use extraction+anchors 50/50. Parents not yet transformed
# fall back to raw vectors, while transformed parents never use their raw score.
vixstory-mixed-indexes: build
	@test -f "$(VIXSTORY_PARTIAL_TRANSFORM)/manifest.json" || { echo "Missing partial VixSTORY transform: $(VIXSTORY_PARTIAL_TRANSFORM)/manifest.json" >&2; exit 1; }
	@mkdir -p "$(VIXSTORY_MIXED_ROOT)/indexes" "$(VIXSTORY_MIXED_ROOT)/runs"
	@if test -f "$(VIXSTORY_RAW_TRANSFORM)/manifest.json"; then echo "Reusing complete VixSTORY raw artifact"; else $(CLI) transform --dataset "$(VIXSTORY_DATASET)" --source "/app/eval/datasets/$(VIXSTORY_DATASET)/contexts.csv" --id-col context_id --text-col text --title-col title --arm raw --llm-backend mock --tokenizer-model intfloat/multilingual-e5-large --tokenizer-backend huggingface --embedding-limit 512 --embedding-prefix "passage: " --query-prefix "query: " --output-dir "$(VIXSTORY_CONTAINER_ROOT)/raw-all" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/aiteamvn-raw/manifest.json"; then echo "Reusing aiteamvn-raw index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/raw-all" --arm raw --embedding-preset aiteamvn --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/aiteamvn-raw" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/aiteamvn-extraction/manifest.json"; then echo "Reusing aiteamvn-extraction index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm extraction --embedding-preset aiteamvn --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/aiteamvn-extraction" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/aiteamvn-anchors/manifest.json"; then echo "Reusing aiteamvn-anchors index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm anchors --embedding-preset aiteamvn --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/aiteamvn-anchors" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/jina-raw/manifest.json"; then echo "Reusing jina-raw index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/raw-all" --arm raw --embedding-preset jina --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/jina-raw" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/jina-extraction/manifest.json"; then echo "Reusing jina-extraction index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm extraction --embedding-preset jina --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/jina-extraction" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/jina-anchors/manifest.json"; then echo "Reusing jina-anchors index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm anchors --embedding-preset jina --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/jina-anchors" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/e5-raw/manifest.json"; then echo "Reusing e5-raw index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/raw-all" --arm raw --embedding-preset e5 --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/e5-raw" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/e5-extraction/manifest.json"; then echo "Reusing e5-extraction index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm extraction --embedding-preset e5 --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/e5-extraction" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/e5-anchors/manifest.json"; then echo "Reusing e5-anchors index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm anchors --embedding-preset e5 --batch-size "$(VIXSTORY_EMBED_BATCH_SIZE)" --device "$(VIXSTORY_EMBED_DEVICE)" --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/e5-anchors" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/openai-raw/manifest.json"; then echo "Reusing openai-raw index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/raw-all" --arm raw --embedding-preset openai --env-file .env --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/openai-raw" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/openai-extraction/manifest.json"; then echo "Reusing openai-extraction index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm extraction --embedding-preset openai --env-file .env --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/openai-extraction" --force; fi
	@if test -f "$(VIXSTORY_MIXED_ROOT)/indexes/openai-anchors/manifest.json"; then echo "Reusing openai-anchors index"; else $(CLI) transform-index --run-dir "$(VIXSTORY_CONTAINER_ROOT)/transform-over-512" --arm anchors --embedding-preset openai --env-file .env --embedding-cache-dir /app/.cache/vietraglab/embeddings --embedding-long-input-strategy right_truncate --output-dir "$(VIXSTORY_MIXED_CONTAINER_ROOT)/indexes/openai-anchors" --force; fi

vixstory-mixed-retrieval: vixstory-mixed-indexes
	$(RUN) bash eval/scripts/runners/run_vixstory_full_retrieval.sh \
		"$(VIXSTORY_MIXED_CONTAINER_ROOT)" "$(VIXSTORY_REFORMULATIONS)" \
		"$(VIXSTORY_EMBED_BATCH_SIZE)" "$(VIXSTORY_EMBED_DEVICE)" \
		"$(CANDIDATE_K)" "$(KS)" "$(FORCE)"

vixstory-mixed-retrieval-tmux:
	@command -v tmux >/dev/null 2>&1 || { echo "tmux is required" >&2; exit 1; }
	@if tmux has-session -t "$(VIXSTORY_RETRIEVAL_TMUX_SESSION)" 2>/dev/null; then echo "tmux session already exists: $(VIXSTORY_RETRIEVAL_TMUX_SESSION)" >&2; echo "Attach with: make vixstory-mixed-retrieval-attach"; exit 1; fi
	@mkdir -p "$(VIXSTORY_MIXED_ROOT)"
	@tmux new-session -d -s "$(VIXSTORY_RETRIEVAL_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'set -o pipefail; make --no-print-directory vixstory-mixed-retrieval FORCE=$(FORCE) CANDIDATE_K=$(CANDIDATE_K) VIXSTORY_EMBED_BATCH_SIZE=$(VIXSTORY_EMBED_BATCH_SIZE) VIXSTORY_EMBED_DEVICE=$(VIXSTORY_EMBED_DEVICE) 2>&1 | tee \"$(VIXSTORY_RETRIEVAL_LOG)\"; rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started tmux session: $(VIXSTORY_RETRIEVAL_TMUX_SESSION)"
	@echo "Attach with: make vixstory-mixed-retrieval-attach"

vixstory-mixed-retrieval-attach:
	@tmux attach -t "$(VIXSTORY_RETRIEVAL_TMUX_SESSION)"

# Starts the complete target in a persistent tmux session. The shell remains
# open after completion so the final metrics and exit status are visible when
# attaching later; the complete log is also saved beside the metrics JSON.
zalo-transform-eval-tmux:
	@command -v tmux >/dev/null 2>&1 || { echo "tmux is required" >&2; exit 1; }
	@if tmux has-session -t "$(ZALO_TMUX_SESSION)" 2>/dev/null; then \
		echo "tmux session already exists: $(ZALO_TMUX_SESSION)" >&2; \
		echo "Attach with: tmux attach -t $(ZALO_TMUX_SESSION)"; \
		exit 1; \
	fi
	@mkdir -p "$(ZALO_ROOT)"
	@tmux new-session -d -s "$(ZALO_TMUX_SESSION)" \
		"cd '$(CURDIR)' && bash -lc 'set -o pipefail; make --no-print-directory zalo-transform-eval FORCE=$(FORCE) ZALO_LLM_MODE=$(ZALO_LLM_MODE) ZALO_WORKERS=$(ZALO_WORKERS) ZALO_MAX_VALIDATION_RETRIES=$(ZALO_MAX_VALIDATION_RETRIES) ZALO_BATCH_POLL_SECONDS=$(ZALO_BATCH_POLL_SECONDS) 2>&1 | tee \"$(ZALO_LOG)\"; rc=\$$?; echo; echo \"Pipeline exited with status \$$rc\"; exec bash'"
	@echo "Started tmux session: $(ZALO_TMUX_SESSION)"
	@echo "Attach with: make $(ZALO_ATTACH_TARGET)"

zalo-transform-eval-batch-tmux:
	$(MAKE) zalo-transform-eval-tmux \
		ZALO_LLM_MODE=batch \
		ZALO_WORKERS=4 \
		ZALO_TMUX_SESSION=vietraglab-zalo-transform-batch \
		ZALO_ATTACH_TARGET=zalo-transform-eval-batch-attach \
		ZALO_LOG=$(ZALO_ROOT)/pipeline-batch.log

zalo-transform-eval-attach:
	@tmux attach -t "$(ZALO_TMUX_SESSION)"

zalo-transform-eval-batch-attach:
	@tmux attach -t vietraglab-zalo-transform-batch

zalo-transform-eval-batch-status:
	$(RUN) python eval/scripts/status/batch_status.py \
		--state "$(ZALO_CONTAINER_ROOT)/cache/batch-state.json"

zalo-transform-eval-batch-watch:
	$(RUN) python eval/scripts/status/batch_status.py \
		--state "$(ZALO_CONTAINER_ROOT)/cache/batch-state.json" \
		--watch 60
