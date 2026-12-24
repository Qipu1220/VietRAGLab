#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-qwen-model-output-v8-2026-10-13
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/qwen-model-output-v8-2026-10-13/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python -m vietraglab.evaluation.model_output_campaign_job \
  --campaign eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-13-v14-model-output-quality \
  --assets eval/configs/research-assets.paper-q1000-qwen-model-output-v8.json \
  --job-root "$job_root" --query-config eval/configs/query-rewriter.qwen3-4b.json \
  --batch-size 64 >> "$job_root/pipeline.log" 2>&1
