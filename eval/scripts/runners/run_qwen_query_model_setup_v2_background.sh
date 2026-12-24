#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
setup_root=eval/outputs/jobs/qwen-query-model-v2-2026-10-11
mkdir -p "$setup_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
exec .venv/bin/python eval/scripts/recovery/prepare_qwen_model.py \
  --config eval/configs/query-rewriter.qwen3-4b.json --output "$setup_root" \
  --local-files-only >> "$setup_root/setup.log" 2>&1
