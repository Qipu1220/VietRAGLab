#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-2026-10-10
mkdir -p "$job_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python -m vietraglab.evaluation.paper_campaign_job \
  --campaign eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-10-v5-background-quality \
  --search-campaign eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-10-v5-background-search \
  --assets eval/configs/research-assets.paper-q1000-background.json \
  --job-root "$job_root" \
  --batch-size 64 >> "$job_root/pipeline.log" 2>&1
