"""Queued, resumable mean query latency on the frozen three-plan matrix."""

import argparse
import csv
import gc
import hashlib
import html
import json
import math
import signal
import time
from pathlib import Path

import numpy as np

from ..artifacts import load_artifact
from ..commands.common import _dotenv_value
from ..retrieval.e5 import _enable_jina_cpu_sdpa, _hydrate_pinned_remote_code, encode_e5
from ..retrieval.presets import EmbeddingContract
from ..retrieval.store import encode_texts
from .benchmark_timing import benchmark_queries, environment
from .campaign_progress import QueryCheckpoint, WriterLock, atomic_json, process_status
from .experiment_campaign import fingerprint, read_manifest
from .experiment_matrix import DATASETS
from .experiment_search import FrozenSearch, sha256
from .paper_campaign_job import Heartbeat


class ResidentEncoder:
    """Keep weights resident; perform a fresh single-query encoding each call."""

    def __init__(self, contract):
        self.contract = contract
        self.model = None
        if contract.backend == "sentence-transformers":
            from sentence_transformers import SentenceTransformer
            if contract.trust_remote_code and contract.code_repository and contract.code_revision:
                _hydrate_pinned_remote_code(contract.code_repository, contract.code_revision)
            self.model = SentenceTransformer(contract.model_id, device="cpu", revision=contract.revision,
                                             trust_remote_code=contract.trust_remote_code)
            if contract.preset == "jina":
                _enable_jina_cpu_sdpa(self.model, contract.code_revision)

    def __call__(self, text):
        c = self.contract
        if self.model is None:
            return encode_texts([text], model_name=c.model_id, backend=c.backend, contract=c,
                                role="query", batch_size=1, cache_dir=None, device="cpu", env_file=".env")[0]
        settings = c.for_role("query")
        vectors, _ = encode_e5([settings["prefix"] + text], model_name=c.model_id, batch_size=1,
            device="cpu", dimension=c.dimension, revision=c.revision, code_revision=c.code_revision,
            code_repository=c.code_repository, trust_remote_code=c.trust_remote_code,
            task=settings["task"], prompt_name=settings["prompt_name"], max_length=c.max_length,
            long_input_strategy=c.long_input_strategy,
            cpu_attention_backend="torch-sdpa-v1" if c.preset == "jina" else None,
            resident_model=self.model, show_progress_bar=False)
        return vectors[0]


def callback(search, row, protocol, encoders):
    if protocol["measurement_kind"] != "cached-query-search":
        raise ValueError("latency must execute actual vector/lexical search, never score-cache fusion")
    mode = row["query_mode"]
    questions = search.queries(mode)

    def infer(qi):
        for model in row["models"]:
            vector = encoders[model](questions[qi])
            if vector.shape != search.vectors[model, mode][qi].shape or not np.isfinite(vector).all():
                raise ValueError("fresh query vector has invalid dimensions or values")
            # These arrays are in-memory copies; never write persisted query caches.
            search.vectors[model, mode][qi] = vector
        return search.search(qi, row, protocol)
    return infer


def quality_attempt(campaign, row):
    root = campaign / 'datasets' / row['dataset'] / row['plan'] / row['id']
    attempts = sorted(root.glob('attempt-*/execution.status.json'))
    if not attempts or json.loads(attempts[-1].read_text()).get('status') != 'SUCCEEDED':
        return None
    attempt = attempts[-1].parent
    return attempt if all((attempt / n).is_file() for n in ('artifact.json.gz', 'metrics.json', 'artifacts.sha256.json')) else None


def rewrite_mean(search, row):
    if row['query_mode'] == 'original':
        return 0.0, None
    info = search.reformulation['rewrite_timing']
    if info.get('batch_size') != 1 or info.get('concurrency') != 1:
        raise ValueError('shared rewrite mean must describe single-query requests')
    value = info['mean_seconds_per_query']
    if not math.isfinite(value) or value < 0:
        raise ValueError('invalid shared rewrite mean')
    proof = {k: v for k, v in info.items() if k != 'samples'}
    proof.update(path=search.binding['reformulations'], sha256=sha256(search.binding['reformulations']))
    return value * 1000, proof


def compose_means(search_ms, model_means, row, rewrite_ms):
    encoding_ms = sum(model_means[m] for m in row['models'])
    return {'search_mean_ms_measured': search_ms,
            'query_encoding_mean_ms_measured_components': encoding_ms,
            'post_rewrite_mean_ms': search_ms + encoding_ms,
            'shared_rewrite_mean_ms': rewrite_ms,
            'mean_ms': search_ms + encoding_ms + rewrite_ms,
            'mean_kind': 'estimated-from-shared-measured-components' if row['models'] or rewrite_ms else 'measured-search-only-no-encoder'}


def profile_encoder(root, search, model, mode, encoder, base_identity, heartbeat):
    output = root / 'encoder-profiles' / search.binding['dataset_identity']['dataset_sha256'] / model / mode
    output.mkdir(parents=True, exist_ok=True)
    texts = search.queries(mode)
    identity = {'job': base_identity, 'contract': encoder.contract.to_dict(), 'query_texts_sha256': fingerprint(texts),
                'qids': search.dataset.qids, 'query_vectors_metadata_sha256': sha256(search.binding['query_vectors'][mode][model]['metadata'])}
    path = output / 'profile.json'
    hashes = output / 'profile.sha256.json'
    if path.exists() and hashes.exists():
        if sha256(path) != json.loads(hashes.read_text())['profile.json']:
            raise ValueError('completed encoder profile hash mismatch')
        value = json.loads(path.read_text())
        if value['identity_sha256'] != fingerprint(identity):
            raise ValueError('encoder profile input identity changed')
        return value

    def encode(qi):
        vector = encoder(texts[qi])
        if vector.shape != search.vectors[model, mode][qi].shape or not np.isfinite(vector).all():
            raise ValueError('profiled query vector does not match the index dimension')
        return [], [hashlib.sha256(vector.tobytes()).hexdigest()]

    heartbeat.update(stage='profiling-query-encoder', model=model, query_mode=mode)
    with QueryCheckpoint(output / 'checkpoint.sqlite', identity) as checkpoint:
        _, timing, _ = benchmark_queries(encode, search.dataset.qids, repeats=1, warmup_queries=10,
            seed=42, checkpoint=checkpoint, progress=lambda n, total: heartbeat.update(query_completed=n, query_total=total))
    value = {'identity_sha256': fingerprint(identity), 'mean_ms': timing['latency_ms_mean'],
             'measurement': timing, 'path': str(path), 'boundary': 'fresh single-query encoding; no embedding cache; resident weights; batch/concurrency1; includes API network and retries'}
    atomic_json(path, value)
    atomic_json(hashes, {'profile.json': sha256(path)})
    return value


def report(root, manifest):
    values, by_key, baselines = [], {}, {}
    for row in manifest['methods']:
        path = root / 'datasets' / row['dataset'] / row['plan'] / row['id'] / 'timing.json'
        if path.exists():
            t = json.loads(path.read_text())
            if t.get('status') != 'SUCCEEDED':
                continue
            item = {'dataset': row['dataset'], 'plan': row['plan'], 'method': row['id'],
                    'query_mode': row['query_mode'], 'representations': '+'.join(row['representations']),
                    'post_rewrite_mean_ms': t['post_rewrite_mean_ms'],
                    'search_mean_ms_measured': t.get('search_mean_ms_measured'),
                    'query_encoding_mean_ms_measured_components': t.get('query_encoding_mean_ms_measured_components'),
                    'shared_rewrite_mean_ms': t['shared_rewrite_mean_ms'],
                    'mean_ms': t['mean_ms'], 'mean_kind': t['mean_kind'],
                    'top1_agreement_with_quality': t['top1_agreement_with_quality'], 'source': str(path)}
            values.append(item)
            by_key[row['dataset'], row['id']] = item
    refs = root / 'baseline-reference.json'
    if refs.exists():
        baselines = json.loads(refs.read_text())
    for v in values:
        ref = by_key.get((v['dataset'], baselines.get(v['dataset'])))
        v.update(baseline_method=baselines.get(v['dataset']),
                 delta_ms=v['mean_ms'] - ref['mean_ms'] if ref else None,
                 latency_ratio=v['mean_ms'] / ref['mean_ms'] if ref else None)
    fields = list(values[0]) if values else ['dataset', 'plan', 'method', 'mean_ms', 'mean_kind', 'delta_ms', 'latency_ratio']
    with (root / 'latency.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(values)
    methods = {r['id']: r for r in manifest['methods']}
    rows = []
    for plan, title in [('paper', 'PLAN 1 — Paper baselines'), ('individual', 'PLAN 2 — Independent improvements'), ('combinations', 'PLAN 3 — Combinations')]:
        rows.append(f'<tr class="section"><th colspan="34">{title}</th></tr>')
        for m in sorted((r for r in methods.values() if r['plan'] == plan), key=lambda r: (r['query_mode'], '+'.join(r['representations']), r['id'])):
            row = f'<tr><td class="method">{html.escape(m["id"])}</td><td>{m["query_mode"]}</td><td>{"+".join(m["representations"])}</td><td>{"+".join(m["models"]) or "BM25"}</td>'
            for ds in DATASETS:
                v = by_key.get((ds, m['id']))
                for k in ('mean_ms', 'delta_ms', 'latency_ratio'):
                    value = v.get(k) if v else None
                    row += '<td>' + (f'{value:+.2f}' if k == 'delta_ms' else f'{value:.2f}') + '</td>' if value is not None else '<td class="pending">—</td>'
            rows.append(row + '</tr>')
    header = '<tr><th rowspan="2">Method</th><th rowspan="2">Query</th><th rowspan="2">Corpus</th><th rowspan="2">Models</th>' + ''.join(f'<th colspan="3">{d}</th>' for d in DATASETS) + '</tr><tr>' + '<th>Mean ms/query</th><th>Δ ms</th><th>Ratio ×</th>' * len(DATASETS) + '</tr>'
    text = f'''<!doctype html><meta charset="utf-8"><title>Mean query latency — all three plans</title>
<style>body{{font:14px system-ui;margin:24px}}.scroll{{overflow:auto;max-height:80vh}}table{{border-collapse:collapse}}td,th{{padding:9px;border:1px solid #ddd;white-space:nowrap;text-align:right}}thead th{{position:sticky;top:0;background:#eef3f9}}.method{{text-align:left;position:sticky;left:0;background:white}}.section th{{background:#17314e;color:white;text-align:left}}.pending{{color:#999}}p{{line-height:1.7;max-width:1300px}}</style>
<h1>Mean latency of all 3 plans, with the same method IDs as the score table</h1>
<p>{len(values)}/{len(manifest['methods'])} cases measured. <a href="process.json">Process</a> · <a href="latency.csv">CSV</a> · <a href="baseline-reference.json">Reference baseline</a>. The table is a snapshot; reload it after each case completes.</p>
<p>Economical mean mode: fresh query encoding is measured once per model/query mode/dataset with batch/concurrency 1, and its mean is reused across combinations. Each method still measures actual vector/BM25 search + parent pooling/fusion/top-k over all of its queries, without a score cache. Loaded models/indexes and warmup are outside the timer. CPU, sequential branches. No reranking; same corpus/qrels, candidate k=100 and query artifacts as the score job.</p>
<p>The total mean is <b>estimated from separately measured components</b> = sum of the mean query encoding of the models + mean actual search of the method + shared Qwen mean (reformulated queries only). The query vector cache is only used in the separately measured search step; search-only must not be called online latency. Qwen is not rerun. Total p95 or QPS cannot be derived from the means. Unit: ms/query. — = not measured, not zero. These are estimated means, not directly measured end-to-end latency.</p>
<p>Δ and Ratio are relative to the Plan 1 baseline with the highest MRR@10 on the same dataset in the score job; ties take the first method ID alphabetically. Positive Δ / Ratio &gt;1 = slower. Published paper timings are not used as reference; datasets are not mixed. Top-1 agreement with the score results is saved in the CSV to detect differences caused by new inference.</p>
<div class="scroll"><table><thead>{header}</thead><tbody>{''.join(rows)}</tbody></table></div>'''
    (root / 'latency.html').write_text(text)


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(args.quality_campaign)
    bindings = json.loads(args.assets.read_text())
    identity = {'source_quality_spec': manifest['spec_sha256'], 'assets_sha256': sha256(args.assets),
                'controller_sha256': sha256(Path(__file__)), 'repeats': 1, 'warmup_queries': 10,
                'seed': 42, 'threads': 8, 'batch_size': 1, 'concurrency': 1,
                'models': 'same model contracts as validated quality query vectors',
                'representations': 'same method weights and frozen indexes as quality campaign',
                'candidate_k': manifest['protocol']['candidate_k'], 'reranker': None,
                'query_modes': ['original', 'reformulated'], 'backend': 'numpy-exact',
                'encoding_mode': args.encoding_mode,
                'encoder_sha256': sha256(Path(__file__).parents[1] / 'retrieval' / 'e5.py'),
                'search_sha256': sha256(Path(__file__).with_name('experiment_search.py')),
                'measurement': 'shared fresh encoder profile + measured actual search + shared rewrite mean; composed mean estimate' if args.encoding_mode == 'shared-profile' else 'fresh query encoding + actual search, shared Qwen mean composed separately',
                'model_and_index_load': 'excluded; resident and warmed', 'environment': environment()}
    with WriterLock(args.output), Heartbeat(args.output) as heartbeat:
        try:
            heartbeat.update(measurement_kind='online-post-rewrite-mean', full_campaign_eta=None,
                             eta_note='Mean latency benchmark is queued behind quality; no ETA yet.')
            job = args.output / 'job.json'
            if job.exists() and json.loads(job.read_text()) != identity:
                raise ValueError('latency implementation/config changed; choose a new output identity')
            atomic_json(job, identity)
            report(args.output, manifest)
            while True:
                source = process_status(args.source_job)
                ready = [quality_attempt(args.quality_campaign, r) for r in manifest['methods']]
                remaining = sum(p is None for p in ready)
                if not source['writer_active'] and not remaining:
                    break
                heartbeat.update(status='WAITING_FOR_QUALITY', stage='waiting-for-quality',
                    quality_succeeded=len(ready)-remaining, quality_target=len(ready),
                    source_quality_status=source['effective_status'], completed_methods=0)
                time.sleep(30)
            quality = {(r['dataset'], r['id']): p for r, p in zip(manifest['methods'], ready)}
            references = {}
            for ds in DATASETS:
                paper = [r for r in manifest['methods'] if r['dataset'] == ds and r['plan'] == 'paper']
                references[ds] = min(paper, key=lambda r: (-json.loads((quality[ds, r['id']] / 'metrics.json').read_text())['MRR@10'], r['id']))['id']
            atomic_json(args.output / 'baseline-reference.json', references)
            protocol = {**manifest['protocol'], 'measurement_kind': 'cached-query-search'}
            done = 0
            for ds in DATASETS:
                search = FrozenSearch(bindings[ds])
                encoders = {}
                selected = [r for r in manifest['methods'] if r['dataset'] == ds]
                selected.sort(key=lambda r: ['paper', 'individual', 'combinations'].index(r['plan']))
                for row in selected:
                    output = args.output / 'datasets' / ds / row['plan'] / row['id']
                    output.mkdir(parents=True, exist_ok=True)
                    source = quality[ds, row['id']]
                    source_hashes = json.loads((source / 'artifacts.sha256.json').read_text())
                    if sha256(source / 'artifact.json.gz') != source_hashes['artifact.json.gz']:
                        raise ValueError('source quality artifact hash mismatch')
                    heartbeat.update(status='RUNNING', stage='method-preflight', dataset=ds, method=row['id'], completed_methods=done)
                    evidence = search.prepare(row, protocol)
                    original = load_artifact(str(source / 'artifact.json.gz'))
                    if (original.metadata['input_file_hashes'] != evidence
                            or original.metadata['method_spec'] != row
                            or original.metadata['campaign_spec_sha256'] != manifest['spec_sha256']):
                        raise ValueError('latency inputs do not match the source quality result')
                    checkpoint_identity = {'job': identity, 'method': row, 'inputs': evidence, 'source_artifact_sha256': source_hashes['artifact.json.gz']}
                    result_path = output / 'timing.json'
                    output_hashes = output / 'artifacts.sha256.json'
                    if result_path.exists() and output_hashes.exists():
                        expected_hashes = json.loads(output_hashes.read_text())
                        if any(sha256(output / n) != h for n, h in expected_hashes.items()):
                            raise ValueError('completed latency result hash mismatch')
                        previous = json.loads(result_path.read_text())
                        if previous['identity_sha256'] != fingerprint(checkpoint_identity):
                            raise ValueError('latency result inputs changed')
                        done += 1
                        continue
                    for model in row['models']:
                        if model not in encoders:
                            _, _, meta = search.index(model, row['representations'][0])
                            contract = bindings[ds].get('query_encoding_contracts', {}).get(model, meta['embedding_contract'])
                            encoders[model] = ResidentEncoder(EmbeddingContract(**contract))
                    shared_ms, proof = rewrite_mean(search, row)
                    profiles = {}
                    if args.encoding_mode == 'shared-profile':
                        profiles = {m: profile_encoder(args.output, search, m, row['query_mode'], encoders[m], identity, heartbeat) for m in row['models']}
                        def infer(qi, engine=search, method=row, config=protocol):
                            return engine.search(qi, method, config)
                    else:
                        infer = callback(search, row, protocol, encoders)
                    heartbeat.update(stage='measuring-online-query', query_completed=0, query_total=len(search.dataset.qids))
                    with QueryCheckpoint(output / 'checkpoint.sqlite', checkpoint_identity) as checkpoint:
                        results, timing, samples = benchmark_queries(infer, search.dataset.qids,
                            repeats=1, warmup_queries=10, seed=42, checkpoint=checkpoint,
                            progress=lambda n, total: heartbeat.update(query_completed=n, query_total=total))
                    agreement = sum(a[0][:1] == b[:1] for a, b in zip(results, original.rankings)) / len(results)
                    mean = timing['latency_ms_mean']
                    means = compose_means(mean, {m: p['mean_ms'] for m, p in profiles.items()}, row, shared_ms) if args.encoding_mode == 'shared-profile' else {
                        'post_rewrite_mean_ms': mean, 'shared_rewrite_mean_ms': shared_ms,
                        'mean_ms': mean + shared_ms,
                        'mean_kind': 'measured' if row['query_mode'] == 'original' else 'estimated-from-shared-rewrite'}
                    (output / 'latency.jsonl').write_text(''.join(json.dumps(s) + '\n' for s in samples))
                    atomic_json(result_path, {'status': 'SUCCEEDED', 'identity_sha256': fingerprint(checkpoint_identity),
                        'source_artifact_sha256': source_hashes['artifact.json.gz'],
                        **means, 'encoder_profiles': profiles, 'shared_rewrite_proof': proof,
                        'top1_agreement_with_quality': agreement, 'measurement': timing})
                    atomic_json(output_hashes, {n: sha256(output / n) for n in ['timing.json', 'latency.jsonl']})
                    done += 1
                    report(args.output, manifest)
                    heartbeat.update(completed_methods=done, target_methods=len(manifest['methods']))
                del search, encoders
                gc.collect()
            heartbeat.update(status='SUCCEEDED', stage='mean-latency-finished', completed_methods=done)
            return 0
        except BaseException as exc:
            message = f'{type(exc).__name__}: {exc}'
            for name in ('OPENAI_API_KEY', 'HF_TOKEN'):
                token = _dotenv_value(name, '.env')
                if token:
                    message = message.replace(token, '[redacted]')
            heartbeat.update(status='INTERRUPTED' if isinstance(exc, KeyboardInterrupt) else 'BLOCKED', error=message)
            print(message, flush=True)
            return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('quality-campaign', 'assets', 'source-job', 'output'):
        parser.add_argument('--' + field, type=Path, required=True)
    parser.add_argument('--encoding-mode', choices=['shared-profile'], default='shared-profile')
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt('SIGTERM')))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
