#!/usr/bin/env python3
"""One bounded candidate-repair round, then request the Qwen-query producer."""

import json
import os
import subprocess
import sys
from pathlib import Path

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json, process_status

ROOT = Path("eval/outputs/jobs/paper-q1000-audited-resume-2026-10-11")
OUTPUT = ROOT / "candidate-recovery"
ASSETS = Path("eval/configs/research-assets.paper-q1000-audited.json")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with WriterLock(OUTPUT), ProcessLog(OUTPUT, dataset="CSConDa") as process:
        if (OUTPUT / "repair-started.json").exists():
            process.update(status="BLOCKED", stage="prior-candidate-repair-requires-review")
            return 1
        if process_status(ROOT)["writer_active"]:
            process.update(status="BLOCKED", stage="old-writer-still-active")
            return 1
        folder = Path(__file__).parent
        base = ["--job-root", str(ROOT), "--assets", str(ASSETS), "--dataset", "CSConDa"]
        inventory = subprocess.run([sys.executable, str(folder / "recover_transform_parents.py"),
            *base, "--list-failed", "--output", str(OUTPUT / "inventory")], capture_output=True, text=True)
        if inventory.returncode:
            process.update(status="BLOCKED", stage="inventory-failed", error=inventory.stderr)
            return 1
        selected = json.loads(inventory.stdout)
        parents = selected["parents"]
        if not parents:
            process.update(status="BLOCKED", stage="no-failed-parents-to-repair")
            return 1
        command = [sys.executable, str(folder / "recover_transform_candidates.py"), *base,
                   "--parents", *parents, "--output", str(OUTPUT / "attempt-0001")]
        preflight = subprocess.run(command + ["--check"], capture_output=True, text=True)
        if preflight.returncode:
            process.update(status="BLOCKED", stage="candidate-preflight-failed", error=preflight.stderr)
            return 1
        atomic_json(OUTPUT / "preflight.json", json.loads(preflight.stdout))
        atomic_json(OUTPUT / "repair-started.json", selected)
        process.update(stage="repairing-remaining-candidates", parents=parents, max_generation_requests=3 * len(parents))
        with (OUTPUT / "repair.log").open("a") as log:
            repaired = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        report = OUTPUT / "attempt-0001/report.json"
        if repaired.returncode or json.loads(report.read_text())["status"] != "SUCCEEDED":
            process.update(status="BLOCKED", stage="candidate-repair-incomplete", report=str(report))
            return 1
        environment = dict(os.environ, VIETRAGLAB_RECOVERY_REPORT=str(report))
        resumed = subprocess.run(["tmux", "new-session", "-d", "-s", "vietraglab-paper-q1000-qwen",
            "-e", f"VIETRAGLAB_RECOVERY_REPORT={report}",
            "bash eval/scripts/runners/run_paper_campaign_qwen_background.sh"], env=environment,
            capture_output=True, text=True)
        if resumed.returncode:
            process.update(status="BLOCKED", stage="qwen-resume-failed", error=resumed.stderr)
            return 1
        process.update(status="SUCCEEDED", stage="qwen-producer-resume-requested", report=str(report))
        process.event("qwen-producer-resume-requested", report=str(report))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
