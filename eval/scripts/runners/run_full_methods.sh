#!/usr/bin/env bash
set -euo pipefail

# Generic transformed all-experimental-methods benchmark (EduCoQA defaults):
#   - full frozen corpus;
#   - OpenAI Batch transformation with configurable concurrent shards;
#   - extraction + anchors indexed by all four dense presets;
#   - one shared reformulated-query artifact;
#   - 31 retrieval methods;
#   - Cohere rerank only for the union of winners on the five fixed metrics.

dataset=${BENCHMARK_DATASET:-EduCoQA}
root=${BENCHMARK_ROOT:-${EDUCOQA_ROOT:-/app/eval/outputs/docker/EduCoQA/full-methods-batch}}
workers=${BENCHMARK_WORKERS:-${EDUCOQA_WORKERS:-4}}
device=${BENCHMARK_DEVICE:-${EDUCOQA_DEVICE:-cpu}}
raw=${BENCHMARK_RAW:-/app/eval/datasets/EduCoQA.csv}
qrels=${BENCHMARK_QRELS:-}
qrels_qid_col=${BENCHMARK_QRELS_QID_COL:-query-id}
qrels_docid_col=${BENCHMARK_QRELS_DOCID_COL:-corpus-id}
qrels_rel_col=${BENCHMARK_QRELS_REL_COL:-score}
dataset_dir=${BENCHMARK_DATASET_DIR:-$root/dataset}
expected_queries=${BENCHMARK_EXPECTED_QUERIES:-511}
expected_documents=${BENCHMARK_EXPECTED_DOCUMENTS:-262}
max_queries=${BENCHMARK_MAX_QUERIES:-}
prefer_unique_docs=${BENCHMARK_PREFER_UNIQUE_DOCS:-0}
retain_corpus=${BENCHMARK_RETAIN_CORPUS:-0}
sample_seed=${BENCHMARK_SAMPLE_SEED:-42}
selection_metrics=${BENCHMARK_SELECTION_METRICS:-Precision@1,Recall@10,MRR@10,nDCG@10,Recall@20}
smoke="$root/transform-smoke"
reuse_transform=${BENCHMARK_REUSE_TRANSFORM:-}
transform=${reuse_transform:-$root/transform}
indexes="$root/indexes"
runs="$root/runs"
reformulations="$root/reformulations/query_reformulations.json"
selection=${BENCHMARK_SELECTION_FILE:-$root/retrieval-metric-winners-five-metric.json}
log="$root/pipeline.log"
status="$root/pipeline.status"

mkdir -p "$root" "$indexes" "$runs" "$(dirname "$reformulations")" \
  "$root/cache" "$root/checkpoints"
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

rerank_complete() {
  stage_complete rerank "$1" --source "$(dirname "$(dirname "$1")")"
}

index_path() {
  preset=$1
  arm=$2
  case "$preset-$arm" in
    e5-extraction) echo "${BENCHMARK_E5_EXTRACTION_INDEX:-$indexes/e5-extraction}" ;;
    e5-anchors) echo "${BENCHMARK_E5_ANCHORS_INDEX:-$indexes/e5-anchors}" ;;
    openai-extraction) echo "${BENCHMARK_OPENAI_EXTRACTION_INDEX:-$indexes/openai-extraction}" ;;
    openai-anchors) echo "${BENCHMARK_OPENAI_ANCHORS_INDEX:-$indexes/openai-anchors}" ;;
    aiteamvn-extraction) echo "${BENCHMARK_AITEAMVN_EXTRACTION_INDEX:-$indexes/aiteamvn-extraction}" ;;
    aiteamvn-anchors) echo "${BENCHMARK_AITEAMVN_ANCHORS_INDEX:-$indexes/aiteamvn-anchors}" ;;
    jina-extraction) echo "${BENCHMARK_JINA_EXTRACTION_INDEX:-$indexes/jina-extraction}" ;;
    jina-anchors) echo "${BENCHMARK_JINA_ANCHORS_INDEX:-$indexes/jina-anchors}" ;;
    *) echo "unknown index branch: $preset-$arm" >&2; return 1 ;;
  esac
}

if [[ "$selection_metrics" != Precision@1,Recall@10,MRR@10,nDCG@10,Recall@20 ]]; then
  echo "canonical selection requires exactly five metrics; refusing changed config before paid work" >&2
  exit 2
fi

echo "pipeline started at $(date --iso-8601=seconds)"
echo "dataset=$dataset root=$root batch_workers=$workers device=$device"
echo "preflight: source=$raw qrels=${qrels:-inline}"
echo "preflight: scope=max-${max_queries:-all}-queries/full-corpus=$retain_corpus sample_seed=$sample_seed"
echo "preflight: query_mode=reformulated dense=e5,openai,aiteamvn,jina representations=extraction,anchors"
echo "preflight: model_weights=equal representation_weights=0.5/0.5 dense_bm25=0.7/0.3 candidate_k=100"
echo "preflight: reranker=cohere/rerank-v4.0-pro top_k=50 bootstrap=10000 seed=42 output_root=$root"
echo "preflight: transform=${reuse_transform:-new} index_overrides=${BENCHMARK_REUSE_INDEXES:-0}"
test -f "$raw"
if test -n "$qrels"; then test -f "$qrels"; fi
test -n "${OPENAI_API_KEY:-}"
test -n "${OPENAI_LLM_MODEL:-}"
test -s /app/secrets/cohere.txt

# Stage 0: freeze the complete dataset. Force permits recovery from an
# incomplete local prepare stage; cardinality and downstream hashes are checked.
if stage_complete prepare "$dataset_dir"; then
  echo "reusing prepared $dataset dataset"
else
  prepare_args=(python -m vietraglab.cli prepare --csv "$raw" --qid-col qid --sample-seed "$sample_seed" --output-dir "$dataset_dir" --force)
  if test -n "$qrels"; then
    prepare_args+=(--qrels "$qrels" --qrels-qid-col "$qrels_qid_col" --qrels-docid-col "$qrels_docid_col" --qrels-rel-col "$qrels_rel_col")
  fi
  if test -n "$max_queries"; then prepare_args+=(--max-queries "$max_queries"); fi
  if test "$prefer_unique_docs" = 1; then prepare_args+=(--prefer-unique-docs); fi
  if test "$retain_corpus" = 1; then prepare_args+=(--retain-corpus); fi
  "${prepare_args[@]}"
fi

python - "$dataset_dir/manifest.json" "$dataset" "$expected_queries" "$expected_documents" "$max_queries" "$prefer_unique_docs" "$retain_corpus" "$sample_seed" "$qrels" <<'PY'
import json
import sys

manifest = json.load(open(sys.argv[1], encoding="utf-8"))
dataset, expected_queries, expected_documents = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
max_queries, prefer_unique_docs = sys.argv[5], sys.argv[6] == "1"
retain_corpus, sample_seed = sys.argv[7] == "1", int(sys.argv[8])
qrels = sys.argv[9]
if manifest.get("num_queries") != expected_queries or manifest.get("num_documents") != expected_documents:
    raise SystemExit(f"unexpected {dataset} cardinality: {manifest}")
if max_queries and manifest.get("max_queries") != int(max_queries):
    raise SystemExit(f"unexpected {dataset} max_queries: {manifest}")
if prefer_unique_docs and manifest.get("prefer_unique_docs") is not True:
    raise SystemExit(f"{dataset} was not prepared with prefer_unique_docs: {manifest}")
if manifest.get("retain_corpus") is not retain_corpus:
    raise SystemExit(f"unexpected {dataset} retain_corpus: {manifest}")
if manifest.get("sample_seed") != sample_seed:
    raise SystemExit(f"unexpected {dataset} sample_seed: {manifest}")
if (manifest.get("source_qrels") or "") != qrels:
    raise SystemExit(f"unexpected {dataset} qrels source: {manifest}")
print(f"verified {dataset} cardinality: {expected_queries} queries / {expected_documents} documents")
PY

# Stage 1a: required bounded paid smoke for a new transformation. A separately
# validated complete transform makes another paid smoke redundant.
if test -n "$reuse_transform"; then
  echo "reusing complete transformation; paid smoke is not repeated"
elif stage_complete transform "$smoke"; then
  echo "reusing completed transformation smoke"
else
  python -m vietraglab.cli transform \
    --dataset "$dataset" \
    --prepared-dataset "$dataset_dir/dataset.json.gz" \
    --max-sources 5 \
    --arm extraction-anchors \
    --llm-backend openai \
    --llm-mode batch \
    --workers "$workers" \
    --batch-poll-seconds 60 \
    --batch-state "$root/cache/transform-smoke-batch-state.json" \
    --max-validation-retries 2 \
    --max-consecutive-failures 20 \
    --tokenizer-backend tiktoken \
    --env-file .env \
    --output-dir "$smoke" \
    --cache-dir "$root/cache/transform" \
    --checkpoint "$root/checkpoints/transform-smoke.sqlite" \
    --force
fi

# Stage 1b: complete extraction + anchors transformation. When an existing
# transform is supplied, verify its complete parent catalog against the newly
# prepared full corpus before allowing any downstream reuse.
if stage_complete transform "$transform" --dataset-dir "$dataset_dir"; then
  echo "reusing verified transformation"
elif test -n "$reuse_transform"; then
  echo "BLOCKED/PARTIAL: requested reusable transform is missing: $reuse_transform" >&2
  exit 2
else
  python -m vietraglab.cli transform \
    --dataset "$dataset" \
    --prepared-dataset "$dataset_dir/dataset.json.gz" \
    --arm extraction-anchors \
    --llm-backend openai \
    --llm-mode batch \
    --workers "$workers" \
    --batch-poll-seconds 60 \
    --batch-state "$root/cache/transform-batch-state.json" \
    --max-validation-retries 2 \
    --max-consecutive-failures 20 \
    --tokenizer-backend tiktoken \
    --env-file .env \
    --output-dir "$transform" \
    --cache-dir "$root/cache/transform" \
    --checkpoint "$root/checkpoints/transform.sqlite" \
    --force
fi

# Stage 2: eight independent transformed indexes.
build_index() {
  preset=$1
  arm=$2
  output=$(index_path "$preset" "$arm")
  if stage_complete index "$output" --source "$transform" --preset "$preset" --arm "$arm"; then
    echo "reusing $preset-$arm"
    return
  fi
  python -m vietraglab.cli transform-index \
    --run-dir "$transform" \
    --arm "$arm" \
    --embedding-preset "$preset" \
    --batch-size 8 \
    --device "$device" \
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

# Reuse is admitted only when every branch covers the exact frozen parent
# catalog and shares the transformation/serialization fingerprint.
index_audit_args=()
for preset in e5 openai aiteamvn jina; do
  index_audit_args+=(--index "$(index_path "$preset" extraction)" --index "$(index_path "$preset" anchors)")
done
python -m vietraglab.evaluation.verification audit-indexes \
  --dataset-dir "$dataset_dir" --transform "$transform" \
  "${index_audit_args[@]}" --output "$root/reuse-audit-$(date +%s).json"

# Stage 3: one persisted reformulation file shared by all 31 methods.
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

# Stage 4: generic transformed retrieval for one non-empty model subset.
run_retrieval() {
  output=$1
  bm25_alpha=$2
  shift 2
  selected=("$@")
  if retrieval_complete "$output"; then
    echo "reusing retrieval run $(basename "$output")"
    return
  fi

  weight=$(python - "${#selected[@]}" <<'PY'
import sys
print(1.0 / int(sys.argv[1]))
PY
)
  args=(
    python -m vietraglab.cli transform-eval
    --dataset "$dataset"
    --csv "$raw"
    --qid-col qid
    --sample-seed "$sample_seed"
    --query-mode reformulated
    --reformulated-queries-file "$reformulations"
  )
  if test -n "$max_queries"; then args+=(--max-queries "$max_queries"); fi
  if test -n "$qrels"; then
    args+=(--qrels "$qrels" --qrels-qid-col "$qrels_qid_col" --qrels-docid-col "$qrels_docid_col" --qrels-rel-col "$qrels_rel_col")
  fi
  if test "$prefer_unique_docs" = 1; then args+=(--prefer-unique-docs); fi
  if test "$retain_corpus" = 1; then args+=(--retain-corpus); fi
  for preset in "${selected[@]}"; do
    args+=(
      --extraction-index "$(index_path "$preset" extraction)"
      --anchor-index "$(index_path "$preset" anchors)"
      --dense-weight "$weight"
    )
  done
  if test "$bm25_alpha" != none; then
    args+=(--bm25-alpha "$bm25_alpha" --bm25-k1 1.5 --bm25-b 0.75)
  fi
  args+=(
    --extraction-weight 0.5
    --anchor-weight 0.5
    --batch-size 8
    --device "$device"
    --embedding-cache-dir /app/.cache/vietraglab/embeddings
    --candidate-k 100
    --vector-search-backend numpy
    --ks 1,3,5,10,20,50,100
    --env-file .env
    --run-dir "$output"
    --force
  )
  "${args[@]}"
}

models=(e5 openai aiteamvn jina)

# Pure BM25. Alpha zero makes the final ranking lexical; the E5 pair only
# satisfies the transformed evaluator's branch schema.
run_retrieval "$runs/bm25-reformulated" 0 e5

# Every non-empty subset: 15 dense-only + 15 dense+BM25.
for mask in $(seq 1 15); do
  selected=()
  for index in "${!models[@]}"; do
    if ((mask & (1 << index))); then
      selected+=("${models[$index]}")
    fi
  done
  label=$(IFS=-; echo "${selected[*]}")
  if ((${#selected[@]} == 1)); then
    dense_name="$label-dense-reformulated"
    hybrid_name="$label-bm25-hybrid-reformulated"
  else
    if ((${#selected[@]} == 4)); then
      label=all-models
    fi
    dense_name="$label-multi-dense-reformulated"
    hybrid_name="$label-multi-hybrid-reformulated"
  fi
  run_retrieval "$runs/$dense_name" none "${selected[@]}"
  run_retrieval "$runs/$hybrid_name" 0.7 "${selected[@]}"
done

# Stage 5a: verify the complete matrix and persist the winner selection before
# any paid Cohere call. Only the five canonical selection metrics participate.
selection_output=$(python -m vietraglab.evaluation.selection \
  --runs-dir "$runs" --reformulations "$reformulations" \
  --metrics "$selection_metrics" --output "$selection")
mapfile -t winner_runs <<< "$selection_output"

if test "${#winner_runs[@]}" -eq 0; then
  echo "no retrieval winner selected" >&2
  exit 1
fi
printf 'selected retrieval winners (%s):\n' "${#winner_runs[@]}"
printf '  %s\n' "${winner_runs[@]}"

# Stage 5b: rerank selected winners and always include the strict primary Full
# Solution method even when it is not a selection-metric winner.
primary_run="$runs/all-models-multi-hybrid-reformulated"
rerank_runs=("${winner_runs[@]}")
if ! printf '%s\n' "${winner_runs[@]}" | grep -Fxq "$primary_run"; then
  echo "primary all-model dense+BM25 is not a selection winner; adding mandatory primary rerank"
  rerank_runs+=("$primary_run")
fi

for winner_run in "${rerank_runs[@]}"; do
  rerank_output="$winner_run/rerank/rerank-v4.0-pro-top50"
  if rerank_complete "$rerank_output"; then
    echo "reusing completed Cohere rerank: $(basename "$winner_run")"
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
    --output-dir "$rerank_output" \
    --force
done

echo "selection report: $selection"
python -m vietraglab.evaluation.verification full \
  --dataset-dir "$dataset_dir" --transform "$transform" --indexes "$indexes" \
  --reformulations "$reformulations" --primary "$primary_run" \
  --output "$root/full-verification-$(date +%s).json"

echo "pipeline completed at $(date --iso-8601=seconds)"
