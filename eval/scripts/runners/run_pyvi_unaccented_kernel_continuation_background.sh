#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/pyvi-unaccented-kernel-continuation-2026-11-13
mkdir -p "$job_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/pyvi-unaccented-kernel-continuation-2026-11-13/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
exec .venv/bin/python -m vietraglab.evaluation.unaccented_campaign \
  --assets eval/configs/research-assets.paper-q1000-qwen-model-output-v8.json \
  --source-campaign eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality \
  --previous-campaign eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-2026-11-12 \
  --query-config eval/configs/query-rewriter.qwen3-4b.json \
  --job-root "$job_root" \
  --data-root eval/outputs/pyvi-unaccented-q1000-seed42-2026-11-12 \
  --campaign-id retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13 \
  "$@" >> "$job_root/pipeline.log" 2>&1
