"""Bounded one-query probes; estimates, never statistical online means."""

import argparse
import csv
import gc
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
from campaign_unified_table import build

from vietraglab.commands.common import _dotenv_value
from vietraglab.data import load_prepared_dataset
from vietraglab.evaluation.campaign_progress import WriterLock, atomic_json
from vietraglab.evaluation.experiment_campaign import fingerprint
from vietraglab.evaluation.experiment_matrix import DATASETS
from vietraglab.evaluation.experiment_search import FrozenSearch, sha256
from vietraglab.evaluation.online_mean_latency import ResidentEncoder, rewrite_mean
from vietraglab.evaluation.paper_campaign_job import Heartbeat
from vietraglab.retrieval.presets import EmbeddingContract


def one_openai_call(text, contract, output, client_factory):
    """Reserve the sole request before sending; interruption never retries it."""
    reservation = output / 'openai-request-reserved.json'
    with reservation.open('x') as f:
        json.dump({'model': contract.model_id, 'request_limit': 1, 'retry_limit': 0,
                   'query_sha256': hashlib.sha256(text.encode()).hexdigest()}, f)
        f.flush()
        os.fsync(f.fileno())
    client = client_factory()
    before = time.perf_counter()
    response = client.embeddings.create(model=contract.model_id, input=[text], dimensions=contract.dimension)
    elapsed = time.perf_counter() - before
    vector = np.asarray(response.data[0].embedding, dtype=np.float32)
    if vector.shape != (contract.dimension,) or not np.isfinite(vector).all():
        raise ValueError('single OpenAI probe returned an invalid vector')
    return elapsed * 1000, {'api_requests': 1, 'retries': 0,
                            'input_tokens': getattr(response.usage, 'prompt_tokens', None)}


def flush(root, snapshot, records):
    fields = ['dataset', 'method', 'plan', 'query_mode', 'mean_ms', 'mean_kind']
    with (root / 'latency.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    build(snapshot, root)


def run(args):
    root, snapshot = args.output, args.snapshot
    root.mkdir(parents=True, exist_ok=True)
    source = json.loads((snapshot / 'snapshot.json').read_text())
    bindings = json.loads(args.assets.read_text())
    with (snapshot / 'metrics.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (DATASETS.index(r['dataset']), ['paper', 'individual', 'combinations'].index(r['plan']), r['method']))
    manifest = json.loads((Path(source['campaign']) / 'campaign.json').read_text())
    methods = {(r['dataset'], r['id']): r for r in manifest['methods']}
    ds, _ = load_prepared_dataset(bindings['CSConDa']['prepared_dataset'])
    qi = sorted(range(len(ds.questions)), key=lambda i: (len(ds.questions[i]), i))[len(ds.questions) // 2]
    text = ds.questions[qi]
    identity = {'source_quality_spec': source['campaign_spec_sha256'], 'protocol': 'single-query-component-probe-v1',
                'controller_sha256': sha256(Path(__file__)), 'source_score_snapshot': str(snapshot),
                'source_metrics_sha256': sha256(snapshot / 'metrics.csv'), 'probe_query_source': 'CSConDa',
                'probe_qid': ds.qids[qi], 'probe_query_sha256': hashlib.sha256(text.encode()).hexdigest(),
                'selection': 'median character length in frozen CSConDa queries; one shared encoder probe input',
                'openai_request_limit': 1, 'openai_retry_limit': 0,
                'scope': 'only completed cases in the displayed score snapshot',
                'estimate': 'one encoder probe per selected model + one actual search per method + existing shared Qwen mean',
                'concurrent_quality_job': True, 'publication_claim': 'rough n=1 estimate; not mean latency over query distribution'}
    with WriterLock(root), Heartbeat(root) as heartbeat:
        try:
            config = root / 'job.json'
            if config.exists() and json.loads(config.read_text()) != identity:
                raise ValueError('single-query probe identity changed')
            atomic_json(config, identity)
            heartbeat.update(measurement_kind='single-query-probe-estimate', stage='encoder-probes',
                             eta_note='Bounded n=1 estimate; concurrent quality job is recorded; no publication latency claim.')
            references = {}
            for dataset in DATASETS:
                choices = [r for r in rows if r['dataset'] == dataset and r['plan'] == 'paper']
                if choices:
                    references[dataset] = min(choices, key=lambda r: (-float(r['MRR@10']), r['method']))['method']
            atomic_json(root / 'baseline-reference.json', references)
            profiles = {}
            models = sorted({m for row in rows for m in row['models'].split('+') if m != 'none'})
            for model in models:
                path = root / f'encoder-probe-{model}.json'
                if path.exists():
                    profiles[model] = json.loads(path.read_text())
                    continue
                row = next(r for r in rows if model in r['models'].split('+'))
                binding = bindings[row['dataset']]
                arm = row['representations'].split('+')[0]
                index = json.loads((Path(binding['indexes'][model][arm]) / 'manifest.json').read_text())
                spec = binding.get('query_encoding_contracts', {}).get(model, index['embedding_contract'])
                contract = EmbeddingContract(**spec)
                heartbeat.update(stage='encoder-probe', model=model)
                if model == 'openai':
                    from openai import OpenAI
                    assert contract.model_id == 'text-embedding-3-large'
                    elapsed, detail = one_openai_call(text, contract, root, lambda: OpenAI(
                        api_key=_dotenv_value('OPENAI_API_KEY', '.env'), max_retries=0, timeout=30))
                else:
                    if contract.backend != 'sentence-transformers':
                        raise ValueError('only the reserved OpenAI branch may call an embedding API')
                    encoder = ResidentEncoder(contract)
                    before = time.perf_counter()
                    vector = encoder(text)
                    elapsed = (time.perf_counter() - before) * 1000
                    detail = {'api_requests': 0, 'vector_dimension': len(vector)}
                    del encoder
                    gc.collect()
                profiles[model] = {'model': model, 'probe_ms': elapsed, 'n': 1, 'warmup_queries': 0,
                                   'query_sha256': identity['probe_query_sha256'], 'contract': spec, **detail}
                atomic_json(path, profiles[model])
                print(json.dumps({'stage': 'encoder-probe-finished', 'model': model, 'milliseconds': elapsed}), flush=True)
            records = []
            for dataset in DATASETS:
                selected = [r for r in rows if r['dataset'] == dataset]
                if not selected:
                    continue
                engine = FrozenSearch(bindings[dataset])
                questions = engine.dataset.questions
                probe = sorted(range(len(questions)), key=lambda i: (len(questions[i]), i))[len(questions) // 2]
                for row in selected:
                    method = methods[dataset, row['method']]
                    output = root / 'datasets' / dataset / row['plan'] / row['method']
                    output.mkdir(parents=True, exist_ok=True)
                    target = output / 'timing.json'
                    if target.exists():
                        result = json.loads(target.read_text())
                    else:
                        heartbeat.update(stage='single-query-search', dataset=dataset, method=row['method'], completed_methods=len(records))
                        protocol = {**manifest['protocol'], 'measurement_kind': 'cached-query-search'}
                        engine.prepare(method, protocol)
                        if (engine.identity['dataset_sha256'] != row['dataset_sha256']
                                or engine.identity['corpus_sha256'] != row['corpus_sha256']
                                or fingerprint(engine.queries(method['query_mode'])) != row['query_text_sha256']):
                            raise ValueError('probe inputs differ from the displayed quality result')
                        rewrite_ms, proof = rewrite_mean(engine, method)
                        before = time.perf_counter()
                        ranks, _ = engine.search(probe, method, protocol)
                        search_ms = (time.perf_counter() - before) * 1000
                        encoding_ms = sum(profiles[m]['probe_ms'] for m in method['models'])
                        result = {'status': 'SUCCEEDED', 'mean_ms': search_ms + encoding_ms + rewrite_ms,
                            'mean_kind': 'estimated-from-single-query-encoder-and-search-probes',
                            'n_search_queries': 1, 'search_qid': engine.dataset.qids[probe],
                            'search_probe_ms': search_ms, 'encoder_probe_sum_ms': encoding_ms,
                            'encoder_profiles': {m: str(root / f'encoder-probe-{m}.json') for m in method['models']},
                            'shared_rewrite_mean_ms': rewrite_ms, 'shared_rewrite_proof': proof,
                            'source_artifact_sha256': row['artifact_sha256'], 'top1_parent_index': ranks[0],
                            'caveat': 'one sample, no warmup, concurrent quality job; rough component estimate, not measured distribution mean'}
                        atomic_json(target, result)
                        atomic_json(output / 'artifacts.sha256.json', {'timing.json': sha256(target)})
                    records.append({**{k: row[k] for k in ['dataset', 'method', 'plan', 'query_mode']},
                                    'mean_ms': result['mean_ms'], 'mean_kind': result['mean_kind']})
                    if len(records) % 25 == 0:
                        flush(root, snapshot, records)
                del engine
                gc.collect()
            flush(root, snapshot, records)
            heartbeat.update(status='SUCCEEDED', stage='single-query-estimates-finished', completed_methods=len(records),
                             estimate_only=True, openai_requests=1)
            return 0
        except BaseException as exc:
            message = f'{type(exc).__name__}: {exc}'
            for key in ['OPENAI_API_KEY', 'HF_TOKEN']:
                secret = _dotenv_value(key, '.env')
                if secret:
                    message = message.replace(secret, '[redacted]')
            heartbeat.update(status='BLOCKED', error=message)
            print(message, flush=True)
            return 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['snapshot', 'assets', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        raise SystemExit(run(args))
