run-status:
	python3 eval/scripts/status/run_status.py "$(RUN_STATUS_ROOT)" $(if $(strip $(RUN_STATUS_RERANK_LABEL)),--rerank-label "$(RUN_STATUS_RERANK_LABEL)",)

run-status-watch:
	python3 eval/scripts/status/run_status.py "$(RUN_STATUS_ROOT)" $(if $(strip $(RUN_STATUS_RERANK_LABEL)),--rerank-label "$(RUN_STATUS_RERANK_LABEL)",) --watch "$(RUN_STATUS_INTERVAL)"

# VlogQA Full Solution completion path: reuse the completed corpus transform and
# eight indexes, create/validate shared reformulations, retrieve through Qdrant,
# then rerank only the new reformulated artifacts.
vlogqa-reformulated-status:
	$(MAKE) --no-print-directory run-status RUN_STATUS_ROOT="$(VLOGQA_REFORMULATED_ROOT)" RUN_STATUS_RERANK_LABEL="$(COHERE_RERANK_DIR)"

zalo-transform-multi-status:
	$(MAKE) --no-print-directory run-status RUN_STATUS_ROOT="$(ZALO_MULTI_ROOT)" RUN_STATUS_RERANK_LABEL="$(COHERE_RERANK_DIR)"

zalo-transform-multi-status-watch:
	$(MAKE) --no-print-directory run-status-watch RUN_STATUS_ROOT="$(ZALO_MULTI_ROOT)" RUN_STATUS_RERANK_LABEL="$(COHERE_RERANK_DIR)" RUN_STATUS_INTERVAL="$(RUN_STATUS_INTERVAL)"

vixstory-mixed-status:
	@mkdir -p "$(VIXSTORY_MIXED_ROOT)"
	$(MAKE) --no-print-directory run-status RUN_STATUS_ROOT="$(VIXSTORY_MIXED_ROOT)" RUN_STATUS_RERANK_LABEL="$(COHERE_RERANK_DIR)"

vixstory-mixed-status-watch:
	@mkdir -p "$(VIXSTORY_MIXED_ROOT)"
	$(MAKE) --no-print-directory run-status-watch RUN_STATUS_ROOT="$(VIXSTORY_MIXED_ROOT)" RUN_STATUS_RERANK_LABEL="$(COHERE_RERANK_DIR)" RUN_STATUS_INTERVAL="$(RUN_STATUS_INTERVAL)"

