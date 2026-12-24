#!/usr/bin/env bash
set -euo pipefail

# ALQAC primary Full Solution: prepare/deduplicate at a 1,000-query cap while
# retaining the complete corpus, grounded extraction+anchors, all four dense
# spaces, shared query reformulation, BM25 fusion, retrieval and Cohere rerank.

root=${ALQAC_OUTPUT_ROOT:-/app/eval/outputs/docker/ALQAC/full-solution-q1000}
dataset=/app/eval/datasets/ALQAC.csv
dataset_dir="$root/dataset"
smoke="$root/transform-smoke"
transform="$root/transform"
indexes="$root/indexes"
runs="$root/runs"
primary="$runs/all-models-multi-bm25-hybrid-reformulated"
reformulations="$root/reformulations/query_reformulations.json"
qdrant_cache="$root/qdrant-search-cache"
log="$root/pipeline.log"
status="$root/pipeline.status"
sample_seed=${ALQAC_SAMPLE_SEED:-42}
max_queries=${ALQAC_MAX_QUERIES:-1000}
workers=${ALQAC_WORKERS:-4}
llm_mode=${ALQAC_LLM_MODE:-realtime}

mkdir -p "$root" "$indexes" "$runs" "$(dirname "$reformulations")" "$qdrant_cache"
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

retrieval_complete() {
  stage_complete retrieval "$1" --dataset-dir "$dataset_dir" --reformulations "$reformulations"
}

echo "pipeline started at $(date --iso-8601=seconds)"
echo "preflight: dataset=ALQAC source=$dataset scope=max-$max_queries-queries/full-corpus seed=$sample_seed"
echo "preflight: query_mode=reformulated dense=e5,openai,aiteamvn,jina weights=0.25-each"
echo "preflight: representations=extraction,anchors weights=0.5-each BM25=dense-0.7/lexical-0.3 k1=1.5 b=0.75"
echo "preflight: candidate_k=100 reranker=cohere/rerank-v4.0-pro top_k=50 bootstrap=10000 seed=42"
echo "preflight: output_root=$root vector_backend=qdrant exact=true prefetch=500 hnsw_ef=192"

test -f "$dataset"
test -n "${OPENAI_API_KEY:-}"
test -n "${OPENAI_LLM_MODEL:-}"
test -s /app/secrets/cohere.txt

if stage_complete prepare "$dataset_dir"; then
  echo "reusing prepared ALQAC dataset"
else
  python -m vietraglab.cli prepare \
    --csv "$dataset" \
    --max-queries "$max_queries" \
    --prefer-unique-docs \
    --retain-corpus \
    --sample-seed "$sample_seed" \
    --output-dir "$dataset_dir" \
    --force
fi

python - "$dataset_dir/manifest.json" "$max_queries" "$sample_seed" <<'PY'
import json
import sys

path, expected_max, expected_seed = sys.argv[1:]
manifest = json.load(open(path, encoding="utf-8"))
if manifest.get("max_queries") != int(expected_max):
    raise SystemExit(f"prepared max_queries mismatch: {manifest.get('max_queries')} != {expected_max}")
if manifest.get("sample_seed") != int(expected_seed):
    raise SystemExit(f"prepared sample_seed mismatch: {manifest.get('sample_seed')} != {expected_seed}")
if manifest.get("prefer_unique_docs") is not True or manifest.get("retain_corpus") is not True:
    raise SystemExit("prepared dataset must prefer unique documents and retain the complete corpus")
if manifest.get("num_queries") != 530 or manifest.get("num_documents") != 304:
    raise SystemExit(f"unexpected ALQAC cardinality: {manifest}")
if manifest.get("corpus_sha256") != "962f17b9f12f0aa2efe2712a5babd62955a6e987290d0a96658cc243e9d98022":
    raise SystemExit("ALQAC corpus hash changed; refusing to reuse downstream artifacts")
if manifest.get("dataset_sha256") != "569ee63ace9f7ed0617a772a0538ca1d595c6700eae7deba78d4de66aa098ec8":
    raise SystemExit("ALQAC dataset hash changed; refusing to reuse downstream artifacts")
print("verified prepared ALQAC: 530 queries / 304 deduplicated documents / full corpus")
PY

# A bounded paid smoke seeds the same validated response cache as the full run.
if stage_complete transform "$smoke"; then
  echo "reusing validated ALQAC transformation smoke"
else
  smoke_args=(
    python -m vietraglab.cli transform
    --dataset ALQAC
    --prepared-dataset "$dataset_dir/dataset.json.gz"
    --arm extraction-anchors
    --llm-backend openai
    --llm-mode "$llm_mode"
    --workers "$workers"
    --max-sources 5
    --max-validation-retries 2
    --tokenizer-backend tiktoken
    --env-file .env
    --output-dir "$smoke"
    --cache-dir "$root/cache"
    --checkpoint "$root/checkpoints/transform-smoke.sqlite"
    --force
  )
  if test "$llm_mode" = batch; then
    smoke_args+=(--batch-poll-seconds 60 --batch-state "$root/cache/transform-smoke-batch-state.json")
  fi
  "${smoke_args[@]}"
fi

if stage_complete transform "$transform" --dataset-dir "$dataset_dir"; then
  echo "reusing validated complete ALQAC transformation"
else
  transform_args=(
    python -m vietraglab.cli transform
    --dataset ALQAC
    --prepared-dataset "$dataset_dir/dataset.json.gz"
    --arm extraction-anchors
    --llm-backend openai
    --llm-mode "$llm_mode"
    --workers "$workers"
    --max-validation-retries 2
    --tokenizer-backend tiktoken
    --env-file .env
    --output-dir "$transform"
    --cache-dir "$root/cache"
    --checkpoint "$root/checkpoints/transform.sqlite"
    --force
  )
  if test "$llm_mode" = batch; then
    transform_args+=(--batch-poll-seconds 60 --batch-state "$root/cache/transform-batch-state.json")
  fi
  "${transform_args[@]}"
fi

build_index() {
  preset=$1
  arm=$2
  output="$indexes/$preset-$arm"
  if stage_complete index "$output" --source "$transform" --preset "$preset" --arm "$arm"; then
    echo "reusing index $preset-$arm"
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

# This command validates an existing v2 artifact or its cache before reuse. An
# obsolete v1 artifact is intentionally not accepted by the current contract.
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

if retrieval_complete "$primary"; then
  echo "reusing completed primary retrieval"
else
  retrieval_args=(
    python -m vietraglab.cli transform-eval
    --dataset ALQAC
    --csv "$dataset"
    --max-queries "$max_queries"
    --prefer-unique-docs
    --retain-corpus
    --sample-seed "$sample_seed"
    --query-mode reformulated
    --reformulated-queries-file "$reformulations"
  )
  for preset in e5 openai aiteamvn jina; do
    retrieval_args+=(
      --extraction-index "$indexes/$preset-extraction"
      --anchor-index "$indexes/$preset-anchors"
      --dense-weight 0.25
    )
  done
  retrieval_args+=(
    --bm25-alpha 0.7
    --bm25-k1 1.5
    --bm25-b 0.75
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
    --run-dir "$primary"
    --force
  )
  "${retrieval_args[@]}"
fi

rerank_output="$primary/rerank/rerank-v4.0-pro-top50"
if stage_complete rerank "$rerank_output" --source "$primary"; then
  echo "reusing completed Cohere rerank"
else
  python -m vietraglab.cli rerank \
    --backend cohere \
    --run-dir "$primary" \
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
fi

python -m vietraglab.evaluation.verification full \
  --dataset-dir "$dataset_dir" --transform "$transform" --indexes "$indexes" \
  --reformulations "$reformulations" --primary "$primary" \
  --output "$root/full-verification-$(date +%s).json"

echo "pipeline completed at $(date --iso-8601=seconds)"
