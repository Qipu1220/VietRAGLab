#!/usr/bin/env python3
"""Repair failed corpus parents once per dataset, then resume a frozen campaign.

Run under the campaign snapshot's PYTHONPATH. This supervisor never changes the
producer, query policy, source sample, factual audit or validated paid caches.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json, process_status
from vietraglab.evaluation.experiment_matrix import DATASETS
from vietraglab.evaluation.experiment_search import sha256


def repair_dataset(args, state, process):
    dataset = state.get("dataset")
    if state.get("stage") != "grounded-transformation" or dataset not in DATASETS:
        raise ValueError(f"producer requires intervention at {state.get('stage')}: {state.get('error')}")
    directory = args.output / dataset
    directory.mkdir(exist_ok=True)
    attempt = directory / "attempt-0001"
    report_path = attempt / "report.json"
    if (directory / "repair-started.json").exists():
        # Preserve a prior attempt; never silently repeat a paid repair round.
        raise ValueError(f"bounded repair already attempted for {dataset}; inspect {report_path}")
    folder = Path(__file__).parent
    base = ["--job-root", str(args.job_root), "--assets", str(args.assets), "--dataset", dataset]
    inventory = subprocess.run([sys.executable, str(folder / "recover_transform_parents.py"),
        *base, "--list-failed", "--output", str(directory / "inventory")], capture_output=True, text=True)
    if inventory.returncode:
        raise ValueError(f"failed-parent inventory: {inventory.stderr}")
    selected = json.loads(inventory.stdout)
    parents = selected["parents"]
    if not parents:
        raise ValueError("no exact-contract failed parents; do not guess or rerun paid work")
    command = [sys.executable, str(folder / "recover_transform_candidates.py"), *base,
               "--parents", *parents, "--output", str(attempt)]
    preflight = subprocess.run(command + ["--check"], capture_output=True, text=True)
    if preflight.returncode:
        raise ValueError(f"candidate repair preflight: {preflight.stderr}")
    atomic_json(directory / "preflight.json", json.loads(preflight.stdout))
    atomic_json(directory / "repair-started.json", selected)
    process.update(stage="repairing-corpus-parents", dataset=dataset, parents=parents,
                   repair_process=str(attempt / "process.json"), max_generation_requests=3 * len(parents))
    process.event("corpus-repair-started", dataset=dataset, parents=parents)
    with (directory / "repair.log").open("a") as stream:
        repaired = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
    if repaired.returncode or not report_path.exists():
        raise ValueError(f"corpus correction incomplete; inspect {directory / 'repair.log'} and {report_path}")
    report = json.loads(report_path.read_text())
    if report.get("status") != "SUCCEEDED":
        raise ValueError(f"corpus correction not successful: {report_path}")
    process.event("corpus-repair-succeeded", dataset=dataset, report=str(report_path), report_sha256=sha256(report_path))


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    with WriterLock(args.output), ProcessLog(args.output) as process:
        try:
            completed = getattr(args, "completed_repair", None)
            if completed:
                state = process_status(args.job_root)
                repair = json.loads(completed.read_text())
                frozen = json.loads((args.job_root / "job.json").read_text())
                if (state["writer_active"] or state["effective_status"] != "BLOCKED"
                        or state.get("stage") != "grounded-transformation"):
                    raise ValueError("completed-repair resume requires an inactive blocked producer")
                if (repair.get("status") != "SUCCEEDED" or repair.get("dataset") != state.get("dataset")
                        or repair.get("producer_sha256") != frozen["producer_sha256"]
                        or repair.get("audit_contract") != frozen["factual_audit"]):
                    raise ValueError("completed repair does not match the frozen blocked producer")
                artifact = Path(repair["artifact"])
                manifest = json.loads((artifact / "manifest.json").read_text())
                if manifest.get("failures") or manifest.get("model") != frozen["llm_model"]:
                    raise ValueError("completed repair artifact is invalid")
                for name in ("units.jsonl", "anchors.jsonl", "source_catalog.json.gz"):
                    if not (artifact / name).is_file():
                        raise ValueError("completed repair artifact is missing evidence")
                process.update(stage="producer-running", dataset=state["dataset"], report=str(completed))
                process.event("reviewed-repair-resume-started", report=str(completed), report_sha256=sha256(completed))
                subprocess.run(["bash", str(args.runner)])
            while True:
                state = process_status(args.job_root)
                if state["writer_active"]:
                    raise ValueError("producer still has an active writer; leave it running")
                if state["effective_status"] == "SUCCEEDED":
                    process.update(status="SUCCEEDED", stage="producer-finished",
                        completion_note="Producer success does not certify online timing or FULL; inspect campaign artifacts.")
                    return 0
                if (state["effective_status"] == "PARTIAL"
                        and state.get("stage") == "quality-finished-online-retrieval-pending"):
                    process.update(status="PARTIAL", stage="quality-finished-online-retrieval-pending",
                        completion_note="Quality producer finished; online retrieval timing is still pending.")
                    return 0
                if state["effective_status"] != "BLOCKED":
                    raise ValueError(f"unexpected producer status: {state['effective_status']}")
                repair_dataset(args, state, process)
                process.update(stage="producer-running", dataset=state["dataset"],
                               producer_process=str(args.job_root / "process.json"))
                process.event("producer-resume-started", runner=str(args.runner))
                resumed = subprocess.run(["bash", str(args.runner)])
                process.event("producer-returned", returncode=resumed.returncode)
                # Reinspect the OS lock and durable producer status; handle the
                # next dataset only after a real transformation failure.
        except Exception as exc:
            process.update(status="BLOCKED", error=str(exc))
            process.event("continuation-blocked", error=str(exc))
            return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("job-root", "assets", "output", "runner"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--completed-repair", type=Path, help="Explicit successful reviewed repair; preserve the earlier bounded attempt")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
