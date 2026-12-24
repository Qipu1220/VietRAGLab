#!/usr/bin/env bash
# Return 1 only for a missing stage. Invalid existing evidence stops the runner
# so cleanup/resume never overwrites a paid artifact to repair its status.
stage_complete() {
  local kind=$1 path=$2 rc=0
  shift 2
  python -m vietraglab.evaluation.verification check --kind "$kind" --path "$path" "$@" || rc=$?
  if ((rc > 1)); then
    echo "BLOCKED/PARTIAL: existing $kind evidence is invalid at $path; preserve it and inspect before resume" >&2
    exit "$rc"
  fi
  return "$rc"
}
