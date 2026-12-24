#!/usr/bin/env bash
set -euo pipefail

# COVERAGE: transformed extraction+anchors, four dense models, shared query
# reformulation and BM25 retrieval. This adapter intentionally stops before
# rerank, so a successful exit is RETRIEVAL_ONLY, not Full Solution completion.

root=/app/eval/outputs/docker/ViNewsQA
raw=/app/eval/datasets/ViNewsQA.csv
dataset_dir="$root/dataset-full"
transform="$root/transform"
retrieval="$root/transformed-retrieval-full"
indexes="$retrieval/indexes"
runs="$retrieval/runs"
reformulations="$retrieval/reformulations/query_reformulations.json"
log="$retrieval/pipeline-qdrant-reformulated.log"
status="$retrieval/pipeline-qdrant-reformulated.status"
qdrant_cache="$retrieval/qdrant-search-cache"

mkdir -p "$dataset_dir" "$transform" "$indexes" "$runs"
rm -f "$status"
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

echo "pipeline started at $(date --iso-8601=seconds)"

if stage_complete prepare "$dataset_dir"; then
  echo "reusing prepared full ViNewsQA dataset"
else
  python -m vietraglab.cli prepare \
    --csv "$raw" \
    --qid-col id \
    --output-dir "$dataset_dir" \
    --force
fi

python - "$dataset_dir/manifest.json" <<'PY'
import json
import sys

manifest = json.load(open(sys.argv[1], encoding="utf-8"))
if manifest.get("num_queries") != 22046 or manifest.get("num_documents") != 4414:
    raise SystemExit(f"unexpected full ViNewsQA cardinality: {manifest}")
PY

if stage_complete transform "$transform" --dataset-dir "$dataset_dir"; then
  echo "reusing completed ViNewsQA transformation"
else
  python -m vietraglab.cli transform \
    --dataset ViNewsQA \
    --prepared-dataset "$dataset_dir/dataset.json.gz" \
    --arm extraction-anchors \
    --llm-backend openai \
    --llm-mode realtime \
    --workers 4 \
    --max-validation-retries 2 \
    --tokenizer-backend tiktoken \
    --env-file .env \
    --output-dir "$transform" \
    --cache-dir "$root/cache" \
    --checkpoint "$transform/checkpoint.sqlite" \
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

test -n "${OPENAI_LLM_MODEL:-}"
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
  if stage_complete retrieval "$output" --dataset-dir "$dataset_dir" --reformulations "$reformulations"; then
    echo "reusing retrieval run $name"
    return
  fi
  args=(
    python -m vietraglab.cli transform-eval
    --dataset ViNewsQA
    --csv "$raw"
    --qid-col id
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

# Pure lexical baseline. Query embeddings are reused from e5-dense; alpha=0
# makes the final score entirely BM25 while preserving the same artifact format.
run_single bm25 e5 0

run_multi() {
  name=$1
  bm25_alpha=${2:-}
  output="$runs/$name-reformulated"
  if stage_complete retrieval "$output" --dataset-dir "$dataset_dir" --reformulations "$reformulations"; then
    echo "reusing retrieval run $name"
    return
  fi
  args=(
    python -m vietraglab.cli transform-eval
    --dataset ViNewsQA
    --csv "$raw"
    --qid-col id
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
    --qdrant-cache-dir "$qdrant_cache"
    --ks 1,3,5,10,20,50,100
    --run-dir "$output"
    --force
  )
  "${args[@]}"
}

run_multi all-models-multi-dense
run_multi all-models-multi-bm25-hybrid 0.7

echo "pipeline completed at $(date --iso-8601=seconds)"
