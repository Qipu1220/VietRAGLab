#!/usr/bin/env python3
"""Freeze dependency-aware scheduling without changing models, assets or cases."""

import json
import shutil
from pathlib import Path

from prepare_qwen_query_campaign import replace_once

from vietraglab.evaluation.campaign_progress import atomic_json, process_status
from vietraglab.evaluation.experiment_campaign import plan_campaign
from vietraglab.evaluation.experiment_search import sha256


def main():
    source_job = Path('eval/outputs/jobs/paper-q1000-qwen-model-output-v8-2026-10-13')
    if process_status(source_job)['writer_active']:
        raise ValueError('old producer still active')
    old = Path('eval/outputs/implementations/qwen-model-output-v8-2026-10-13')
    previous = json.loads((old / 'manifest.json').read_text())
    if any(sha256(old / 'src' / name) != value for name, value in previous['source_hashes'].items()):
        raise ValueError('previous immutable source changed')
    snapshot = Path('eval/outputs/implementations/qwen-model-output-v9-2026-10-16')
    job = Path('eval/outputs/jobs/paper-q1000-qwen-model-output-v9-2026-10-16')
    config_path = Path('eval/configs/research-campaign.paper-q1000-qwen-model-output-v9-quality.json')
    if any(p.exists() for p in (snapshot, job, config_path)):
        raise ValueError('preserve existing versioned execution')
    shutil.copytree(old / 'src', snapshot / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    root = snapshot / 'src/vietraglab'
    for name in ('experiment_campaign.py', 'deferred_model_campaign.py'):
        shutil.copyfile(Path('src/vietraglab/evaluation') / name, root / 'evaluation' / name)
    replace_once(root / 'evaluation/experiment_campaign.py', '"query_formula/reformulation.py",',
        '"query_formula/reformulation.py", "query_formula/qwen.py", "query_formula/numeric_preservation.py", "evaluation/qwen_campaign_job.py", "evaluation/model_output_campaign_job.py", "evaluation/deferred_model_campaign.py",')
    hashes = {str(p.relative_to(snapshot / 'src')): sha256(p) for p in sorted((snapshot / 'src').rglob('*.py'))}
    changes = {n for n in set(hashes) | set(previous['source_hashes']) if hashes.get(n) != previous['source_hashes'].get(n)}
    if changes != {'vietraglab/evaluation/experiment_campaign.py', 'vietraglab/evaluation/deferred_model_campaign.py'}:
        raise ValueError('unexpected scientific source change')
    atomic_json(snapshot / 'manifest.json', {**previous, 'source_hashes': hashes,
        'purpose': 'Dependency-aware preparation and quality scheduling; retain full matrix and explicitly blocked gated baselines',
        'source_snapshot': str(old), 'changed_files': sorted(changes)})
    old_campaign = Path('eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-13-v14-model-output-quality')
    config = json.loads((old_campaign / 'campaign.json').read_text())['config']
    config['campaign_id'] = 'retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality'
    atomic_json(config_path, config)
    campaign = plan_campaign(config, 'eval/outputs/campaigns')
    if len(json.loads((campaign / 'campaign.json').read_text())['methods']) != 4231:
        raise ValueError('preserve all 4231 target methods')
    job.mkdir()
    preflight = json.loads((source_job / 'preflight.json').read_text())
    preflight.update(snapshot=str(snapshot), snapshot_manifest_sha256=sha256(snapshot / 'manifest.json'),
        output_root=str(campaign), source_job=str(source_job), source_campaign=str(old_campaign),
        scheduling='prepare and evaluate dataset blocks; retain inaccessible EmbeddingGemma baselines as BLOCKED',
        target_methods=4231, skipped_target_methods=0, status='PREFLIGHT_PASSED',
        assets='eval/configs/research-assets.paper-q1000-qwen-model-output-v8.json',
        assets_reused_without_modification=True)
    atomic_json(job / 'preflight.json', preflight)
    atomic_json(campaign / 'CORPUS_PROTOCOL.json', preflight)
    print(json.dumps({'job': str(job), 'campaign': str(campaign), 'snapshot': str(snapshot), 'target_methods': 4231}))


if __name__ == '__main__':
    main()
