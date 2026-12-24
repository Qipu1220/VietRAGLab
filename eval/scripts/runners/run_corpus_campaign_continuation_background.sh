#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12
continuation_root="$job_root/corpus-continuation"
mkdir -p "$continuation_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/qwen-query-v5-2026-10-12/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python eval/scripts/recovery/continue_corpus_campaign.py \
  --job-root "$job_root" \
  --assets eval/configs/research-assets.paper-q1000-qwen-v5.json \
  --output "$continuation_root" \
  --runner eval/scripts/runners/run_paper_campaign_qwen_v5_background.sh \
  >> "$continuation_root/continuation.log" 2>&1
