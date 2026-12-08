"""Compare packet-start bytes with both archived evidence and a later local check."""

import argparse
import json
import subprocess

from hand_elbow_surface_preserve import ROOT, bind, digest, path, read, write

ARCHIVE = 'outputs/hand-capabilities/elbow-full-surface'
VALIDATION = f'{ARCHIVE}/validation.json'
VALIDATION_SHA = '1911be0e50ac94241fe868ebfa2bb1cad1a74cd5b4c9c971379286b333971c99'
PRODUCT = 'studio/review/reviewed-files.json'
LAUNCH = 'work/overnight/runs/20261207-001412'


def files_in(directory):
    return sorted(f.relative_to(ROOT).as_posix() for f in path(directory).rglob('*') if f.is_file())


def measured(names):
    return {name: digest(name) if path(name).is_file() else None for name in sorted(names)}


def differences(expected, actual):
    return {name: dict(expected=value, observed=actual[name]) for name, value in expected.items()
            if value != actual[name]}


def worktree_files():
    rows = subprocess.check_output(['git', 'status', '--porcelain=v1', '-z', '-uall'], cwd=ROOT)
    # A rename has two NUL-separated path records; require an explicit inventory in that case.
    entries = rows.decode('utf-8').rstrip('\0').split('\0') if rows else []
    if any('R' in row[:2] or 'C' in row[:2] for row in entries):
        raise ValueError('Supply --user-files for renamed/copied pre-existing paths')
    return sorted(row[3:] for row in entries)


def capture(user_files):
    if digest(VALIDATION) != VALIDATION_SHA:
        raise ValueError('Full-surface validation fingerprint mismatch')
    validation = read(VALIDATION)
    seal_name = f'{ARCHIVE}/preservation.json'
    seal = read(seal_name)
    if (digest(seal_name) != validation['preservation_sha256'] or seal['status'] != 'PASS'
            or seal['changed'] or digest(seal['start']) != seal['start_sha256']):
        raise ValueError('Full-surface preservation chain mismatch')
    historical = read(seal['start'])['expected_sha256']
    inherited = len(historical)
    if inherited != 24612 or seal['unique_files'] != inherited:
        raise ValueError('Wrong inherited archive')
    for name, value in validation['evidence_sha256'].items():
        bind(historical, f'{ARCHIVE}/{name}', value)
    bind(historical, seal_name, validation['preservation_sha256'])
    bind(historical, seal['start'], seal['start_sha256'])
    bind(historical, VALIDATION, VALIDATION_SHA)
    # Keep the launcher's and product review's expectations separate from old elbow hashes.
    product = read(PRODUCT)
    original_edits = {k: v.lower() for k, v in read(f'{LAUNCH}/preexisting-hashes.json').items()}
    groups = {name: files_in(name) for name in (
        ARCHIVE, f"outputs/hand-capabilities/{validation['repeat_run']}", 'output/playwright/studio-review',
        f'{LAUNCH}/user-backup')}
    groups['packet1_launch'] = sorted(f.relative_to(ROOT).as_posix() for f in path(LAUNCH).glob('*')
                                      if f.is_file() and f.name.startswith(('stage-1', 'preexisting-')))
    groups['prior_work_evidence'] = sorted(f.relative_to(ROOT).as_posix()
                                          for f in path('work').glob('elbow-full-surface*') if f.is_file())
    groups['packet_start_worktree'] = sorted(user_files)
    names = set(historical) | set(product) | set(original_edits)
    for group in groups.values():
        names.update(group)
    baseline = measured(names)
    return dict(checkpoint=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                inherited_files=inherited, groups=groups, start_sha256=baseline,
                start_missing=sorted(name for name, value in baseline.items() if value is None),
                prior_differences=dict(elbow=differences(historical, baseline),
                                       packet1_review=differences(product, baseline),
                                       launcher_user_files=differences(original_edits, baseline)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=['start', 'check', 'seal'])
    cli.add_argument('--tag', default='packet2', help='Unique filename suffix inside work/')
    cli.add_argument('--user-files', help='Packet-start JSON list of pre-existing worktree paths')
    cli.add_argument('--start-sha256', help='Verify the originally recorded snapshot fingerprint')
    args = cli.parse_args()
    if not args.tag.isascii() or not all(c.isalnum() or c in '-_' for c in args.tag) or not args.tag:
        cli.error('tag must contain only letters, digits, dashes or underscores')
    prefix = f'work/elbow-held-audit-{args.tag}'
    snapshot = f'{prefix}-start.json'
    if args.action == 'start':
        if path(snapshot).exists():
            raise FileExistsError(snapshot)
        baseline = capture(read(args.user_files) if args.user_files else worktree_files())
        write(snapshot, baseline)
        changes = {}
    else:
        if args.start_sha256 and digest(snapshot) != args.start_sha256:
            raise ValueError('Packet-start snapshot fingerprint mismatch')
        baseline = read(snapshot)
        changes = differences(baseline['start_sha256'], measured(baseline['start_sha256']))
    result = dict(snapshot=snapshot, start_sha256=digest(snapshot), unique_files=len(baseline['start_sha256']),
                  inherited_files=baseline['inherited_files'], checkpoint=baseline['checkpoint'],
                  group_counts={name: len(files) for name, files in baseline['groups'].items()},
                  missing_at_start=baseline['start_missing'], prior_differences=baseline['prior_differences'],
                  changed_during_packet=changes,
                  historical_integrity='FAIL' if any(baseline['prior_differences'].values()) else 'PASS',
                  packet_preservation='FAIL' if changes or baseline['start_missing'] else
                  ('PENDING' if args.action == 'start' else 'PASS'))
    if args.action == 'seal':
        write(f'{prefix}-seal.json', result)
    print(json.dumps(result, indent=2))
    return int('FAIL' in (result['historical_integrity'], result['packet_preservation']))


if __name__ == '__main__':
    raise SystemExit(main())
