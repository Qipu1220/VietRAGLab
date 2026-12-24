#!/usr/bin/env bash
set -euo pipefail

# ViRHE4QA Full Solution primary retrieval plus single-model ablations, followed
# by Cohere reranking of every method that is best (including ties) on at least
# one of the five fixed selection metrics. This is not the 31-method all-
# experimental-methods matrix.

root=/app/eval/outputs/docker/ViRHE4QA/full-solution
raw=/app/eval/datasets/ViRHE4QA_v2.csv
dataset_dir="$root/dataset"
smoke="$root/transform-smoke"
transform="$root/transform"
indexes="$root/indexes"
runs="$root/runs"
reformulations="$root/reformulations/query_reformulations.json"
qdrant_cache="$root/qdrant-search-cache"
selection="$root/retrieval-metric-winners-five-metric.json"
log="$root/pipeline.log"
status="$root/pipeline.status"

mkdir -p "$root" "$indexes" "$runs" "$(dirname "$reformulations")"
exec > >(tee -a "$log") 2>&1

finish() {
  rc=$?
  trap - EXIT
  printf '%s\n' "$rc" > "$status"
  echo "pipeline exited with status $rc"
  exit "$rc"
}
trap finish EXIT

source "${VIETRAGLAB_STAGE_HELPERS:-/app/eval/scripts/common/stages.sh}"

retrieval_complete() {
  stage_complete retrieval "$1" --dataset-dir "$dataset_dir" --reformulations "$reformulations"
}

echo "pipeline started at $(date --iso-8601=seconds)"
test -f "$raw"
test -n "${OPENAI_API_KEY:-}"
test -n "${OPENAI_LLM_MODEL:-}"
test -s /app/secrets/cohere.txt

if stage_complete prepare "$dataset_dir"; then
  echo "reusing prepared ViRHE4QA dataset"
else
  python -m vietraglab.cli prepare \
    --csv "$raw" \
    --qid-col index \
    --seed 42 \
    --output-dir "$dataset_dir" \
    --force
fi

python - "$dataset_dir/manifest.json" <<'PY'
import hashlib
import json
import sys

manifest = json.load(open(sys.argv[1], encoding="utf-8"))
if manifest.get("num_queries") != 983 or manifest.get("num_documents") != 297:
    raise SystemExit(f"unexpected full ViRHE4QA cardinality: {manifest}")
PY

# Required bounded paid smoke. Validated responses are reused by the full run.
if stage_complete transform "$smoke"; then
  echo "reusing completed transformation smoke"
else
  python -m vietraglab.cli transform \
    --dataset ViRHE4QA \
    --prepared-dataset "$dataset_dir/dataset.json.gz" \
    --arm extraction-anchors \
    --llm-backend openai \
    --llm-mode batch \
    --workers 4 \
    --batch-poll-seconds 60 \
    --batch-state "$root/cache/transform-smoke-batch-state.json" \
    --max-sources 5 \
    --max-validation-retries 2 \
    --tokenizer-backend tiktoken \
    --env-file .env \
    --output-dir "$smoke" \
    --cache-dir "$root/cache" \
    --checkpoint "$root/checkpoints/transform-smoke.sqlite" \
    --force
fi

if stage_complete transform "$transform" --dataset-dir "$dataset_dir"; then
  echo "reusing completed full transformation"
else
  python -m vietraglab.cli transform \
    --dataset ViRHE4QA \
    --prepared-dataset "$dataset_dir/dataset.json.gz" \
    --arm extraction-anchors \
    --llm-backend openai \
    --llm-mode batch \
    --workers 4 \
    --batch-poll-seconds 60 \
    --batch-state "$root/cache/transform-batch-state.json" \
    --max-validation-retries 2 \
    --tokenizer-backend tiktoken \
    --env-file .env \
    --output-dir "$transform" \
    --cache-dir "$root/cache" \
    --checkpoint "$root/checkpoints/transform.sqlite" \
    --force
fi

build_index() {
  preset=$1
  arm=$2
  output="$indexes/$preset-$arm"
  if stage_complete index "$output" --source "$transform" --preset "$preset" --arm "$arm"; then
    echo "reusing $preset-$arm"
    return
  fi
  python -m vietraglab.cli transform-index \
    --run-dir "$transform" \
    --arm "$arm" \
    --embedding-preset "$preset" \
    --batch-size 8 \
    --device cpu \
    --embedding-cache-dir /app/.cache/vietraglab/embeddings \
    --embedding-long-input-strategy right_truncate \
    --env-file .env \
    --output-dir "$output" \
    --force
}

for preset in e5 openai aiteamvn jina; do
  build_index "$preset" extraction
  build_index "$preset" anchors
done

python -m vietraglab.cli reformulate-dataset \
  --dataset-dir "$dataset_dir" \
  --model "$OPENAI_LLM_MODEL" \
  --api-key-env OPENAI_API_KEY \
  --env-file .env \
  --batch-size 50 \
  --timeout-seconds 120 \
  --max-retries 2 \
  --cache-dir /app/.cache/vietraglab/query-reformulations \
  --output "$reformulations"

run_single() {
  name=$1
  preset=$2
  bm25_alpha=${3:-}
  output="$runs/$name-reformulated"
  if retrieval_complete "$output"; then
    echo "reusing retrieval run $name"
    return
  fi
  args=(
    python -m vietraglab.cli transform-eval
    --dataset ViRHE4QA
    --csv "$raw"
    --qid-col index
    --query-mode reformulated
    --reformulated-queries-file "$reformulations"
    --extraction-index "$indexes/$preset-extraction"
    --anchor-index "$indexes/$preset-anchors"
    --dense-weight 1
    --batch-size 8
    --device cpu
    --embedding-cache-dir /app/.cache/vietraglab/embeddings
    --candidate-k 100
    --vector-search-backend qdrant
    --qdrant-url "${QDRANT_URL:-http://qdrant:6333}"
    --qdrant-grpc-port "${QDRANT_GRPC_PORT:-6334}"
    --qdrant-prefetch-k 500
    --qdrant-workers 24
    --qdrant-hnsw-ef 192
    --qdrant-exact
    --qdrant-cache-dir "$qdrant_cache"
    --ks 1,3,5,10,20,50,100
    --run-dir "$output"
    --force
  )
  if test -n "$bm25_alpha"; then
    args+=(--bm25-alpha "$bm25_alpha" --bm25-k1 1.5 --bm25-b 0.75)
  fi
  "${args[@]}"
}

for preset in e5 openai aiteamvn jina; do
  run_single "$preset-dense" "$preset"
  run_single "$preset-bm25-hybrid" "$preset" 0.7
done
run_single bm25 e5 0

run_multi() {
  name=$1
  bm25_alpha=${2:-}
  output="$runs/$name-reformulated"
  if retrieval_complete "$output"; then
    echo "reusing retrieval run $name"
    return
  fi
  args=(
    python -m vietraglab.cli transform-eval
    --dataset ViRHE4QA
    --csv "$raw"
    --qid-col index
    --query-mode reformulated
    --reformulated-queries-file "$reformulations"
  )
  for preset in e5 openai aiteamvn jina; do
    args+=(
      --extraction-index "$indexes/$preset-extraction"
      --anchor-index "$indexes/$preset-anchors"
      --dense-weight 0.25
    )
  done
  if test -n "$bm25_alpha"; then
    args+=(--bm25-alpha "$bm25_alpha" --bm25-k1 1.5 --bm25-b 0.75)
  fi
  args+=(
    --batch-size 8
    --device cpu
    --embedding-cache-dir /app/.cache/vietraglab/embeddings
    --candidate-k 100
    --vector-search-backend qdrant
    --qdrant-url "${QDRANT_URL:-http://qdrant:6333}"
    --qdrant-grpc-port "${QDRANT_GRPC_PORT:-6334}"
    --qdrant-prefetch-k 500
    --qdrant-workers 24
    --qdrant-hnsw-ef 192
    --qdrant-exact
    --qdrant-cache-dir "$qdrant_cache"
    --ks 1,3,5,10,20,50,100
    --run-dir "$output"
    --force
  )
  "${args[@]}"
}

run_multi all-models-multi-dense
run_multi all-models-multi-bm25-hybrid 0.7

selection_output=$(python -m vietraglab.evaluation.selection \
  --mode primary-single-model-ablations \
  --runs-dir "$runs" --reformulations "$reformulations" --output "$selection")
mapfile -t winner_runs <<< "$selection_output"

if test "${#winner_runs[@]}" -eq 0; then
  echo "no metric-winning retrieval methods selected" >&2
  exit 1
fi

printf 'selected retrieval metric winners:\n'
printf '  %s\n' "${winner_runs[@]}"

primary_run="$runs/all-models-multi-bm25-hybrid-reformulated"
rerank_runs=("${winner_runs[@]}")
if ! printf '%s\n' "${winner_runs[@]}" | grep -Fxq "$primary_run"; then
  echo "primary all-model dense+BM25 is not a five-metric winner; adding strict Full Solution rerank"
  rerank_runs+=("$primary_run")
fi

for winner_run in "${rerank_runs[@]}"; do
  rerank_output="$winner_run/rerank/rerank-v4.0-pro-top50"
  if stage_complete rerank "$rerank_output" --source "$winner_run"; then
    echo "reusing completed Cohere rerank: $winner_run"
    continue
  fi
  python -m vietraglab.cli rerank \
    --backend cohere \
    --run-dir "$winner_run" \
    --model rerank-v4.0-pro \
    --api-keys-file /app/secrets/cohere.txt \
    --top-k 50 \
    --ks 1,3,5,10,20,50,100 \
    --bootstrap-samples 10000 \
    --seed 42 \
    --window-words 0 \
    --window-overlap 64 \
    --max-windows 8 \
    --max-rate-limit-retries 60 \
    --max-transient-retries 8 \
    --rate-limit-backoff-seconds 30 \
    --rate-limit-max-backoff-seconds 300 \
    --force
done

echo "selection report: $selection"
python -m vietraglab.evaluation.verification full \
  --dataset-dir "$dataset_dir" --transform "$transform" --indexes "$indexes" \
  --reformulations "$reformulations" --primary "$primary_run" \
  --output "$root/full-verification-$(date +%s).json"

echo "pipeline completed at $(date --iso-8601=seconds)"
