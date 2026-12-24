#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12
continuation_root="$job_root/corpus-continuation"
dataset_root="$continuation_root/EduCoQA"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/qwen-query-v5-2026-10-12/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
.venv/bin/python eval/scripts/recovery/finalize_corpus_correction.py \
  --job-root "$job_root" \
  --assets eval/configs/research-assets.paper-q1000-qwen-v5.json \
  --prior-report "$dataset_root/attempt-0001/report.json" \
  --correction "$dataset_root/reviewed-boundary-correction.json" \
  --output "$dataset_root/reviewed-finalization" \
  >> "$dataset_root/reviewed-finalization.log" 2>&1
exec .venv/bin/python eval/scripts/recovery/continue_corpus_campaign.py \
  --job-root "$job_root" \
  --assets eval/configs/research-assets.paper-q1000-qwen-v5.json \
  --output "$continuation_root" \
  --runner eval/scripts/runners/run_paper_campaign_qwen_v5_background.sh \
  --completed-repair "$dataset_root/reviewed-finalization/report.json" \
  >> "$continuation_root/continuation.log" 2>&1
