.DEFAULT_GOAL := help
# Evaluation stages write shared directories; keep even `make -j` sequential.
.NOTPARALLEL:

# Load local evaluation settings such as OPENAI_LLM_MODEL. The leading `-`
# keeps first-time setup working when the uncommitted .env file does not exist.
-include .env

include make/docker.mk
include eval/Makefile

.PHONY: help
help:
	@echo "VietRAGLab Docker CPU evaluation"
	@echo "make build / up / down / status / logs / lint / test / smoke"
	@echo "make docker-repair   - repair recurring Docker Desktop stale sockets on Windows"
	@echo "make pipeline       - LEGACY raw-corpus 7-run baseline; not Full Solution"
	@echo "  FORMULA_MODE=original|reformulated (default: reformulated)"
	@echo "  RERANK_MODE=none|cohere|nemotron|qwen3|all (default: none)"
	@echo "make pipeline-retrieval - legacy prepare/index/formula + 7 retrieval methods"
	@echo "make pipeline-rerank - legacy rerank of 3 hybrid sources, then verify"
	@echo "make vire4mrc-full-tmux VIRE4MRC_WORKERS=4 - ViRe4MRC q1000 Batch transform + 31 retrieval + five-metric winner rerank"
	@echo "make vire4mrc-full-attach / vire4mrc-full-status - attach or inspect ViRe4MRC"
	@echo "make prepare index query-formula retrieval summary - individual stages"
	@echo "make rerank-qwen3 RUN_DIR=... - local Qwen3 rerank of an existing retrieval artifact"
	@echo "make rerank-nemotron RUN_DIR=... - local Nemotron rerank"
	@echo "make retrieval FORMULA_MODE=reformulated - legacy seven-method retrieval"
	@echo "make eval-multi-original / eval-multi-bilingual - compatibility aliases"
	@echo "make sync            - install the locked environment with uv"
	@echo "make rerank RUN_DIR=eval/outputs/.../e5-hybrid-reformulated"
	@echo "make benchmark / benchmark-multi - legacy raw-corpus JSON benchmark"
	@echo "make campaign-plan / campaign-summary - explicit retrieval-only research matrix and evidence index"
	@echo "make campaign-run CAMPAIGN_ASSETS=... - cached-query search measurements; no inference or paid preparation"
	@echo "make campaign-status - process liveness, current method and durable query progress"
	@echo "make campaign-inventory - generate pending checklist, method inventory and core coverage"
	@echo "  MULTI_CONFIG=eval/configs/benchmark.multi-vector.example.json"
	@echo "make benchmark-multi-all - run seven multi-vector methods on all configured datasets"
	@echo "make benchmark-matrix - legacy 7 baselines + 9 hybrid reranks (all backends)"
	@echo "make vlogqa-reformulated-qdrant-rerank-tmux - VlogQA query formula -> Qdrant retrieval -> Cohere rerank"
	@echo "make vlogqa-reformulated-qdrant-rerank-attach - attach to the VlogQA session"
	@echo "make vlogqa-reformulated-status - inspect VlogQA reformulated runs"
	@echo "make zalo-transform-eval-tmux - Docker: Zalo extraction + anchors + index + metrics in tmux"
	@echo "make zalo-transform-eval-batch-tmux - same pipeline via resumable OpenAI Batch API"
	@echo "make zalo-transform-eval-batch-watch - live completed/remaining/elapsed Batch status"
	@echo "make zalo-rerank-cohere-tmux - export cached Zalo retrieval candidates and rerank with Cohere in tmux"
	@echo "make zalo-rerank-cohere-attach - attach to the Zalo Cohere rerank session"
	@echo "make zalo-transform-multi-cohere-tmux - transformed Zalo: AITeamVN+Jina and all 4 models, then Cohere only"
	@echo "make zalo-transform-multi-cohere-attach - attach to the transformed multi-vector session"
	@echo "make zalo-transform-multi-rerank-only FORCE=1 - resume Cohere without rebuilding retrieval artifacts"
	@echo "make zalo-transform-multi-status[-watch] - current Zalo indexes/retrieval/rerank progress and ETA"
	@echo "make zalo-full-methods-tmux - Zalo q1000/full corpus: transform + 31 retrieval methods + five-metric winner rerank"
	@echo "make zalo-full-methods-attach / zalo-full-methods-status - attach or inspect the full Zalo run"
	@echo "make vixstory-mixed-retrieval-tmux - VixSTORY extraction+anchors/raw fallback: all 15 model subsets + BM25"
	@echo "make vixstory-mixed-status[-watch] - current VixSTORY mixed pipeline progress"
	@echo "make run-status-watch RUN_STATUS_ROOT=... RUN_STATUS_RERANK_LABEL=... - monitor any dataset"
	@echo "  realtime defaults to ZALO_WORKERS=4; override ZALO_WORKERS=N when needed"
	@echo "  FORCE=1 reruns/reuses an existing partial Zalo transformation output"
	@echo "Overrides: DATASET, CSV, EXPERIMENT, MAX_QUERIES, MODEL, BACKEND, KS, FORCE=1"
	@echo "Full Solution contract: AGENTS.md and docs/evaluation-pipeline.md"
