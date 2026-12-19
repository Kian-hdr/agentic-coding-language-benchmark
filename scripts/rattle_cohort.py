#!/usr/bin/env python3
"""Offline integrity checks and report derivation for the additive Rattle cohort."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COHORT = ROOT / 'cohorts/rattle_2026_12_19'
LANGUAGES = ['python', 'typescript', 'go', 'rust', 'swift', 'kotlin', 'moonbit', 'baml', 'zero', 'rattle']
PILOT_STAGES = [('initial_pilot', 69), ('extension', 89)]
DEEP_STAGES = ['initial_deep', 'optimized', 'maintenance']


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def author_records(language):
    if language == 'rattle':
        records = [load(COHORT / 'authoring' / f'pilot{trial}' / stage / 'metrics.json')
                   for trial in (1, 2) for stage, _ in PILOT_STAGES]
        records.extend(load(COHORT / 'authoring/deep' / stage / 'metrics.json') for stage in DEEP_STAGES)
        return records
    records = [load(ROOT / 'archive/pilot/metrics' / f'{language}_{trial}' / f'{stage}_metrics.json')
               for trial in (1, 2) for stage in ('initial', 'extension')]
    records.extend(load(ROOT / 'archive/deep/metrics' / language / f'{stage}_metrics.json')
                   for stage in ('initial', 'optimized', 'maintenance'))
    return records


def pilot_reports(language):
    if language == 'rattle':
        return [load(COHORT / 'results' / f'pilot{trial}' / stage / 'evaluation.json')
                for trial in (1, 2) for stage, _ in PILOT_STAGES]
    return [load(ROOT / 'archive/pilot/results' / f'{language}_{trial}_{stage}_evaluation.json')
            for trial in (1, 2) for stage in ('initial', 'extension')]


def maintenance_report(language):
    if language == 'rattle':
        return load(COHORT / 'results/deep/maintenance/validate.json')
    return load(ROOT / 'archive/deep/results' / f'{language}_maintenance_validate.json')


def matches(report):
    recorded = 0
    for r in report['records']:
        expected = r.get('expected_responses')
        mismatches = r.get('mismatch_count')
        if expected is not None and mismatches is not None and r.get('exit_code') == 0 and not r.get('timed_out') and not r.get('checker_error'):
            recorded += max(0, expected - mismatches)
    return recorded


def effort(language):
    records = author_records(language)
    elapsed = sum(r.get('elapsed_seconds', r.get('seconds', 0)) for r in records)
    with_usage = [r for r in records if r.get('usage') and all(isinstance(u.get(k), int) for u in r['usage'] for k in ('input_tokens', 'cached_input_tokens', 'output_tokens'))]
    uncached = sum(u['input_tokens'] - u['cached_input_tokens'] for r in with_usage for u in r['usage'])
    cached = sum(u['cached_input_tokens'] for r in with_usage for u in r['usage'])
    outputs = sum(u['output_tokens'] for r in with_usage for u in r['usage'])
    return elapsed, uncached, cached, outputs, len(with_usage), sum(bool(r.get('timed_out')) for r in records)


def long_rows():
    historical = load(ROOT / 'results/summary.json')['long']
    raw = load(COHORT / 'results/deep/maintenance_long/long.json')['records']
    correctness_gate = maintenance_report('rattle')['summary']['all_valid']
    rows = []
    for kind in ('invoice', 'access_log', 'telemetry'):
        values = [r for r in raw if r['kind'] == kind]
        supported = [r for r in values if correctness_gate and r.get('valid') and r.get('resource_accounting_supported')]
        rows.append({'language': 'rattle', 'workload': kind, 'eligible': bool(supported),
                     'scheduled': len(values), 'correct': sum(bool(r.get('valid')) for r in values),
                     'resource_n': len(supported),
                     'cpu_seconds_median': statistics.median(r['cpu_seconds'] for r in supported) if supported else None,
                     'peak_rss_mib_median': statistics.median(r['peak_rss_mib'] for r in supported) if supported else None})
    return historical + rows


def number(value, precision=3):
    return '—' if value is None else f'{value:,.{precision}f}'


def render():
    meta = load(COHORT / 'environment.json')
    assurance = load(COHORT / 'assurance/summary.json')
    lines = ['# Rattle evaluation — December 19, 2026', '',
             'The new Rattle lane extends the October 2026 nine-language study with seven authoring turns on the existing task protocol. The dates distinguish the historical and new observations. No language-wide causal comparison or independent replication is claimed.', '',
             f"Rattle: community `{meta['rattle_tag']}` native ARM64 macOS port; Codex `{meta['codex_version']}`; requested model `{meta['model_requested']}` ({meta['reasoning_requested']}); {meta['mac_chip']}, {meta['ram_gib']} GiB RAM, macOS {meta['macos_version']}. The community ARM64 backend does not have complete end-to-end machine-model verification. Historical model and environment records remain in [Methods](METHODS.md).", '',
             '## Authoring and correctness comparison', '',
             '| Language | Cohort | Pilot checks | Final deep responses | Final files | Authoring min¹ | Uncached input kTok² | Cached input kTok² | Output kTok² | Usage receipts | Timeouts |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for lang in LANGUAGES:
        pilots = pilot_reports(lang)
        deep = maintenance_report(lang)
        minutes, uncached, cached, outputs, receipts, timeouts = effort(lang)
        lines.append(f"| {lang} | {'Dec 19' if lang=='rattle' else 'Oct 26–27'} | {sum(p['passed'] for p in pilots)}/{sum(p['planned'] for p in pilots)} | {matches(deep)}/221 | {deep['summary']['valid']}/4 | {minutes/60:.2f} | {uncached/1000:,.1f} | {cached/1000:,.1f} | {outputs/1000:,.1f} | {receipts}/7 | {timeouts} |")
    lines += ['', '¹ Sums of individual authoring-turn elapsed seconds. Overlapping turns, model-service latency and host contention affect these observations. Setup and evaluation are separate. ² Decimal kTok = 1,000 tokens. Uncached input is total reported input minus cached input. Token totals are observed usage receipts; partial totals are labeled by the receipt count.', '',
              '### Rattle authoring receipts', '',
              '| Lane | Stage | Time cap (s) | Elapsed (s) | Turn completed | Uncached input kTok | Output kTok | Failed commands |',
              '|---|---|---:|---:|---|---:|---:|---:|']
    for r in author_records('rattle'):
        usage = r.get('usage', [])
        uncached = sum(u['input_tokens'] - u['cached_input_tokens'] for u in usage) / 1000 if usage else None
        output = sum(u['output_tokens'] for u in usage) / 1000 if usage else None
        lines.append(f"| {r['lane']} | {r['stage']} | {r['cap_seconds']} | {r['elapsed_seconds']:.2f} | {'yes' if r['turn_completed'] else 'no'} | {number(uncached,1)} | {number(output,1)} | {r['failed_commands']} |")
    lines += ['', '### Rattle standard worker stages', '',
              '| Stage | Build seconds | Executable bytes | Validation files | Performance records | Large invoice CPU s | Large log CPU s | Large telemetry CPU s |',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for stage in DEEP_STAGES:
        location = COHORT / 'results/deep' / stage
        build = load(location / 'build.json')
        validation = load(location / 'validate.json')
        perf = load(location / 'perf.json')
        medians = []
        for kind in ('invoice', 'access_log', 'telemetry'):
            samples = [r['cpu_seconds'] for r in perf['records'] if r.get('kind') == kind and r.get('size') == 'large' and r.get('valid') and r.get('resource_accounting_supported') and validation['summary']['all_valid']]
            medians.append(f'{statistics.median(samples):.3f} (n={len(samples)})' if samples else '—')
        lines.append(f"| {stage} | {number(build.get('seconds'),2)} | {build.get('executable_bytes','—')} | {validation['summary']['valid']}/{validation['summary']['planned']} | {perf['summary']['valid']}/{perf['summary']['planned']} | {' | '.join(medians)} |")
    pilot_holdouts = [load(COHORT / 'results' / f'pilot{trial}' / 'extension_holdout/evaluation.json') for trial in (1, 2)]
    pilot_probes = load(COHORT / 'results/pilot_probes/performance.json')
    sorting = load(COHORT / 'results/pilot_probes/sorting.json')
    deep_holdout = load(COHORT / 'results/deep/maintenance_holdout/validate.json')
    lines += ['', f"Additional probes: {sum(r['passed'] for r in pilot_holdouts)}/{sum(r['planned'] for r in pilot_holdouts)} new pilot holdout checks; {sum(r['valid'] for r in pilot_probes)}/{len(pilot_probes)} original larger/prepared workload cases; {sum(r['correct'] for r in sorting)}/{len(sorting)} lexical sorting checks; {matches(deep_holdout)}/12 new deep holdout responses. The publicly released v1 fixtures were available before this cohort, and these new holdouts were generated before candidate-result review and evaluated outside authoring workspaces.", '',
              '## Final long-workload measurements', '',
              'Eligible medians use the original correctness prerequisite and supported process resource accounting. The Rattle row comes from the new cohort. All nine older language records are unchanged. CPU/RSS include process startup and shutdown; these are fixed-workload program measurements.', '',
              '| Language | Workload | Correct runs | Resource samples | Median CPU (s) | Median peak RSS (MiB) |', '|---|---|---:|---:|---:|---:|']
    all_long = long_rows()
    for row in all_long:
        lines.append(f"| {row['language']} | {row['workload']} | {row['correct']}/{row['scheduled']} | {row['resource_n']} | {number(row.get('cpu_seconds_median'))} | {number(row.get('peak_rss_mib_median'),1)} |")
    invoice = [r for r in all_long if r['workload'] == 'invoice' and r.get('cpu_seconds_median') is not None]
    labels = ', '.join(json.dumps(r['language']) for r in invoice)
    values = ', '.join(f'{r["cpu_seconds_median"]:.3f}' for r in invoice)
    if invoice:
        lines += ['', '```mermaid', 'xychart-beta horizontal', '    title "Final invoice CPU: historical and Rattle cohorts"',
                  f'    x-axis [{labels}]', f'    y-axis "CPU seconds" 0 --> {max(1, math.ceil(max(r["cpu_seconds_median"] for r in invoice)))}', f'    bar [{values}]', '```']
    ratios = []
    for kind in ('invoice', 'access_log', 'telemetry'):
        rattle = next(r for r in all_long if r['language'] == 'rattle' and r['workload'] == kind)
        rust = next(r for r in all_long if r['language'] == 'rust' and r['workload'] == kind)
        if rattle.get('cpu_seconds_median') and rust.get('cpu_seconds_median'):
            ratios.append(f"{kind.replace('_',' ')} {rattle['cpu_seconds_median']/rust['cpu_seconds_median']:.1f}×")
    failed_pilot = [(p['trial'],p['phase'],r) for p in pilot_reports('rattle') for r in p['cases'] if not r.get('ok')]
    lines += ['', '## Interpretation', '',
              f"Rattle's observed pilot correctness was {sum(p['passed'] for p in pilot_reports('rattle'))}/316 and final deep validation matched {matches(maintenance_report('rattle'))}/221 responses. Failed pilot observations: {len(failed_pilot)}. For trial 1, the invalid expression `1//2` received a division-by-zero result in both stages; the expected result was a syntax error." if failed_pilot else 'All observed Rattle pilot checks passed.', '']
    if ratios:
        lines += [f"The new Rattle worker used {', '.join(ratios)} the median CPU seconds of the corresponding historical Rust worker. These observations include different authored algorithms, JSON implementations, compiler versions and dates. Rattle's parser was written inside the timed lane; the historical Rust lane used its staged JSON library.", '']
    lines += ['The general-purpose code was built in the research preview’s unproved release mode. The assurance results below evaluate the separately specified authorization policy and proof maintenance.', '',
              '## Rattle-specific assurance supplement', '', assurance['report_markdown'].strip(), '',
              '## Evidence and reproduction', '',
              '- [Dated Rattle cohort](../cohorts/rattle_2026_12_19/) contains the exact task prompts, source snapshots, sanitized authoring receipts, correctness/runtime records, and assurance evidence.',
              '- `python3 scripts/rattle_cohort.py verify` checks the new cohort offline. Original evidence verification remains `python3 scripts/verify.py --full`.',
              '- [Mac Rattle replay instructions](RATTLE_REPRODUCTION.md) provide native compiler setup and candidate replay without model calls.',
              '- The research preview, incomplete libraries, model/date differences and lack of independent replication limit the generality of these observations.', '']
    return '\n'.join(lines)


def verify():
    manifest = load(COHORT / 'manifest.json')
    files = manifest['files']
    actual_paths = {p.relative_to(COHORT).as_posix() for p in COHORT.rglob('*') if p.is_file() and p.name != 'manifest.json'}
    assert actual_paths == {row['path'] for row in files}, 'Unlisted or missing cohort file'
    for row in files:
        p = COHORT / row['path']
        assert hashlib.sha256(p.read_bytes()).hexdigest() == row['sha256'], f'Hash differs: {row["path"]}'
    metrics = author_records('rattle')
    assert len(metrics) == 7
    assert [m['cap_seconds'] for m in metrics] == [480, 240, 480, 240, 720, 360, 240]
    for report, planned in zip(pilot_reports('rattle'), [69, 89, 69, 89]):
        assert report['planned'] == planned
        assert report['executed'] == len(report['cases']) and report['passed'] == sum(r['ok'] for r in report['cases'])
    for stage in DEEP_STAGES:
        d = COHORT / 'results/deep' / stage
        for mode, count in [('validate', 4 if stage == 'maintenance' else 2), ('perf', 33)]:
            report = load(d / f'{mode}.json')
            assert report['summary']['planned'] == count and len(report['records']) == count
            assert report['summary']['valid'] == sum(bool(r.get('valid')) for r in report['records'])
    final = load(COHORT / 'results/deep/maintenance_long/long.json')
    assert len(final['records']) == 6 and final['summary']['planned'] == 6
    assurance = load(COHORT / 'assurance/summary.json')
    assert assurance['total'] == len(assurance['records']) == 14
    assert assurance['passed'] == sum(bool(r['pass']) for r in assurance['records'])
    for r in assurance['records']:
        log = (COHORT / 'assurance/logs' / (r['label'] + '.log')).read_text(encoding='utf-8')
        if r['label'].endswith('_mutation') and r['pass']:
            assert r['exit_code'] == 1 and 'the goal does not follow' in log
        elif '_proof_' in r['label'] and r['pass']:
            assert 'MIR theorem accepted' in log and 'exited 0' in log
    assert (ROOT / 'docs/RATTLE_RESULTS.md').read_text(encoding='utf-8') == render(), 'Derived report differs'
    print(json.dumps({'rattle_cohort': 'PASS', 'files_verified': len(files), 'authoring_turns': 7, 'planned_pilot_checks': 316, 'planned_deep_perf': 99, 'planned_long': 6}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['verify', 'report'])
    a = p.parse_args()
    if a.action == 'report':
        (ROOT / 'docs/RATTLE_RESULTS.md').write_text(render(), encoding='utf-8')
    else:
        verify()


if __name__ == '__main__':
    main()
