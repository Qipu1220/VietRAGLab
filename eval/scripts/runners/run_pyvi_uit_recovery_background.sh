#!/usr/bin/env bash
set -euo pipefail
cd ${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}
job_root=eval/outputs/jobs/pyvi-uit-query-recovery-v2-2026-11-24
snapshot=eval/outputs/implementations/pyvi-uit-query-recovery-v2-2026-11-24
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH="$snapshot/src"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_MODULES_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/vietraglab/hf-modules
export HF_HUB_CACHE=${VIETRAGLAB_ROOT:?set VIETRAGLAB_ROOT to the repository path}/.cache/huggingface/hub
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
# Both stages have writer locks; an active recovery/continuation cannot be duplicated.
if ! .venv/bin/python "$snapshot/scripts/recover_pyvi_uit_query.py" \
  --root "$job_root/query-recovery" >> "$job_root/query-recovery.log" 2>&1; then
  .venv/bin/python - "$job_root" <<'PY'
import json
import sys
from pathlib import Path
from vietraglab.evaluation.campaign_progress import atomic_json
root = Path(sys.argv[1])
state = json.loads((root / "query-recovery/process.json").read_text())
state.update(stage="single-query-recovery-failed", succeeded_methods=4020, total_methods=4231)
atomic_json(root / "process.json", state)
(root / "STATUS.md").write_text("Status: BLOCKED\nCompleted: 4020/4231\nSee query-recovery/process.json and query-recovery.log\n")
PY
  exit 1
fi
exec .venv/bin/python "$snapshot/scripts/continue_pyvi_uit_recovery.py" \
  --root "$job_root" >> "$job_root/pipeline.log" 2>&1
