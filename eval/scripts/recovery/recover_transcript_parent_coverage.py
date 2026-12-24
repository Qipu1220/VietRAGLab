#!/usr/bin/env python3
"""Versioned transcript recovery: local support and whole-parent numeric coverage."""

import argparse
import json
import re
import threading
from dataclasses import replace
from pathlib import Path

from recover_transcript_corpus import local_spans

from vietraglab.commands.common import _dotenv_value
from vietraglab.data import dataset_fingerprints, load_prepared_dataset
from vietraglab.evaluation import paper_campaign_job
from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.evaluation.experiment_search import sha256
from vietraglab.evaluation.paper_campaign_job import audited_profile
from vietraglab.transformations.encoder_budget import EncoderBudget
from vietraglab.transformations.factuality import PARENT_NUMERIC_POLICY, FactualAuditor, numbers, quantities
from vietraglab.transformations.models import SourceDocument, TransformationResult, stable_hash
from vietraglab.transformations.runner import (
    OpenAIJSONClient,
    TransformationConfig,
    TransformationRunner,
    _source_windows,
)
from vietraglab.transformations.serialization import build_index_records, write_transformation_artifacts
from vietraglab.transformations.tokenizer import TiktokenTokenCounter
from vietraglab.transformations.validation import canonicalize_payload

POLICY = "transcript-parent-coverage-correction-v2"
ALLOWED_CHANGES = {'vietraglab/transformations/factuality.py', 'vietraglab/transformations/validation.py',
                   'vietraglab/evaluation/paper_campaign_job.py', 'vietraglab/evaluation/experiment_search.py'}
AUDIT_RETRY_ERRORS = {'semantic audit omitted/duplicated extraction verdicts',
                      'semantic audit omitted/duplicated anchor verdicts',
                      'semantic audit source identity differs'}
INSTRUCTION = """Transform the immutable Vietnamese transcript directly, even when
there is no punctuation. Return coherent grounded Vietnamese extractions and
answerable Vietnamese anchors, with exact source evidence. Do not correct ASR
errors or normalize ambiguous number spellings into assumed quantities. Preserve
uncertainty: if a number-bearing phrase is unclear, explicitly quote that phrase
and say it is unclear instead of inventing its meaning or omitting it.
Every unit's numbers/units must be supported by its own evidence. Units need not
repeat unrelated numbers from the same cited paragraph; the ENTIRE collection
must retain every source number/unit and every substantive source fact. Use the
required-number list and verbatim numeric mentions as a coverage checklist.
Preserve entity/actor/object relationships, qualifiers and conditions. Each
anchor needs its own supporting evidence and must end with '?'. Do not use
benchmark questions, answers or outside knowledge. Return the canonical schema.
"""


def validate_migration(args):
    baseline = json.loads((args.source_job / 'job.json').read_text())
    old = json.loads((args.source_snapshot / 'manifest.json').read_text())
    new = json.loads((args.snapshot / 'manifest.json').read_text())
    for snapshot, manifest in ((args.source_snapshot, old), (args.snapshot, new)):
        for name, digest in manifest['source_hashes'].items():
            if sha256(snapshot / 'src' / name) != digest:
                raise ValueError(f'snapshot changed: {name}')
    expected = {**baseline['producer_dependencies'], 'evaluation/paper_campaign_job.py': baseline['producer_sha256']}
    if any(old['source_hashes'].get('vietraglab/' + name) != digest for name, digest in expected.items()):
        raise ValueError('baseline snapshot does not match the stopped producer')
    changed = {n for n in set(old['source_hashes']) | set(new['source_hashes'])
               if old['source_hashes'].get(n) != new['source_hashes'].get(n)}
    if changed != ALLOWED_CHANGES or new['query_rewriter_contract'] != old['query_rewriter_contract']:
        raise ValueError('migration changes more than the reviewed corpus validation implementation')
    if Path(paper_campaign_job.__file__).resolve() != (args.snapshot / 'src/vietraglab/evaluation/paper_campaign_job.py').resolve():
        raise ValueError('recovery must import the new immutable snapshot')
    return {**baseline, 'producer_sha256': new['source_hashes']['vietraglab/evaluation/paper_campaign_job.py'],
            'migration': {'source_job': str(args.source_job), 'source_job_sha256': sha256(args.source_job / 'job.json'),
                          'snapshot': str(args.snapshot), 'manifest_sha256': sha256(args.snapshot / 'manifest.json'),
                          'changed_files': sorted(changed)}}


class ParentCoverageClient:
    def __init__(self, client):
        self.client, self.model = client, client.model
        self.latest, self.lock, self.requests = {}, threading.Lock(), []

    @property
    def last_usage(self):
        return self.client.last_usage

    def complete(self, *, system_prompt, user_input, schema):
        body = json.loads(user_input)
        source = body['source']
        text = source['text']
        source['spans'] = local_spans(text)
        source['required_numbers'] = sorted(numbers(text))
        source['required_quantities'] = sorted(quantities(text))
        source['numeric_mentions'] = []
        seen = set()
        for match in re.finditer(r'[+-]?\d+(?:[.,:/-]\d+)*', text):
            if match.group() in seen:
                continue
            seen.add(match.group())
            start, end = max(0, match.start() - 60), min(len(text), match.end() + 60)
            source['numeric_mentions'].append({'start': start, 'end': end, 'text': text[start:end]})
        key = (source['source_id'], stable_hash(text))
        feedback = body.setdefault('correction', {})
        feedback.update(policy=POLICY, instruction=INSTRUCTION)
        with self.lock:
            if key in self.latest:
                feedback['rejected_candidate'] = self.latest[key]
        value = self.client.complete(system_prompt=system_prompt, user_input=json.dumps(body, ensure_ascii=False), schema=schema)
        value = json.loads(value) if isinstance(value, str) else value
        with self.lock:
            self.latest[key] = value
            self.requests.append({'parent': source['source_id'], 'request_sha256': stable_hash(body)})
        return value


class RecoveryAuditor(FactualAuditor):
    """Retry malformed audit responses; never retry a negative content verdict."""

    def validate(self, source, payload, *, coverage_scope=None):
        scope = source.text if coverage_scope is None else coverage_scope
        identity = {**self.contract, 'source_id': source.parent_doc_id, 'source_hash': source.source_hash,
                    'payload_hash': stable_hash(payload), 'scope_hash': stable_hash(scope)}
        path = self.directory / f'{stable_hash(identity)}.json'
        for attempt in range(1, 4):
            try:
                return super().validate(source, payload, coverage_scope=coverage_scope)
            except ValueError as exc:
                if str(exc) not in AUDIT_RETRY_ERRORS:
                    raise
                if path.exists():
                    archive = self.directory / 'invalid-verdicts'
                    archive.mkdir(exist_ok=True)
                    destination = archive / f'{path.stem}.{sha256(path)}.json'
                    if destination.exists() and sha256(destination) != sha256(path):
                        raise ValueError('invalid audit archive collision') from exc
                    path.replace(destination)
                    print(f'audit malformed response preserved: parent={source.parent_doc_id} attempt={attempt}/3 path={destination}', flush=True)
                if attempt == 3:
                    raise


def prepare(args):
    frozen = validate_migration(args)
    binding = json.loads(args.assets.read_text())['VlogQA']
    baseline_binding = frozen['bindings']['VlogQA']
    for field in ('prepared_dataset', 'dataset_identity', 'scope', 'reformulations', 'query_vectors', 'query_rewriter_contract'):
        if binding[field] != baseline_binding[field]:
            raise ValueError(f'preserve frozen data/query assets: {field}')
    dataset, _ = load_prepared_dataset(binding['prepared_dataset'])
    if dataset_fingerprints(dataset) != binding['dataset_identity']:
        raise ValueError('frozen dataset identity changed')
    if _dotenv_value('OPENAI_LLM_MODEL', '.env') != frozen['llm_model']:
        raise ValueError('offline GPT model changed')
    chosen = set(args.parents) if args.parents else set(dataset.doc_ids)
    if len(chosen) != len(args.parents or chosen) or not chosen <= set(dataset.doc_ids):
        raise ValueError('duplicate or out-of-sample parent')
    sources = [SourceDocument('VlogQA', parent, text, source_file=binding['prepared_dataset'], source_record=str(i))
               for i, (parent, text) in enumerate(zip(dataset.doc_ids, dataset.contexts)) if parent in chosen]
    if not args.parents:
        smoke = json.loads(args.smoke_report.read_text())
        hashes = {s.parent_doc_id: s.source_hash for s in sources}
        if (smoke.get('status') != 'SUCCEEDED' or smoke.get('policy') != POLICY
                or smoke.get('helper_sha256') != sha256(Path(__file__)) or len(smoke.get('source_hashes', {})) < 5
                or smoke.get('producer_sha256') != frozen['producer_sha256']
                or any(hashes.get(p) != h for p, h in smoke.get('source_hashes', {}).items())):
            raise ValueError('complete sampled corpus requires a successful matching five-parent smoke')
    counter = TiktokenTokenCounter('text-embedding-3-large')
    config = TransformationConfig(dataset='VlogQA', model=frozen['llm_model'], transform_version=POLICY,
        embedding_limit=512, tokenizer_revision=counter.revision, workers=4, max_validation_retries=2,
        cache_dir=str(args.cache_root), checkpoint_path=str(args.cache_root / 'checkpoint.sqlite'))
    return frozen, audited_profile('VlogQA'), counter, config, sources


def correction_for(source, correction):
    if correction and 'corrections' in correction:
        matches = [c for c in correction['corrections'] if c['parent'] == source.parent_doc_id]
        if len(matches) > 1:
            raise ValueError('duplicate reviewed parent')
        return matches[0] if matches else None
    return correction if correction and correction['parent'] == source.parent_doc_id else None


def reviewed_payload(path, payload, source, correction):
    correction = correction_for(source, correction)
    if correction is None or source.parent_doc_id != correction['parent']:
        return payload
    if (path.resolve() != Path(correction['rejected_path']).resolve()
            or sha256(path) != correction['rejected_sha256']
            or source.source_hash != correction['source_hash'] or payload != correction['before']):
        raise ValueError('reviewed ASR candidate/source identity changed')
    return correction['after']


def candidate_path(directory, key, source, correction):
    """Pin explicit review evidence even when newer rejected retries exist."""
    correction = correction_for(source, correction)
    if correction and source.parent_doc_id == correction['parent']:
        path = Path(correction['rejected_path'])
        if (path.parent.resolve() != (directory / 'rejected').resolve()
                or not path.name.startswith(key + '-attempt-') or path.suffix != '.json'):
            return None
        if not path.is_file():
            raise ValueError('reviewed rejected candidate is missing')
        return path
    valid = directory / (key + '.json')
    rejected = list((directory / 'rejected').glob(key + '-attempt-*.json'))
    return valid if valid.exists() else max(rejected, key=lambda p: p.stat().st_mtime_ns) if rejected else None


def run(args):
    with WriterLock(args.source_job), WriterLock(args.job_root):
        frozen, profile, counter, config, sources = prepare(args)
        if args.check:
            print(json.dumps({'status': 'PREFLIGHT_PASSED', 'policy': POLICY, 'parents': [s.parent_doc_id for s in sources],
                              'migration': frozen['migration'],
                              'max_generation_requests': 0 if getattr(args, 'reviewed_only', False) else 3 * len(sources)}))
            return 0
        if args.output.exists():
            raise ValueError('preserve earlier recovery evidence; choose a new output')
        args.output.mkdir(parents=True)
        with WriterLock(args.output), ProcessLog(args.output, dataset='VlogQA') as process:
            correction_path = getattr(args, 'reviewed_correction', None)
            correction = json.loads(correction_path.read_text()) if correction_path else None
            report = {'status': 'RUNNING', 'policy': POLICY, 'policy_sha256': stable_hash(INSTRUCTION),
                'numeric_coverage_policy': PARENT_NUMERIC_POLICY, 'helper_sha256': sha256(Path(__file__)),
                'catalog_helper_sha256': sha256(Path(__file__).with_name('recover_transcript_corpus.py')),
                'producer_sha256': frozen['producer_sha256'], 'audit_contract': frozen['factual_audit'],
                'migration': frozen['migration'], 'dataset': 'VlogQA', 'parents': [s.parent_doc_id for s in sources],
                'source_hashes': {s.parent_doc_id: s.source_hash for s in sources}}
            report['generation_allowed'] = not getattr(args, 'reviewed_only', False)
            report['audit_retry_policy'] = {'max_validations': 3, 'retry_errors': sorted(AUDIT_RETRY_ERRORS),
                                            'negative_content_verdicts_retried': False}
            if correction_path:
                corrections = correction.get('corrections', [correction])
                parents = [c['parent'] for c in corrections]
                if len(set(parents)) != len(parents) or not set(parents) <= set(report['source_hashes']):
                    raise ValueError('reviewed parent outside recovery scope')
                report['reviewed_source_correction'] = {'path': str(correction_path), 'sha256': sha256(correction_path)}
            atomic_json(args.output / 'specification.json', report)
            atomic_json(args.output / 'report.json', report)
            try:
                auditor = RecoveryAuditor(OpenAIJSONClient(config.model, env_file='.env', timeout=180),
                                         Path('.cache/vietraglab/factual-audit/source-entailment-v1'))
                if auditor.contract != frozen['factual_audit']:
                    raise ValueError('semantic audit contract changed')
                reused, units, anchors = {}, [], []
                namespaces = [(args.cache_root, POLICY),
                    (args.source_job / 'transcript-recovery-v1/generation-cache', 'transcript-local-evidence-correction-v1'),
                    (Path('.cache/vietraglab/transformations/VlogQA'), 'corpus-transform-v1'),
                    (args.source_job / 'corpus-continuation/VlogQA/attempt-0001/generation-cache', 'source-backed-candidate-correction-v1')]
                for directory, version in namespaces:
                    old = replace(config, transform_version=version, cache_dir=str(directory))
                    runner = TransformationRunner(profile, old, None, counter)
                    for source in sources:
                        if source.parent_doc_id in reused or len(_source_windows(source, counter, old)) != 1:
                            continue
                        key = runner._cache_key(source, 0)
                        valid = directory / (key + '.json')
                        path = candidate_path(directory, key, source, correction)
                        if path is None:
                            continue
                        value = json.loads(path.read_text())
                        payload = value if path == valid else value['response']
                        if correction_for(source, correction):
                            payload = reviewed_payload(path, payload, source, correction)
                        process.update(stage='revalidating-existing-candidates', parent=source.parent_doc_id, total=len(sources), completed=len(reused))
                        try:
                            checked_units, checked_anchors = canonicalize_payload(payload, source, profile, auditor=auditor)
                        except ValueError as exc:
                            process.event('candidate-still-rejected', parent=source.parent_doc_id, path=str(path), error=str(exc))
                            continue
                        units.extend(checked_units)
                        anchors.extend(checked_anchors)
                        reused[source.parent_doc_id] = {'path': str(path), 'sha256': sha256(path), 'original_generation_policy': version,
                            'acceptance': 'fresh hard validation and unchanged semantic audit under parent numeric coverage'}
                missing = [s for s in sources if s.parent_doc_id not in reused]
                if missing and getattr(args, 'reviewed_only', False):
                    report['missing_parents'] = [s.parent_doc_id for s in missing]
                    raise ValueError('reviewed-only validation failed; inspect candidate-still-rejected events; no new generation requested')
                client = ParentCoverageClient(OpenAIJSONClient(config.model, env_file='.env', timeout=180))
                process.update(stage='parent-coverage-transformation', total=len(sources), completed=len(reused), reused_parents=len(reused))
                if missing:
                    runner = TransformationRunner(profile, config, client, counter, auditor=auditor,
                        progress=lambda done, total, extractions, questions, failures: process.update(
                            completed=len(reused) + done, total=len(sources), failures=failures,
                            extraction_units=len(units) + extractions, anchor_questions=len(anchors) + questions))
                    result = runner.transform(missing)
                else:
                    result = TransformationResult([], [], [], {})
                result.sources = sources
                result.extractions = units + result.extractions
                result.anchors = anchors + result.anchors
                provenance = {'policy': POLICY, 'specification_path': str(args.output / 'specification.json'),
                              'specification_sha256': sha256(args.output / 'specification.json')}
                result.extractions = [replace(u, metadata={**u.metadata, 'generation_repair': provenance}) for u in result.extractions]
                budget = EncoderBudget()
                result.manifest.update(encoder_budget=budget.contract, tokenizer_revision=budget.revision, numeric_coverage_policy=PARENT_NUMERIC_POLICY)
                build_index_records(result, arm='extraction-anchors', counter=budget)
                for model in ('e5', 'openai', 'aiteamvn', 'jina'):
                    for arm in ('extraction', 'anchors'):
                        budget.validate(result.records[arm], model)
                artifact = args.output / 'transform'
                write_transformation_artifacts(result, artifact, dataset='VlogQA', transform_version=POLICY,
                    profile_version=profile.prompt_version, schema_version=profile.schema_version, model=config.model,
                    model_settings={}, tokenizer_revision=budget.revision,
                    source_metadata={'generation_repair': provenance, 'audit_contract': auditor.contract,
                                     'numeric_coverage_policy': PARENT_NUMERIC_POLICY, 'reused_parents': reused})
                report.update(status='SUCCEEDED', artifact=str(artifact), generation_usage=result.usage, audit_usage=auditor.usage,
                              requests=client.requests, reused_parents=reused, failures=[])
                atomic_json(args.output / 'report.json', report)
                process.update(status='SUCCEEDED', stage='validated-parent-coverage-artifact-ready', completed=len(sources), total=len(sources))
                return 0
            except Exception as exc:
                report.update(status='BLOCKED', error=str(exc))
                atomic_json(args.output / 'report.json', report)
                process.update(status='BLOCKED', error=str(exc))
                return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('job-root', 'source-job', 'source-snapshot', 'snapshot', 'assets', 'cache-root', 'output'):
        parser.add_argument('--' + field, type=Path, required=True)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument('--parents', nargs='+')
    scope.add_argument('--smoke-report', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--reviewed-correction', type=Path, help='Explicit source-backed before/after repair; never overwrite rejected cache')
    parser.add_argument('--reviewed-only', action='store_true', help='Revalidate existing candidates without generating replacements')
    return run(parser.parse_args())


if __name__ == '__main__':
    raise SystemExit(main())
