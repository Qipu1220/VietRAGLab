#!/usr/bin/env python3
"""Activate a frozen Qwen-query snapshot only after offline repair and model smoke."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from vietraglab.commands.common import _dotenv_value
from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, process_status
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.query_formula.qwen import contract


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    with WriterLock(args.output), ProcessLog(args.output) as process:
        try:
            old = process_status(args.old_job)
            if old["writer_active"]:
                raise ValueError("old producer must reach its safe boundary before query migration")
            recovery_report = getattr(args, "recovery_report", None) or args.old_job / "deferred-recovery/attempt-0001/report.json"
            repair = json.loads(recovery_report.read_text())
            if repair.get("status") != "SUCCEEDED":
                raise ValueError("grouped offline transformation recovery must succeed first")
            previous = json.loads((args.old_job / "job.json").read_text())
            if getattr(args, "recovery_report", None) and repair.get("policy"):
                if repair.get("producer_sha256") != previous["producer_sha256"] or repair.get("audit_contract") != previous["factual_audit"]:
                    raise ValueError("subsequent recovery does not preserve the frozen producer/audit contract")
                artifact = Path(repair["artifact"])
                metadata = json.loads((artifact / "manifest.json").read_text())
                if metadata.get("failures") or metadata.get("model") != previous["llm_model"]:
                    raise ValueError("subsequent recovery artifact is incomplete or uses a different model")
                for file in ("units.jsonl", "anchors.jsonl", "source_catalog.json.gz"):
                    if not (artifact / file).is_file():
                        raise ValueError("subsequent recovery artifact is missing required evidence")
            if _dotenv_value("OPENAI_LLM_MODEL", ".env") != previous["llm_model"]:
                raise ValueError("offline GPT model changed unexpectedly")
            manifest = json.loads((args.snapshot / "manifest.json").read_text())
            for name, expected in manifest["source_hashes"].items():
                if sha256(args.snapshot / "src" / name) != expected:
                    raise ValueError(f"frozen Qwen source snapshot changed: {name}")
            expected_contract = contract(json.loads(args.config.read_text()))
            if manifest["query_rewriter_contract"] != expected_contract:
                raise ValueError("Qwen snapshot/config contract mismatch")
            process.update(stage="waiting-for-qwen-model-smoke", offline_model=previous["llm_model"],
                           query_model=expected_contract["model"])
            while True:
                setup = process_status(args.model_setup)
                if setup["effective_status"] == "SUCCEEDED":
                    if setup.get("query_rewriter_contract") != expected_contract:
                        raise ValueError("Qwen setup was performed for a different contract")
                    break
                if setup["effective_status"] != "RUNNING":
                    raise ValueError(f"Qwen model setup is {setup['effective_status']}; inspect its setup.log")
                process.update(model_setup_stage=setup.get("stage"))
                time.sleep(10)
            process.update(stage="launching-qwen-query-producer")
            environment = dict(os.environ, PYTHONPATH=str(args.snapshot / "src"),
                               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
            command = [sys.executable, "-m", "vietraglab.evaluation.qwen_campaign_job",
                "--campaign", str(args.campaign), "--assets", str(args.assets),
                "--job-root", str(args.job_root), "--query-config", str(args.config), "--batch-size", "64"]
            process.event("qwen-query-producer-starting", command=command, offline_model=previous["llm_model"])
            result = subprocess.run(command, env=environment)
            process.update(status="SUCCEEDED" if result.returncode == 0 else "BLOCKED",
                           stage="qwen-query-producer-returned", returncode=result.returncode,
                           completion_note="inspect producer stage/status; return 0 does not certify online timing or FULL")
            return result.returncode
        except Exception as exc:
            process.update(status="BLOCKED", error=str(exc))
            process.event("query-activation-blocked", error=str(exc))
            return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("old-job", "output", "snapshot", "config", "model-setup", "campaign", "assets", "job-root"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--recovery-report", type=Path, help="Explicit successful subsequent repair report; never overwrite earlier BLOCKED evidence")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
