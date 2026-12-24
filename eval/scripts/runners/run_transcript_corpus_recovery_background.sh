#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12
recovery_root="$job_root/transcript-recovery-v1"
mkdir -p "$recovery_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/qwen-query-v5-2026-10-12/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
.venv/bin/python eval/scripts/recovery/recover_transcript_corpus.py \
  --job-root "$job_root" --assets eval/configs/research-assets.paper-q1000-qwen-v5.json \
  --cache-root "$recovery_root/generation-cache" --output "$recovery_root/smoke" \
  --parents doc-000982 doc-000765 doc-000155 doc-000306 doc-000101 \
  >> "$recovery_root/recovery.log" 2>&1
.venv/bin/python eval/scripts/recovery/recover_transcript_corpus.py \
  --job-root "$job_root" --assets eval/configs/research-assets.paper-q1000-qwen-v5.json \
  --cache-root "$recovery_root/generation-cache" --output "$recovery_root/corpus" \
  --smoke-report "$recovery_root/smoke/report.json" \
  >> "$recovery_root/recovery.log" 2>&1
exec .venv/bin/python eval/scripts/recovery/continue_corpus_campaign.py \
  --job-root "$job_root" --assets eval/configs/research-assets.paper-q1000-qwen-v5.json \
  --output "$job_root/corpus-continuation" \
  --runner eval/scripts/runners/run_paper_campaign_qwen_v5_background.sh \
  --completed-repair "$recovery_root/corpus/report.json" \
  >> "$job_root/corpus-continuation/continuation.log" 2>&1
