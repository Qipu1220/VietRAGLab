#!/usr/bin/env bash
set -euo pipefail

# First promote quarantined responses that pass the current schema/offset
# validator. The transform command then reads those cache entries and sends
# only the remaining invalid documents back to the LLM.
docker compose run --rm --no-deps app \
  python /app/eval/scripts/recovery/recover_transform_failures.py \
  --dataset VlogQA \
  --prepared-dataset /app/eval/outputs/docker/VlogQA/dataset/dataset.json.gz \
  --cache-dir /app/eval/outputs/docker/VlogQA/cache

docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform \
  --dataset VlogQA \
  --prepared-dataset /app/eval/outputs/docker/VlogQA/dataset/dataset.json.gz \
  --arm extraction-anchors \
  --llm-backend openai \
  --llm-mode realtime \
  --workers 4 \
  --max-validation-retries 2 \
  --tokenizer-backend tiktoken \
  --env-file .env \
  --output-dir /app/eval/outputs/docker/VlogQA/transform \
  --cache-dir /app/eval/outputs/docker/VlogQA/cache \
  --checkpoint /app/eval/outputs/docker/VlogQA/transform/checkpoint.sqlite \
  --force
