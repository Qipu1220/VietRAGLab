#!/usr/bin/env bash
# Compatibility entry point; implementation moved to runners/run_vixstory_full_retrieval.sh.
set -euo pipefail
exec bash "$(dirname "${BASH_SOURCE[0]}")/runners/run_vixstory_full_retrieval.sh" "$@"
