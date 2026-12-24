#!/usr/bin/env python3
"""Five-parent smoke, complete sampled corpus, then the versioned producer."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, process_status

ROOT = Path('eval/outputs/jobs/paper-q1000-qwen-query-v6-2026-10-13')
SOURCE = Path('eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12')
RECOVERY = ROOT / 'parent-coverage-recovery'
SNAPSHOT = Path('eval/outputs/implementations/qwen-query-v6-2026-10-13')


def smoke_stage_name(value):
    if not re.fullmatch(r'(?:smoke|reviewed-smoke(?:-v[1-9][0-9]*)?)', value):
        raise argparse.ArgumentTypeError('use smoke or reviewed-smoke[-vN]')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewed-correction', type=Path)
    parser.add_argument('--smoke-stage', default=None, type=smoke_stage_name)
    args = parser.parse_args()
    workflow = ROOT / 'continuation'
    workflow.mkdir(parents=True, exist_ok=True)
    with WriterLock(workflow), ProcessLog(workflow, producer_process=str(ROOT / 'process.json')) as process:
        try:
            if process_status(SOURCE)['writer_active'] or process_status(ROOT)['writer_active']:
                raise ValueError('leave any active producer untouched')
            base = [sys.executable, 'eval/scripts/recovery/recover_transcript_parent_coverage.py',
                '--job-root', str(ROOT), '--source-job', str(SOURCE),
                '--source-snapshot', 'eval/outputs/implementations/qwen-query-v5-2026-10-12',
                '--snapshot', str(SNAPSHOT), '--assets', 'eval/configs/research-assets.paper-q1000-qwen-v6.json',
                '--cache-root', str(RECOVERY / 'generation-cache')]
            smoke_stage = args.smoke_stage or ('reviewed-smoke' if args.reviewed_correction else 'smoke')
            if args.reviewed_correction:
                base += ['--reviewed-correction', str(args.reviewed_correction)]
            RECOVERY.mkdir(parents=True, exist_ok=True)
            for stage, scope in (
                    (smoke_stage, ['--parents', 'doc-000982', 'doc-000765', 'doc-000155', 'doc-000306', 'doc-000101']),
                    ('corpus', ['--smoke-report', str(RECOVERY / smoke_stage / 'report.json')])):
                process.update(stage=stage, dataset='VlogQA', stage_process=str(RECOVERY / stage / 'process.json'))
                process.event('stage-started', stage=stage)
                with (RECOVERY / 'recovery.log').open('a') as stream:
                    review_flags = ['--reviewed-only'] if stage == smoke_stage and args.reviewed_correction else []
                    result = subprocess.run([*base, '--output', str(RECOVERY / stage), *scope, *review_flags], stdout=stream, stderr=subprocess.STDOUT)
                report = RECOVERY / stage / 'report.json'
                if result.returncode or not report.exists() or json.loads(report.read_text()).get('status') != 'SUCCEEDED':
                    raise ValueError(f'{stage} incomplete; inspect {report} and recovery.log')
                process.event('stage-succeeded', stage=stage, report=str(report))
            setup = process_status('eval/outputs/jobs/qwen-query-model-v5-2026-10-12')
            manifest = json.loads((SNAPSHOT / 'manifest.json').read_text())
            if setup['effective_status'] != 'SUCCEEDED' or setup.get('query_rewriter_contract') != manifest['query_rewriter_contract']:
                raise ValueError('unchanged Qwen readiness evidence does not match')
            process.update(stage='producer-running', dataset=None, stage_process=str(ROOT / 'process.json'))
            process.event('versioned-producer-starting')
            result = subprocess.run(['bash', 'eval/scripts/runners/run_paper_campaign_qwen_v6_background.sh'])
            state = process_status(ROOT)
            if result.returncode and state.get('stage') == 'grounded-transformation':
                # Keep the established one-round automatic recovery for later datasets.
                result = subprocess.run([sys.executable, 'eval/scripts/recovery/continue_corpus_campaign.py',
                    '--job-root', str(ROOT), '--assets', 'eval/configs/research-assets.paper-q1000-qwen-v6.json',
                    '--output', str(ROOT / 'corpus-continuation'),
                    '--runner', 'eval/scripts/runners/run_paper_campaign_qwen_v6_background.sh'])
                state = process_status(ROOT)
            terminal = 'BLOCKED' if result.returncode else state['effective_status']
            process.update(status=terminal, stage='producer-returned', producer_status=state['effective_status'],
                           completion_note='Inspect quality artifacts; online retrieval timing remains a separate pending stage.')
            return result.returncode
        except Exception as exc:
            process.update(status='BLOCKED', error=str(exc))
            process.event('continuation-blocked', error=str(exc))
            return 1


if __name__ == '__main__':
    raise SystemExit(main())
