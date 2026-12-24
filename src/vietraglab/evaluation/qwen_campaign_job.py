"""Query-only Qwen campaign; reuse the audited GPT corpus producer unchanged."""

import argparse
import json
import signal
from pathlib import Path

from ..data import dataset_fingerprints
from ..query_formula.qwen import QwenQueryReformulator, reformulate_dataset
from .paper_campaign_job import Job


class QwenQueryJob(Job):
    def __init__(self, *args, query_config, **kwargs):
        super().__init__(*args, **kwargs)
        self.query_rewriter = QwenQueryReformulator(query_config)
        self.query_contract = self.query_rewriter.contract
        for binding in self.bindings.values():
            if binding.get("query_rewriter_contract") != self.query_contract:
                raise ValueError("binding must freeze the Qwen execution contract")

    def reformulations(self, dataset, ds, asset_root):
        self.heartbeat.update(stage="query-reformulation", branch="qwen-shared-single-query",
                              completed=0, total=len(ds.qids), accepted_queries=0, failed_queries=0, accepted_last_queries=0, stage_eta=None)
        output = Path(self.bindings[dataset]["reformulations"])
        accepted_last = 0
        def query_event(event):
            nonlocal accepted_last
            if event.get("acceptance_status") == "ACCEPTED_LAST_CANDIDATE":
                accepted_last += 1
            self.heartbeat.update(accepted_queries=event["accepted"], failed_queries=event["failed"], accepted_last_queries=accepted_last)
            self.record(stage=event["event"], dataset=dataset, **{k: v for k, v in event.items() if k != "event"})
            print(json.dumps({"dataset": dataset, **event}), flush=True)
        payload = reformulate_dataset(ds.questions, ds.qids, dataset_fingerprints(ds),
            self.query_rewriter, output, output.parent / "checkpoints",
            on_progress=lambda done, total: self.heartbeat.update(completed=done, total=total), on_event=query_event)
        self.record(stage="rewrite-complete", dataset=dataset, query_model=self.query_contract["model"],
                    rewrite_timing=payload["metadata"]["rewrite_timing"])
        return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--job-root", type=Path, required=True)
    parser.add_argument("--query-config", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=64)
    args = parser.parse_args()
    if args.batch_size <= 0:
        parser.error("batch-size must be positive")
    args.job_root.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGTERM, lambda sig, frame: (_ for _ in ()).throw(KeyboardInterrupt("SIGTERM")))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        QwenQueryJob(args.campaign, json.loads(args.assets.read_text()), args.job_root,
                     batch_size=args.batch_size, query_config=json.loads(args.query_config.read_text())).run()


if __name__ == "__main__":
    main()
