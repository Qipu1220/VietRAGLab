#!/usr/bin/env python3
"""Freeze the user-authorized observational corpus campaign; preserve Qwen assets."""

import argparse
import json
import shutil
from pathlib import Path

from prepare_qwen_query_campaign import replace_once

from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.evaluation.campaign_progress import atomic_json, process_status
from vietraglab.evaluation.experiment_campaign import plan_campaign
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.query_formula.qwen import contract
from vietraglab.transformations.validation import MODEL_OUTPUT_POLICY


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', type=int, default=8)
    version = parser.parse_args().version
    if version < 7:
        parser.error('version must be at least 7')
    old_job = Path('eval/outputs/jobs/paper-q1000-qwen-query-v6-2026-10-13')
    if any(process_status(p)['writer_active'] for p in (old_job, old_job / 'continuation')):
        raise ValueError('stop the old strict writer before policy migration')
    job = Path(f'eval/outputs/jobs/paper-q1000-qwen-model-output-v{version}-2026-10-13')
    snapshot = Path(f'eval/outputs/implementations/qwen-model-output-v{version}-2026-10-13')
    assets = Path(f'eval/configs/research-assets.paper-q1000-qwen-model-output-v{version}.json')
    config_path = Path(f'eval/configs/research-campaign.paper-q1000-qwen-model-output-v{version}-quality.json')
    if any(p.exists() for p in (job, snapshot, assets, config_path)):
        raise ValueError('new policy identity already exists; preserve evidence')
    query_contract = contract(json.loads(Path('eval/configs/query-rewriter.qwen3-4b.json').read_text()))
    old_assets = Path('eval/configs/research-assets.paper-q1000-qwen-v6.json')
    bindings = json.loads(old_assets.read_text())
    frozen = {}
    for dataset, binding in bindings.items():
        if binding['query_rewriter_contract'] != query_contract:
            raise ValueError('preserve the existing Qwen generation/cache contract')
        data, _ = load_prepared_dataset(binding['prepared_dataset'])
        if dataset_fingerprints(data) != binding['dataset_identity']:
            raise ValueError('frozen dataset identity changed')
        frozen[dataset] = {'identity': binding['dataset_identity'], 'queries': len(data.qids), 'parents': len(data.doc_ids)}
        root = Path(binding['prepared_dataset']).parent / 'assets'
        binding['corpus_output_policy'] = MODEL_OUTPUT_POLICY
        binding['transformation_directory'] = str(root / f'transform-model-output-v{version}')
        binding['required_transform_validation'] = {'factual_validation_version': MODEL_OUTPUT_POLICY,
            'audit_version': MODEL_OUTPUT_POLICY, 'corpus_output_policy': MODEL_OUTPUT_POLICY}
        for model, arms in binding['indexes'].items():
            for arm in ('extraction', 'anchors'):
                if arm in arms:
                    arms[arm] = str(root / f'{model}-{arm}-model-output-v{version}')
    source = snapshot / 'src'
    shutil.copytree('src/vietraglab', source / 'vietraglab', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    root = source / 'vietraglab'
    replace_once(root / 'evaluation/experiment_search.py',
        'from ..query_formula.reformulation import load_reformulations',
        'from ..query_formula.qwen import load_shared_reformulations as load_reformulations')
    replace_once(root / 'evaluation/experiment_search.py',
        'self.dataset.qids, dataset_identity=self.identity)',
        'self.dataset.qids, dataset_identity=self.identity)\n            if self.binding.get("query_rewriter_contract") != payload["metadata"].get("rewriter_contract"):\n                raise ValueError("query rewriter binding/artifact contract mismatch")')
    replace_once(root / 'evaluation/experiment_campaign.py', '"query_formula/reformulation.py",',
        '"query_formula/reformulation.py", "query_formula/qwen.py", "query_formula/numeric_preservation.py", "evaluation/qwen_campaign_job.py", "evaluation/model_output_campaign_job.py",')
    replace_once(root / 'evaluation/paper_campaign_job.py',
        '"bindings": self.bindings, "batch_size": self.batch_size, "llm_model": self.model,',
        '"bindings": self.bindings, "batch_size": self.batch_size, "llm_model": self.model,\n                    "query_rewriter_contract": self.query_contract,')
    atomic_json(snapshot / 'manifest.json', {'query_rewriter_contract': query_contract,
        'corpus_output_policy': MODEL_OUTPUT_POLICY, 'source_hashes': {
            str(p.relative_to(source)): sha256(p) for p in sorted(source.rglob('*.py'))},
        'purpose': 'User-directed native model-output evaluation; no quality gating/manual repair; Qwen online query only; GPT offline unchanged'})
    atomic_json(assets, bindings)
    config = json.loads(Path('eval/configs/research-campaign.paper-q1000-qwen-v6-quality.json').read_text())
    config['campaign_id'] = f'retrieval-ablation-paper-q1000-2026-10-13-v{version + 6}-model-output-quality'
    atomic_json(config_path, config)
    campaign = plan_campaign(config, 'eval/outputs/campaigns')
    job.mkdir(parents=True)
    preflight = {'status': 'PREFLIGHT_PASSED', 'datasets': frozen, 'corpus_output_policy': MODEL_OUTPUT_POLICY,
        'query_modes': ['original', 'reformulated'], 'query_model': query_contract['model'],
        'query_contract': query_contract, 'query_assets': 'same persisted paths; no refresh',
        'dense_models': ['e5', 'openai', 'aiteamvn', 'jina'], 'representations': ['raw', 'extraction', 'anchors'],
        'selected_model_weights': 'equal', 'selected_representation_weights': 'equal',
        'dense_weight': .7, 'bm25_weight': .3, 'candidate_k': 100, 'reranker': None,
        'top_k': [1, 10, 20, 50, 100], 'seed': 42, 'max_pairs': 1000,
        'corpus_scope': 'sampled pairs; deduplicated frozen corpus', 'output_root': str(campaign),
        'quality_cases': 4231, 'online_retrieval_timing': 'PENDING', 'source_assets': str(old_assets),
        'source_assets_sha256': sha256(old_assets), 'assets': str(assets), 'assets_sha256': sha256(assets),
        'snapshot': str(snapshot), 'snapshot_manifest_sha256': sha256(snapshot / 'manifest.json'),
        'manual_repair': False, 'semantic_audit': 'NOT_REQUIRED_BY_USER_PROTOCOL',
        'missing_anchors': 'record explicitly; no raw fallback; retain full corpus/qrels; dense scores -inf',
        'generation_retries': 'quality warnings do not retry; malformed/unusable output initial plus two technical retries'}
    atomic_json(job / 'preflight.json', preflight)
    atomic_json(campaign / 'CORPUS_PROTOCOL.json', preflight)
    print(json.dumps({'job': str(job), 'campaign': str(campaign), 'snapshot': str(snapshot), 'methods': 4231}))


if __name__ == '__main__':
    main()
