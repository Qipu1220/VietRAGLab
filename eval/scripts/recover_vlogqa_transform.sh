#!/usr/bin/env bash
# Compatibility entry point; implementation moved to recovery/recover_vlogqa_transform.sh.
set -euo pipefail
exec bash "$(dirname "${BASH_SOURCE[0]}")/recovery/recover_vlogqa_transform.sh" "$@"
