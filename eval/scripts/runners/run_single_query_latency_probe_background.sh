#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/single-query-latency-2026-10-22
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/online-mean-latency-v2-2026-10-22/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python eval/outputs/implementations/single-query-probe-v2-2026-10-22/reporting/one_query_latency_probe.py \
  --snapshot eval/reports/campaign-metrics-2026-10-21-v15 \
  --assets eval/configs/research-assets.paper-q1000-qwen-model-output-v8.json \
  --output "$job_root" >> "$job_root/pipeline.log" 2>&1
