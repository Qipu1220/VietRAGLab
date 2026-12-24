#!/usr/bin/env bash
set -euo pipefail

# COVERAGE: transformed extraction+anchors, four dense models, one shared query
# reformulation, BM25, Qdrant retrieval and Cohere rerank. The retrieval matrix
# contains BM25 plus dense-only and dense+BM25 for every non-empty subset of the
# four models (31 methods). Every hybrid method is reranked (15 methods). Rerank
# consumes its reformulated retrieval artifact; it must never use original query.

root=${VLOGQA_OUTPUT_ROOT:-/app/eval/outputs/docker/VlogQA/transformed-retrieval}
transform=${VLOGQA_TRANSFORM_DIR:-/app/eval/outputs/docker/VlogQA/transform}
dataset_dir=${VLOGQA_DATASET_DIR:-/app/eval/outputs/docker/VlogQA/dataset}
dataset=/app/eval/datasets/VlogQA_2.csv
indexes=${VLOGQA_INDEXES_DIR:-$root/indexes}
max_queries=${VLOGQA_MAX_QUERIES:-}
sample_seed=${VLOGQA_SAMPLE_SEED:-42}
runs="$root/runs"
reformulations="$root/reformulations/query_reformulations.json"
reformulation_source=${VLOGQA_REFORMULATION_SOURCE:-}
qdrant_cache="$root/qdrant-search-cache-reformulated"
log="$root/pipeline-qdrant-reformulated.log"
status="$root/pipeline-qdrant-reformulated.status"

mkdir -p "$indexes" "$runs" "$(dirname "$reformulations")" "$qdrant_cache"
exec > >(tee -a "$log") 2>&1
printf '%s\n' RUNNING > "$status"

finish() {
  rc=$?
  trap - EXIT
  printf '%s\n' "$rc" > "$status"
  echo "pipeline exited with status $rc"
  exit "$rc"
}
trap finish EXIT

source "${VIETRAGLAB_STAGE_HELPERS:-/app/eval/scripts/common/stages.sh}"

echo "pipeline started at $(date --iso-8601=seconds)"
test -f "$transform/manifest.json"
test -s /app/secrets/cohere.txt
test -n "${OPENAI_LLM_MODEL:-}"

if ! stage_complete prepare "$dataset_dir"; then
  prepare_args=(
    python -m vietraglab.cli prepare
    --csv "$dataset"
    --prefer-unique-docs
    --retain-corpus
    --sample-seed "$sample_seed"
    --output-dir "$dataset_dir"
    --force
  )
  if test -n "$max_queries"; then
    prepare_args+=(--max-queries "$max_queries")
  fi
  "${prepare_args[@]}"
fi

python - "$dataset_dir/manifest.json" "$max_queries" "$sample_seed" <<'PY'
import json
import sys

path, expected_max, expected_seed = sys.argv[1:]
manifest = json.load(open(path, encoding="utf-8"))
if expected_max and manifest.get("max_queries") != int(expected_max):
    raise SystemExit(f"prepared dataset max_queries mismatch: {manifest.get('max_queries')} != {expected_max}")
if manifest.get("sample_seed") != int(expected_seed):
    raise SystemExit(f"prepared dataset seed mismatch: {manifest.get('sample_seed')} != {expected_seed}")
if expected_max and manifest.get("prefer_unique_docs") is not True:
    raise SystemExit("prepared dataset must use prefer_unique_docs")
if expected_max and manifest.get("retain_corpus") is not True:
    raise SystemExit("prepared dataset must retain the complete corpus")
print(
    f"verified prepared dataset: {manifest['num_queries']} queries / "
    f"{manifest['num_documents']} documents"
)
PY


stage_complete transform "$transform" --dataset-dir "$dataset_dir"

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

if ! test -f "$reformulations" && test -n "$reformulation_source"; then
  python /app/eval/scripts/common/subset_query_reformulations.py \
    --dataset-dir "$dataset_dir" \
    --source "$reformulation_source" \
    --output "$reformulations"
fi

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

run_retrieval() {
  run_dir=$1
  bm25_alpha=$2
  shift 2
  selected=("$@")
  if stage_complete retrieval "$run_dir" --dataset-dir "$dataset_dir" --reformulations "$reformulations"; then
    verify_reformulated_artifact "$run_dir/artifact.json.gz"
    echo "reusing completed retrieval: $run_dir"
    return
  fi

  model_count=${#selected[@]}
  dense_weight=$(python - "$model_count" <<'PY'
import sys
print(f"{1 / int(sys.argv[1]):.12g}")
PY
)
  args=(
    python -m vietraglab.cli transform-eval
    --dataset VlogQA
    --csv "$dataset"
    --query-mode reformulated
    --reformulated-queries-file "$reformulations"
  )
  if test -n "$max_queries"; then
    args+=(
      --max-queries "$max_queries"
      --prefer-unique-docs
      --retain-corpus
      --sample-seed "$sample_seed"
    )
  fi
  for preset in "${selected[@]}"; do
    args+=(
      --extraction-index "$indexes/$preset-extraction"
      --anchor-index "$indexes/$preset-anchors"
      --dense-weight "$dense_weight"
    )
  done
  if [[ "$bm25_alpha" != none ]]; then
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
    --qdrant-cache-dir "$qdrant_cache"
    --ks 1,3,5,10,20,50,100
    --run-dir "$run_dir"
    --force
  )
  "${args[@]}"
  verify_reformulated_artifact "$run_dir/artifact.json.gz"
}

verify_reformulated_artifact() {
  stage_complete retrieval "$(dirname "$1")" --dataset-dir "$dataset_dir" --reformulations "$reformulations"
}

models=(e5 openai aiteamvn jina)
hybrid_runs=()

# BM25 uses one dense branch only to satisfy the transformed evaluator schema;
# alpha=0 means the final score/ranking is purely BM25.
run_retrieval "$runs/bm25-reformulated" 0 e5

for mask in $(seq 1 15); do
  selected=()
  for index in "${!models[@]}"; do
    if ((mask & (1 << index))); then
      selected+=("${models[$index]}")
    fi
  done

  if ((${#selected[@]} == 1)); then
    label=${selected[0]}
    dense_run="$runs/$label-dense-reformulated"
    hybrid_run="$runs/$label-bm25-hybrid-reformulated"
  else
    label=$(IFS=-; echo "${selected[*]}")
    if ((${#selected[@]} == 4)); then
      label=all-models
    fi
    dense_run="$runs/$label-multi-dense-reformulated"
    hybrid_run="$runs/$label-multi-hybrid-reformulated"
  fi

  run_retrieval "$dense_run" none "${selected[@]}"
  run_retrieval "$hybrid_run" 0.7 "${selected[@]}"
  hybrid_runs+=("$hybrid_run")
done

python -m vietraglab.evaluation.selection \
  --runs-dir "$runs" --reformulations "$reformulations" \
  --output "$root/retrieval-metric-winners-five-metric.json"

python /app/eval/scripts/runners/rerank_union.py \
  --selection "$root/retrieval-metric-winners-five-metric.json" \
  --runs-dir "$runs" \
  --api-keys-file /app/secrets/cohere.txt \
  --checkpoint "$root/rerank-selected-union-checkpoint.jsonl" \
  --model rerank-v4.0-pro \
  --top-k 50 \
  --bootstrap-samples 10000 \
  --seed 42

python /app/eval/scripts/reporting/summarize_vlogqa_full_methods.py \
  --runs-dir "$runs" \
  --selection "$root/retrieval-metric-winners-five-metric.json" \
  --output-dir "$root/summary"

python -m vietraglab.evaluation.verification full \
  --dataset-dir "$dataset_dir" --transform "$transform" --indexes "$indexes" \
  --reformulations "$reformulations" --primary "$runs/all-models-multi-hybrid-reformulated" \
  --output "$root/full-verification-$(date +%s).json"

echo "pipeline completed at $(date --iso-8601=seconds)"
