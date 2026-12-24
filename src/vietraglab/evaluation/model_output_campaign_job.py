"""Evaluate generated corpus content unchanged; quality checks are diagnostics."""

import argparse
import gzip
import json
import re
import signal
import tempfile
from dataclasses import replace
from pathlib import Path

from ..transformations.models import ExtractionUnit, GroundedAnchor, SourceReference, TransformationResult, stable_hash
from ..transformations.runner import (
    OpenAIJSONClient,
    ResponseCache,
    TransformationConfig,
    TransformationRunner,
    _source_windows,
)
from ..transformations.serialization import build_index_records, write_transformation_artifacts
from ..transformations.tokenizer import TiktokenTokenCounter
from ..transformations.validation import MODEL_OUTPUT_POLICY, canonicalize_payload
from .campaign_progress import atomic_json
from .experiment_search import sha256
from .paper_campaign_job import audited_profile, canonical_payload
from .qwen_campaign_job import QwenQueryJob


def output_profile(dataset):
    original = audited_profile(dataset)
    return replace(original, validation_rules={**original.validation_rules,
        'corpus_output_policy': MODEL_OUTPUT_POLICY, 'require_parent_anchor': False})


class OutputValidation:
    contract = {'version': MODEL_OUTPUT_POLICY, 'semantic_audit': 'NOT_REQUIRED_BY_USER_PROTOCOL',
                'quality_checks': 'diagnostic-only', 'manual_repair': False,
                'structural_validation': 'canonical-schema/source-identity/exact-evidence-offsets'}


def response_candidates(directory, key):
    """Last usable native response; never load reviewed before/after overrides."""
    valid = directory / f'{key}.json'
    rejected = list((directory / 'rejected').glob(f'{key}-attempt-*.json'))
    rejected.sort(key=lambda p: (int(re.search(r'-attempt-(\d+)', p.name).group(1)), p.stat().st_mtime_ns), reverse=True)
    paths = [valid] if valid.exists() else []
    return paths + rejected


def native_namespaces(dataset):
    yield Path('.cache/vietraglab/transformations') / dataset, 'corpus-transform-v1'
    yield Path('.cache/vietraglab/transformations') / dataset, 'corpus-transform-parent-coverage-v1'
    for path in sorted(Path('eval/outputs/jobs').glob(f'*/corpus-continuation/{dataset}/attempt-*/generation-cache')):
        yield path, 'source-backed-candidate-correction-v1'
    if dataset == 'VlogQA':
        for path in sorted(Path('eval/outputs/jobs').glob('*/parent-coverage-recovery/generation-cache')):
            yield path, 'transcript-parent-coverage-correction-v2'
        for path in sorted(Path('eval/outputs/jobs').glob('*/transcript-recovery-v1/generation-cache')):
            yield path, 'transcript-local-evidence-correction-v1'


def adopt_native_response(source, window, number, original_profile, profile, config, counter, namespaces):
    candidates = []
    for directory, version in namespaces:
        old = replace(config, transform_version=version)
        runner = TransformationRunner(original_profile, old, None, counter)
        key = runner._cache_key(window, number)
        for path in response_candidates(directory, key):
            candidates.append((path, version, key))
    candidates.sort(key=lambda item: item[0].stat().st_mtime_ns, reverse=True)
    for path, version, key in candidates:
        try:
            value = json.loads(path.read_text())
            payload = value.get('response') if isinstance(value, dict) and path.parent.name == 'rejected' else value
            canonicalize_payload(payload, source, profile, coverage_scope=window.text)
        except (TypeError, ValueError):
            continue
        return payload, {'path': str(path), 'sha256': sha256(path), 'cache_key': key,
            'generation_version': version, 'source_hash': source.source_hash,
            'payload_hash': stable_hash(payload), 'prior_validation_error': value.get('validation_error') if path.parent.name == 'rejected' else None}
    return None, None


class ModelOutputJob(QwenQueryJob):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if any(b.get('corpus_output_policy') != MODEL_OUTPUT_POLICY for b in self.bindings.values()):
            raise ValueError('every dataset must freeze the observational corpus policy')
        self.corpus_output_policy = MODEL_OUTPUT_POLICY
        self.auditor = OutputValidation()

    def transform(self, dataset, sources, asset_root):
        asset_root.mkdir(parents=True, exist_ok=True)
        binding = self.bindings[dataset]
        directory = Path(binding['transformation_directory'])
        profile, original = output_profile(dataset), audited_profile(dataset)
        if (directory / 'manifest.json').exists():
            self.validate_saved_output(directory, sources, profile)
            return directory
        counter = TiktokenTokenCounter('text-embedding-3-large')
        cache_dir = Path('.cache/vietraglab/model-output') / dataset / MODEL_OUTPUT_POLICY
        config = TransformationConfig(dataset=profile.name, model=self.model, transform_version=MODEL_OUTPUT_POLICY,
            cache_dir=str(cache_dir), checkpoint_path=str(cache_dir / 'checkpoint.sqlite'),
            tokenizer_revision=counter.revision, workers=4, max_validation_retries=2)
        cache = ResponseCache(cache_dir)
        runner = TransformationRunner(profile, config, OpenAIJSONClient(self.model, env_file='.env'), counter)
        namespaces = list(native_namespaces(dataset))
        origins = {}
        for i, source in enumerate(sources):
            self.heartbeat.update(stage='reuse-generated-output', parent=source.parent_doc_id,
                                  completed=i, total=len(sources), branch='extraction+anchors')
            windows = _source_windows(source, counter, config)
            for number, window in enumerate(windows):
                key = runner._cache_key(window, number)
                if (cache_dir / f'{key}.json').exists():
                    continue
                payload, origin = adopt_native_response(source, window, number, original, profile, config, counter, namespaces)
                if payload is not None:
                    cache.put(key, payload)
                    origins[f'{source.parent_doc_id}/{number}'] = origin
        # Reuse existing successful artifacts only when no native cache is available.
        source_map = {s.parent_doc_id: s for s in sources}
        for path, metadata in self.transform_candidates:
            if (metadata.get('dataset') != dataset or metadata.get('model') != self.model
                    or metadata.get('prompt_version') != original.prompt_version
                    or metadata.get('schema_version') != original.schema_version):
                continue
            if metadata.get('source_metadata', {}).get('generation_repair'):
                continue  # Explicit reviewed repairs are not native model outputs.
            with gzip.open(path / 'source_catalog.json.gz', 'rt') as stream:
                old_sources = {s['parent_doc_id']: s for s in json.load(stream)}
            units, anchors = {}, {}
            for name, cls, destination in [('units.jsonl', ExtractionUnit, units), ('anchors.jsonl', GroundedAnchor, anchors)]:
                for line in (path / name).read_text().splitlines():
                    value = json.loads(line)
                    value['source_refs'] = tuple(SourceReference(**r) for r in value['source_refs'])
                    destination.setdefault(value['parent_doc_id'], []).append(cls(**value))
            for parent, source in source_map.items():
                windows = _source_windows(source, counter, config)
                if len(windows) != 1 or old_sources.get(parent, {}).get('text') != source.text or not units.get(parent):
                    continue
                key = runner._cache_key(windows[0], 0)
                if (cache_dir / f'{key}.json').exists():
                    continue
                payload = canonical_payload(source, units[parent], anchors.get(parent, []))
                try:
                    canonicalize_payload(payload, source, profile)
                except (TypeError, ValueError):
                    continue
                cache.put(key, payload)
                origins[f'{parent}/0'] = {'path': str(path), 'manifest_sha256': sha256(path / 'manifest.json'),
                    'units_sha256': sha256(path / 'units.jsonl'), 'anchors_sha256': sha256(path / 'anchors.jsonl'),
                    'payload_hash': stable_hash(payload), 'source_hash': source.source_hash,
                    'origin': 'historical-artifact; no new repair'}
        origin_path = self.root / f'{dataset}-model-output-origins.json'
        if origin_path.exists():
            origins = {**json.loads(origin_path.read_text()), **origins}
        atomic_json(origin_path, origins)
        self.record(stage='model-output-cache-adoption', dataset=dataset, adopted_windows=len(origins), policy=MODEL_OUTPUT_POLICY)
        def progress(done, total, extractions, questions, failures):
            self.heartbeat.update(stage='model-output-transformation', completed=done, total=total,
                                  extraction_units=extractions, anchor_questions=questions, failures=failures)
        runner.progress = progress
        result = runner.transform(sources)
        result.manifest.update(encoder_budget=self.budget.contract, tokenizer_revision=self.budget.revision,
            factual_validation_version=MODEL_OUTPUT_POLICY, corpus_output_policy=MODEL_OUTPUT_POLICY,
            semantic_audit='NOT_REQUIRED_BY_USER_PROTOCOL', manual_repair=False)
        build_index_records(result, arm='extraction-anchors', counter=self.budget)
        for model in ('e5', 'openai', 'aiteamvn', 'jina'):
            for arm in ('extraction', 'anchors'):
                self.budget.validate(result.records[arm], model)
        identities = {}
        for source in sources:
            us = [u for u in result.extractions if u.parent_doc_id == source.parent_doc_id]
            qs = [a for a in result.anchors if a.parent_doc_id == source.parent_doc_id]
            identities[source.parent_doc_id] = {'source_hash': source.source_hash,
                'payload_hash': stable_hash(canonical_payload(source, us, qs)),
                'quality_warnings': [w for u in us for w in u.metadata.get('quality_warnings', [])],
                'parent_quality_warnings': us[0].metadata.get('parent_quality_warnings', []) if us else [],
                'anchors_empty': not qs, 'acceptance': 'MODEL_OUTPUT_RETAINED'}
        missing = {arm: sorted(set(source_map) - {r.parent_doc_id for r in result.records[arm]})
                   for arm in ('extraction', 'anchors')}
        staging = Path(tempfile.mkdtemp(prefix=directory.name + '.staging-', dir=asset_root))
        write_transformation_artifacts(result, staging, dataset=dataset, transform_version=MODEL_OUTPUT_POLICY,
            profile_version=profile.prompt_version, schema_version=profile.schema_version, model=self.model,
            model_settings={}, tokenizer_revision=self.budget.revision, source_metadata={
                'factual_validation_version': MODEL_OUTPUT_POLICY, 'corpus_output_policy': MODEL_OUTPUT_POLICY,
                'semantic_audit': 'NOT_REQUIRED_BY_USER_PROTOCOL', 'manual_repair': False,
                'missing_representation_parents': missing, 'output_origins': str(origin_path),
                'output_origins_sha256': sha256(origin_path)})
        atomic_json(staging / 'model-output-validation.json', {'contract': self.auditor.contract,
            'parents': len(sources), 'identities': identities, 'missing_representation_parents': missing})
        staging.rename(directory)
        self.record(stage='model-output-transformation-complete', dataset=dataset,
                    policy=MODEL_OUTPUT_POLICY, missing_representation_parents=missing, usage=result.usage)
        return directory

    def validate_saved_output(self, directory, sources, profile):
        from ..commands.transformation import _read_transformation_records
        records, catalog, metadata = _read_transformation_records(directory, 'extraction')
        if metadata.get('source_metadata', {}).get('corpus_output_policy') != MODEL_OUTPUT_POLICY:
            raise ValueError('saved output belongs to a different corpus policy')
        if {p: s.text for p, s in catalog.items()} != {s.parent_doc_id: s.text for s in sources}:
            raise ValueError('saved model output has different frozen sources')
        proof = json.loads((directory / 'model-output-validation.json').read_text())
        if proof['contract'] != self.auditor.contract or set(proof['identities']) != set(catalog):
            raise ValueError('saved model-output validation contract/coverage changed')
        values = []
        for name, cls in [('units.jsonl', ExtractionUnit), ('anchors.jsonl', GroundedAnchor)]:
            items = []
            for line in (directory / name).read_text().splitlines():
                value = json.loads(line)
                value['source_refs'] = tuple(SourceReference(**r) for r in value['source_refs'])
                items.append(cls(**value))
            values.append(items)
        for source in sources:
            payload = canonical_payload(source, [u for u in values[0] if u.parent_doc_id == source.parent_doc_id],
                [a for a in values[1] if a.parent_doc_id == source.parent_doc_id])
            identity = proof['identities'][source.parent_doc_id]
            if identity['source_hash'] != source.source_hash or identity['payload_hash'] != stable_hash(payload):
                raise ValueError('saved model output/source differs from validation proof')
            canonicalize_payload(payload, source, profile)
        result = TransformationResult(sources, values[0], values[1], {}, manifest=metadata['serialization_identity'])
        expected = build_index_records(result, arm='extraction-anchors', counter=self.budget)
        for arm in ('extraction', 'anchors'):
            saved, _, _ = _read_transformation_records(directory, arm)
            if [r.to_dict() for r in saved] != [r.to_dict() for r in expected[arm]]:
                raise ValueError('saved model-output serialization changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('campaign', 'assets', 'job-root', 'query-config'):
        parser.add_argument('--' + field, type=Path, required=True)
    parser.add_argument('--batch-size', type=int, default=64)
    args = parser.parse_args()
    if args.batch_size <= 0:
        parser.error('batch-size must be positive')
    args.job_root.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGTERM, lambda sig, frame: (_ for _ in ()).throw(KeyboardInterrupt('SIGTERM')))
    import torch
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(8)
    with threadpool_limits(limits=8):
        ModelOutputJob(args.campaign, json.loads(args.assets.read_text()), args.job_root,
                       batch_size=args.batch_size, query_config=json.loads(args.query_config.read_text())).run()


if __name__ == '__main__':
    main()
