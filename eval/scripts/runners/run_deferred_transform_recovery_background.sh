#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-audited-resume-2026-10-11
mkdir -p "$job_root/deferred-recovery"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
exec .venv/bin/python eval/scripts/recovery/wait_and_recover_transform.py \
  --job-root "$job_root" \
  --assets eval/configs/research-assets.paper-q1000-audited.json \
  --dataset CSConDa \
  --output "$job_root/deferred-recovery" \
  --launcher eval/scripts/runners/run_paper_campaign_qwen_background.sh \
  --session vietraglab-paper-q1000-qwen \
  >> "$job_root/deferred-recovery/watcher.log" 2>&1
