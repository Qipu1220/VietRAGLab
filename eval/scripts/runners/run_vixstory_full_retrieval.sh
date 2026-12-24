#!/usr/bin/env bash
set -euo pipefail

# COVERAGE: reformulated retrieval over extraction+anchors with declared raw
# fallback/representation and BM25 for all model subsets. Rerank is a separate
# stage; this script alone is RETRIEVAL_ONLY.

root=${1:?output root is required}
reformulations=${2:?reformulations file is required}
batch_size=${3:-8}
device=${4:-cpu}
candidate_k=${5:-100}
ks=${6:-1,3,5,10,20,50,100}
force=${7:-0}

source "${VIETRAGLAB_STAGE_HELPERS:-/app/eval/scripts/common/stages.sh}"

dataset=/app/eval/datasets/VixSTORY
models=(e5 openai aiteamvn jina)
force_args=()
if [[ "$force" == 1 ]]; then
  force_args=(--force)
fi

mkdir -p "$root/runs" "$(dirname "$reformulations")"

# Evaluate every non-empty subset of the four embedding spaces. Within a
# subset, model weights are equal. Transformed parents use extraction+anchors
# 50/50; only parents absent from that subset fall back to their raw vectors.
for mask in {1..15}; do
  selected=()
  label_parts=()
  for index in "${!models[@]}"; do
    if ((mask & (1 << index))); then
      selected+=("${models[$index]}")
      label_parts+=("${models[$index]}")
    fi
  done

  count=${#selected[@]}
  case "$count" in
    1) dense_weight=1 ;;
    2) dense_weight=0.5 ;;
    3) dense_weight=0.3333333333333333 ;;
    4) dense_weight=0.25 ;;
  esac
  label=$(IFS=-; echo "${label_parts[*]}")
  run_dir="$root/runs/${label}-extraction-anchors-raw-fallback-bm25-0.3-reformulated"

  if stage_complete retrieval "$run_dir" --reformulations "$reformulations" --candidate-k "$candidate_k"; then
    echo "retrieval: reusing $label"
    continue
  fi

  index_args=()
  for model in "${selected[@]}"; do
    index_args+=(
      --raw-index "$root/indexes/${model}-raw"
      --extraction-index "$root/indexes/${model}-extraction"
      --anchor-index "$root/indexes/${model}-anchors"
      --dense-weight "$dense_weight"
    )
  done

  query_args=(--query-mode reformulated)
  if [[ -f "$reformulations" ]]; then
    query_args+=(--reformulated-queries-file "$reformulations")
  else
    query_args+=(
      --save-reformulations-file "$reformulations"
      --reformulate-batch-size 50
      --reformulate-timeout-seconds 120
      --reformulate-max-retries 2
      --reformulation-cache-dir /app/.cache/vietraglab/query-reformulations
    )
  fi

  echo "retrieval: $label ($count model(s), extraction+anchors with raw fallback, BM25=0.3)"
  python -m vietraglab.cli transform-eval \
    --dataset VixSTORY \
    --csv "$dataset/qa.csv" \
    --contexts-csv "$dataset/contexts.csv" \
    --qid-col id \
    --question-col question \
    --gold-context-ids-col gold_context_ids \
    --context-id-col context_id \
    --context-text-col text \
    --context-title-col title \
    --raw-fallback-only \
    "${index_args[@]}" \
    --bm25-alpha 0.7 \
    --bm25-k1 1.5 \
    --bm25-b 0.75 \
    --env-file .env \
    --embedding-cache-dir /app/.cache/vietraglab/embeddings \
    --batch-size "$batch_size" \
    --device "$device" \
    "${query_args[@]}" \
    --candidate-k "$candidate_k" \
    --ks "$ks" \
    --run-dir "$run_dir" \
    "${force_args[@]}"
done

python eval/scripts/reporting/summarize_vixstory_full_configs.py --root "$root"
echo "retrieval: completed all 15 model configurations"
