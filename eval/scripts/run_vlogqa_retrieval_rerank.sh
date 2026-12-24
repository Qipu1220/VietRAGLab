#!/usr/bin/env bash
# Compatibility entry point; implementation moved to runners/run_vlogqa_retrieval_rerank.sh.
set -euo pipefail
exec bash "$(dirname "${BASH_SOURCE[0]}")/runners/run_vlogqa_retrieval_rerank.sh" "$@"
