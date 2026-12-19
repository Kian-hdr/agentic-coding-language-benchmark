#!/usr/bin/env python3
"""Build and replay a published Rattle candidate on the qualified Mac port."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib import measurement, pilot_oracle
from scripts.datasets import long_files, unpack

COHORT = ROOT / 'cohorts/rattle_2026_12_19'
WORK = ROOT / '.work/rattle'


def build(phase, stage, trial):
    if sys.platform != 'darwin' or platform.machine() != 'arm64':
        raise RuntimeError('The tested adapter requires Apple Silicon macOS.')
    port = os.environ.get('RATTLE_PORT_ROOT')
    if not port or not (Path(port) / 'build/rattle').is_file():
        raise RuntimeError('Set RATTLE_PORT_ROOT to the qualified community port checkout.')
    revision = subprocess.check_output(['git', '-C', port, 'rev-parse', 'HEAD'], text=True).strip()
    if revision != '6256fe28c2f308285c2bfe4492859ff621335b7e':
        raise RuntimeError('Port revision differs from the recorded cohort.')
    for rel, expected in [
        ('build/rattle', '8c05ba448bcb902540eef55b4d24e0a14a281478deb3c3f6c40e1cc0cb0ebebb'),
        ('build/libantt_facade.dylib', '6cb1bdf3f3be88c7c9ae2adb16c582df4b65dbbc1b25bda87eb5c8999c32101e'),
    ]:
        if hashlib.sha256((Path(port) / rel).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f'Port executable or library hash differs: {rel}')
    lane = 'deep' if phase == 'deep' else f'pilot{trial}'
    stage_name = f'initial_{phase}' if stage == 'initial' else stage
    source = COHORT / 'authoring' / lane / stage_name / 'source'
    target = WORK / lane / stage_name
    if not source.is_dir():
        raise RuntimeError('Missing snapshot; consult the candidate outcome.')
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target, dirs_exist_ok=True)
    env = os.environ.copy()
    env['RATTLE_PORT_ROOT'] = str(Path(port).resolve())
    command = ['./build.sh'] if phase == 'deep' else ['./rattle-build', 'main.rt', 'program', 'release']
    start = time.monotonic()
    subprocess.run(command, cwd=target, env=env, check=True)
    print(json.dumps({'classification': 'new replay', 'lane': lane, 'stage': stage_name, 'build_seconds': time.monotonic() - start, 'workdir': str(target)}))
    return target


def pilot_test(target, stage):
    cases = pilot_oracle.cases(stage == 'extension')
    result_dir = target / 'replay'
    result_dir.mkdir(exist_ok=True)
    passed = 0
    for i, (_, request, expected) in enumerate(cases):
        request_path = result_dir / f'{i:03d}.json'
        request_path.write_text(json.dumps(request), encoding='utf-8')
        try:
            proc = subprocess.run([str(target / 'run.sh'), str(request_path)], cwd=target, text=True, capture_output=True, timeout=8)
            if proc.returncode == 0 and measurement.strict_equal(measurement.parse_json(proc.stdout), expected):
                passed += 1
        except (ValueError, OSError, subprocess.TimeoutExpired):
            pass
    print(json.dumps({'classification': 'new replay', 'passed': passed, 'planned': len(cases)}))
    return passed == len(cases)


def deep_test(target, stage, perf, long):
    data = unpack(ROOT / '.work/data')
    rows = [r for r in json.loads((ROOT / 'data/index.json').read_text()) if stage in r['stages']]
    if long:
        long_files(data)
        rows = [{**r, 'input': 'long_run/' + r['name'] + '.jsonl', 'expected': 'long_run/' + r['name'] + '.expected.jsonl'} for r in json.loads((ROOT / 'data/long_manifest.json').read_text())]
        schedule = [('rattle', r, rep) for rep in range(2) for r in rows]
        measurement.TIMEOUT_SECONDS = 120
    else:
        schedule, _ = measurement.dataset_schedule(rows, ['rattle'], 'perf' if perf else 'validate', stage)
        measurement.TIMEOUT_SECONDS = 30
    result_dir = target / 'replay'
    result_dir.mkdir(exist_ok=True)
    records = []
    for i, (_, row, rep) in enumerate(schedule):
        source = data / row['input']
        expected = data / row.get('expected_maintenance', row['expected']) if stage == 'maintenance' else data / row['expected']
        output = result_dir / f'{i:03d}.jsonl'
        output.unlink(missing_ok=True)
        measurement.warm_file(source)
        record = measurement.run_worker(target / 'worker.sh', source, output, result_dir / f'{i:03d}.stdout.log', result_dir / f'{i:03d}.stderr.log')
        record.update(measurement.compare_output(output, expected, row['requests']))
        record.update(dataset=row['name'], repetition=rep, valid=record.get('exit_code') == 0 and not record.get('timed_out') and bool(record.get('correct')) and not record.get('remaining_process_group_members'))
        records.append(record)
    report = {'classification': 'new replay', 'records': records, 'passed': sum(r['valid'] for r in records), 'planned': len(schedule)}
    (result_dir / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'records'}))
    return report['passed'] == report['planned']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['build', 'validate', 'perf'])
    p.add_argument('--phase', choices=['pilot', 'deep'], default='deep')
    p.add_argument('--stage', choices=['initial', 'extension', 'optimized', 'maintenance'], default='maintenance')
    p.add_argument('--trial', type=int, choices=[1, 2], default=1)
    p.add_argument('--long', action='store_true')
    a = p.parse_args()
    if a.phase == 'pilot' and (a.stage not in ['initial', 'extension'] or a.action == 'perf' or a.long):
        p.error('Pilot supports build/validate, initial/extension only.')
    if a.phase == 'deep' and (a.stage == 'extension' or (a.long and a.stage != 'maintenance')):
        p.error('Deep supports initial/optimized/maintenance; long is maintenance only.')
    target = build(a.phase, a.stage, a.trial)
    if a.action != 'build':
        ok = pilot_test(target, a.stage) if a.phase == 'pilot' else deep_test(target, a.stage, a.action == 'perf', a.long)
        raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
