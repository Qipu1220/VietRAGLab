#!/usr/bin/env python3
"""Wait for the current dataset's producer boundary; recover its failures once."""

import argparse
import json
import shlex
import subprocess
import sys
import time
from pathlib import Path

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json, process_status


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    with WriterLock(args.output), ProcessLog(args.output, dataset=args.dataset) as process:
        marker = args.output / "recovery-started.json"
        if marker.exists():
            process.update(status="BLOCKED", stage="prior-recovery-requires-review")
            return 1
        process.update(stage="waiting-for-producer-boundary")
        process.event("waiting-started", job_root=str(args.job_root))
        while True:
            status = process_status(args.job_root)
            process.update(producer_status=status["effective_status"], producer_stage=status.get("stage"),
                           producer_completed=status.get("completed"), producer_failures=status.get("failures"))
            if not status["writer_active"]:
                break
            time.sleep(20)
        # Recovery is restricted to the requested dataset's failed transformation.
        # An unrelated failure or user interruption must never trigger paid work.
        if not (status["status"] == "BLOCKED" and status.get("dataset") == args.dataset
                and status.get("stage") == "grounded-transformation"
                and "transformation failed for" in status.get("error", "")):
            process.update(status="PARTIAL", stage="no-eligible-transformation-boundary")
            process.event("waiting-stopped", producer=status)
            return 0
        helper = Path(__file__).with_name("recover_transform_parents.py")
        recovery = args.output / "attempt-0001"
        command = [sys.executable, str(helper), "--job-root", str(args.job_root),
                   "--assets", str(args.assets), "--dataset", args.dataset, "--output", str(recovery)]
        inventory = subprocess.run(command + ["--list-failed"], capture_output=True, text=True)
        if inventory.returncode:
            process.update(status="BLOCKED", stage="recovery-preflight-failed", error=inventory.stderr)
            return 1
        selected = json.loads(inventory.stdout)
        parents = selected["parents"]
        if not parents:
            process.update(status="BLOCKED", stage="no-matching-failed-parents")
            return 1
        atomic_json(marker, selected)
        process.update(stage="recovering-failed-parents", parents=parents)
        process.event("recovery-started", parents=parents, rounds=1)
        with (args.output / "recovery.log").open("a") as log:
            completed = subprocess.run(command + ["--parents", *parents], stdout=log, stderr=subprocess.STDOUT)
        if completed.returncode:
            process.update(status="BLOCKED", stage="recovery-incomplete", report=str(recovery / "report.json"))
            process.event("recovery-blocked", returncode=completed.returncode)
            return 1
        process.update(stage="resuming-producer")
        resumed = subprocess.run(["tmux", "new-session", "-d", "-s", args.session,
                                  shlex.join(["bash", str(args.launcher)])], capture_output=True, text=True)
        if resumed.returncode:
            process.update(status="BLOCKED", stage="producer-resume-failed", error=resumed.stderr)
            return 1
        process.update(status="SUCCEEDED", stage="producer-resume-requested", report=str(recovery / "report.json"))
        process.event("producer-resume-requested", session=args.session, launcher=str(args.launcher))
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--session", required=True)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
