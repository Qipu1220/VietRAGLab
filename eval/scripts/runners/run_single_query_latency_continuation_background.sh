#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/single-query-latency-2026-10-28
mkdir -p "$job_root"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH=eval/outputs/implementations/online-mean-latency-v2-2026-10-22/src
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
exec .venv/bin/python eval/outputs/implementations/single-query-probe-v4-2026-10-28/reporting/continue_latency.py >> "$job_root/pipeline.log" 2>&1
