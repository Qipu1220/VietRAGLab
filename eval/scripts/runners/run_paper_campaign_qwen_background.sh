#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-qwen-query-2026-10-11
mkdir -p "$job_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python eval/scripts/recovery/activate_qwen_query_campaign.py \
  --old-job eval/outputs/jobs/paper-q1000-audited-resume-2026-10-11 \
  --recovery-report "${VIETRAGLAB_RECOVERY_REPORT:-eval/outputs/jobs/paper-q1000-audited-resume-2026-10-11/deferred-recovery/attempt-0001/report.json}" \
  --output "$job_root/activation" \
  --snapshot eval/outputs/implementations/qwen-query-v1-2026-10-11 \
  --config eval/configs/query-rewriter.qwen3-4b.json \
  --model-setup eval/outputs/jobs/qwen-query-model-2026-10-11 \
  --campaign eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-11-v7-qwen-quality \
  --assets eval/configs/research-assets.paper-q1000-qwen.json \
  --job-root "$job_root" >> "$job_root/pipeline.log" 2>&1
