"""Continue independent experiments while explicitly retaining gated baselines."""

import argparse
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from ..commands.common import _dotenv_value
from .campaign_progress import ProcessLog, WriterLock, atomic_json, process_status
from .experiment_campaign import (
    attempts,
    fingerprint,
    implementation,
    method_directory,
    read_manifest,
    run_campaign,
    summarize,
)
from .experiment_matrix import DATASETS
from .experiment_search import MODEL_IDS, FrozenSearch, sha256
from .model_output_campaign_job import ModelOutputJob
from .paper_campaign_job import Heartbeat

GEMMA_REVISION = '57c266a740f537b4dc058e1b0cda161fd15afa75'


def gemma_ready(heartbeat):
    from huggingface_hub import get_token, snapshot_download
    model = MODEL_IDS['embeddinggemma']
    try:
        path = Path(snapshot_download(model, local_files_only=True))
        if all((path / name).is_file() for name in ('model.safetensors', 'config.json', 'modules.json', 'tokenizer.json')):
            return True, None
    except OSError:
        pass
    token = _dotenv_value('HF_TOKEN', '.env') or get_token()
    if not token:
        return False, 'HF_TOKEN_MISSING: EmbeddingGemma requires authenticated, approved model access'
    heartbeat.update(stage='gated-model-prefetch', branch=model)
    env = dict(os.environ, HF_TOKEN=token, HF_HUB_OFFLINE='0', TRANSFORMERS_OFFLINE='0')
    code = ('from pathlib import Path; from huggingface_hub import snapshot_download; '
            'import sys; p=Path(snapshot_download(sys.argv[1], revision=sys.argv[2], '
            'allow_patterns=["*.json","*.safetensors","*.model","*.py","*.txt","*.tiktoken"])); '
            'assert all((p/n).is_file() for n in ["model.safetensors","config.json","modules.json","tokenizer.json"]); '
            '(p.parent.parent/"refs").mkdir(exist_ok=True); (p.parent.parent/"refs/main").write_text(sys.argv[2])')
    result = subprocess.run([sys.executable, '-c', code, model, GEMMA_REVISION], env=env, capture_output=True)
    if result.returncode:
        return False, 'EMBEDDINGGEMMA_ACCESS_OR_DOWNLOAD_FAILED: verify token model access; independent methods continue'
    return True, None


def blocked_rows(manifest, bindings, available):
    result = []
    if available:
        return result
    for row in manifest['methods']:
        if 'embeddinggemma' not in row['models']:
            continue
        try:
            FrozenSearch(bindings[row['dataset']]).prepare(row, manifest['protocol'])
        except (OSError, ValueError, KeyError):
            result.append(row)
    return result


def mark_blocked(campaign, rows, reason):
    for row in rows:
        root = method_directory(campaign, row)
        prior = attempts(root)
        if prior:
            state = json.loads((prior[-1] / 'execution.status.json').read_text())
            if state['status'] == 'SUCCEEDED':
                raise ValueError('do not replace a successful baseline with a blocked marker')
            continue
        output = root / 'attempt-0001'
        output.mkdir(parents=True)
        atomic_json(output / 'execution.status.json', {'status': 'BLOCKED', 'error': reason,
            'missing_stage': 'EmbeddingGemma model/index/query-vector assets',
            'deferred_external_dependency': True})


def run(args):
    args.job_root.mkdir(parents=True, exist_ok=True)
    events_root = args.job_root / 'events'
    events_root.mkdir(exist_ok=True)
    with WriterLock(args.job_root), Heartbeat(args.job_root) as heartbeat, ProcessLog(events_root) as events:
        try:
            if process_status(args.source_job)['writer_active']:
                raise ValueError('previous producer is active; preserve its writer')
            manifest = read_manifest(args.campaign)
            bindings = json.loads(args.assets.read_text())
            runtime = {'controller_sha256': sha256(Path(__file__)), 'implementation': implementation(),
                'bindings': bindings, 'campaign_spec_sha256': manifest['spec_sha256'],
                'source_job': str(args.source_job), 'query_config_sha256': sha256(args.query_config),
                'scheduling': 'dataset preparation followed by available quality methods; explicitly defer gated baselines',
                'target_methods': len(manifest['methods']), 'online_retrieval_timing': 'PENDING'}
            path = args.job_root / 'job.json'
            if path.exists() and json.loads(path.read_text()) != runtime:
                raise ValueError('controller/configuration changed; choose a new job identity')
            atomic_json(path, runtime)
            ready, reason = gemma_ready(heartbeat)
            pending = blocked_rows(manifest, bindings, ready)
            keys = {(r['dataset'], r['id']) for r in pending}
            atomic_json(args.job_root / 'deferred-methods.json', {'target_methods': len(manifest['methods']),
                'blocked_methods': pending, 'reason': reason, 'omitted_from_target': False})
            mark_blocked(args.campaign, pending, reason)
            preparation = args.job_root / 'asset-preparation'
            preparation.mkdir(exist_ok=True)
            dependency_manifest = {k: v for k, v in manifest.items() if k != 'spec_sha256'}
            dependency_manifest['methods'] = [r for r in manifest['methods'] if (r['dataset'], r['id']) not in keys]
            dependency_manifest['spec_sha256'] = fingerprint(dependency_manifest)
            atomic_json(preparation / 'campaign.json', dependency_manifest)
            atomic_json(preparation / 'PURPOSE.json', {'purpose': 'dependency preparation only; not an experimental matrix',
                'full_experimental_matrix': str(args.campaign), 'full_spec_sha256': manifest['spec_sha256']})
            job = ModelOutputJob(preparation, bindings, args.job_root, batch_size=64,
                                 query_config=json.loads(args.query_config.read_text()))
            job.heartbeat = heartbeat
            original_record = job.record

            def record(**event):
                blocked = [r['id'] for r in pending if r['dataset'] == event.get('dataset')]
                if event.get('stage') == 'dataset-ready' and blocked:
                    event.update(stage='dataset-ready-except-deferred-model', blocked_methods=blocked)
                original_record(**event)

            job.record = record
            for index, dataset in enumerate(DATASETS):
                heartbeat.update(stage='dataset-preflight', dataset=dataset, deferred_methods=len(pending),
                                 completed_datasets=index, target_datasets=len(DATASETS), active_campaign=None)
                events.event('dataset-preparation-started', dataset=dataset)
                job.prepare_dataset(dataset)
                selected = {r['id'] for r in manifest['methods'] if r['dataset'] == dataset
                            and (r['dataset'], r['id']) not in keys}
                heartbeat.update(stage='quality-campaign', dataset=dataset, active_campaign=str(args.campaign))
                if run_campaign(args.campaign, bindings, dataset=dataset, method_ids=selected):
                    raise ValueError('available quality methods failed; inspect campaign status')
                events.event('dataset-available-methods-finished', dataset=dataset, methods=len(selected))
                heartbeat.update(completed_datasets=index + 1)
            summary = summarize(args.campaign)
            succeeded = sum(r['status'] == 'SUCCEEDED' for r in summary)
            heartbeat.update(status='PARTIAL', stage='available-quality-finished', dataset=None,
                succeeded_methods=succeeded, target_methods=len(manifest['methods']),
                deferred_methods=len(pending), online_retrieval_timing='PENDING')
            events.update(status='PARTIAL')
            return 0
        except BaseException as exc:
            state = 'INTERRUPTED' if isinstance(exc, KeyboardInterrupt) else 'BLOCKED'
            message = f'{type(exc).__name__}: {exc}'
            for name in ('HF_TOKEN', 'OPENAI_API_KEY'):
                token = _dotenv_value(name, '.env')
                if token:
                    message = message.replace(token, '[redacted]')
            heartbeat.update(status=state, error=message)
            events.update(status=state, error=message)
            print(message, flush=True)
            return 130 if state == 'INTERRUPTED' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('campaign', 'assets', 'job-root', 'query-config', 'source-job'):
        parser.add_argument('--' + field, type=Path, required=True)
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda sig, frame: (_ for _ in ()).throw(KeyboardInterrupt('SIGTERM')))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
