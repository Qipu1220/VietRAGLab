#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-qwen-query-v6-2026-10-13
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/qwen-query-v6-2026-10-13/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python eval/scripts/recovery/continue_parent_coverage_campaign.py \
  --reviewed-correction "$job_root/parent-coverage-recovery/reviewed-asr-corrections-v6.json" \
  --smoke-stage reviewed-smoke-v6 \
  >> "$job_root/continuation/continuation.log" 2>&1
