"""List diagnostic profiles, prepare family receipts, and screen source nominations."""

import argparse
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from add_exercise_batch import FAMILY_BATCH, prepare_batch
from exercise_family_recipe import SCHEMA as FAMILY_SCHEMA, blocked_quality
from fns_crosswalk import BODYWEIGHT, CANDIDATES, candidate, profiles
from squat_portable import digest, encoded, fields, json_record, require


REPORT_LIMIT = 64 * 1024


def retry_rows(path, sha256, run, receipt_run, keys):
    """Read a pinned receipt batch report as a retry selection."""
    require(re.fullmatch('[a-f0-9]{64}', sha256), 'Expected a lowercase report SHA-256')
    with path.open('rb') as stream:
        raw = stream.read(REPORT_LIMIT + 1)
    require(len(raw) <= REPORT_LIMIT and digest(raw) == sha256, 'Retry report size or SHA-256 differs')
    report = json_record(raw)
    fields(report, schema=FAMILY_BATCH, run=run, receipt_run=receipt_run, engineering='BLOCKED',
           status_scope='receipt_integrity', validated_export=False, public_ready=False)
    rows = report.get('rows')
    require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows)
            and [row.get('variation_id') for row in rows] == keys, 'Retry report selection or order differs')
    require(all(row.get('status') in ('prepared', 'reused', 'error') for row in rows),
            'Unexpected retry row status')
    counts = row_counts(rows)
    fields(report, status=batch_status(len(rows), counts['error']),
           counts=dict(selected=len(rows), **counts))
    return rows


def row_counts(rows):
    return {status: sum(row['status'] == status for row in rows)
            for status in ('prepared', 'reused', 'error')}


def batch_status(total, errors):
    return 'FAIL' if errors == total else 'PARTIAL' if errors else 'PASS'


def check_receipt(key, path, relative, recipe, *, previous=None):
    """Validate current inputs and compare any existing receipt without writing it."""
    phase = 'source'
    try:
        record = recipe(key)
        quality = blocked_quality(record.get('contract', {}).get('policy'))
        fields(record, schema=FAMILY_SCHEMA, variation_id=key, quality=quality,
               public_ready=False, validated_export=False)
        phase = 'receipt'
        expected = encoded(record) + b'\n'
        row = dict(variation_id=key, status='reused', receipt=relative, recipe_sha256=digest(expected),
                   normalized_sha256=record['normalized_sha256'], quality=quality)
        require(path.resolve() == path, 'Unexpected recipe path')
        if previous is not None:
            fields(previous, **dict(row, status=previous['status']))
        try:
            with path.open('rb') as stream:
                require(stream.read(len(expected) + 1) == expected,
                        'Existing receipt differs from current inputs. Use a fresh run ID.')
        except FileNotFoundError:
            require(previous is None, 'Previously successful receipt is missing. Use a fresh run ID.')
            row['status'] = 'would_prepare'
        return row
    except (OSError, ImportError, ValueError) as error:
        return dict(variation_id=key, status='error', phase=phase, error=str(error))


def load_intake():
    import add_exercise

    return add_exercise


def choices(intake):
    """Describe the registered choices without opening or normalizing the source."""
    registered = profiles()
    rows = []
    for key, profile in sorted(intake.PROFILES.items()):
        fns = [candidate(movement, setup) for (movement, setup), row in CANDIDATES.items()
               if row[0] == key and setup == BODYWEIGHT]
        require(len(fns) == 1, 'Expected one exact FNS Bodyweight Only candidate')
        rows.append(dict(variation_id=key, clip=profile.clip, asset=profile.asset, family=profile.family,
                         source=dict(path=profile.pack.path.relative_to(intake.ROOT).as_posix(),
                                     sha256=profile.pack.sha256, license=intake.LICENSE),
                         contact=profile.contact, grip=profile.grip, equipment=[], fns=fns[0],
                         generation_state='diagnostic', blocker=registered[key]['blocker']))
    return dict(schema='fms-exercise-factory-choices/1', source_status='unchecked', choices=rows,
                validated_export=False, public_ready=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='show exact registered diagnostic choices')
    batch = commands.add_parser('prepare-batch', help='prepare or verify existing factory29 family receipts',
                                allow_abbrev=False)
    batch.add_argument('run')
    batch.add_argument('variations', nargs='+', metavar='EXACT_VARIATION')
    batch.add_argument('--dry-run', action='store_true', help='validate current inputs without writing receipts')
    batch.add_argument('--retry-report', type=Path, help='retry failed rows from a previous same-run JSON report')
    batch.add_argument('--retry-sha256', help='independently recorded SHA-256 of the retry report')
    screen = commands.add_parser('screen-source', help='check source compatibility without building',
                                 allow_abbrev=False)
    screen.add_argument('variation', choices=('plank',))
    screen.add_argument('action', help='exact case-sensitive action name in a pinned pack')
    args = parser.parse_args(argv)
    if args.command == 'screen-source':
        from exercise_source_compatibility import diagnose

        try:
            report = diagnose(args.variation, args.action, 'reference-library/exercises/plank/plank.md',
                              ('forearm.L', 'forearm.R', 'toe.L', 'toe.R'))
        except (OSError, ValueError) as error:
            print(f'BLOCKED source or rig integrity: {error}', file=sys.stderr)
            return 1
        print(encoded(report).decode())
        return 2

    intake = load_intake()
    if args.command == 'list':
        print(encoded(choices(intake)).decode())
        return 0

    def progress(message):
        print(message, file=sys.stderr, flush=True)

    try:
        intake.directory(args.run)
        keys = args.variations
        require(len(keys) == len(set(keys)) and all(key in intake.PROFILES for key in keys),
                'Choose distinct exact motion profile IDs')
        require(bool(args.retry_report) == bool(args.retry_sha256), 'Supply both retry report and SHA-256')
        require(not (args.dry_run and args.retry_report), 'Choose either dry run or retry')
        receipt_run = f'factory29-{args.run}'
        scratch = intake.ROOT / 'outputs' / receipt_run
        require(scratch.resolve() == scratch, 'Unexpected factory29 receipt scope')
        report = dict(schema=FAMILY_BATCH, run=args.run, status_scope='receipt_integrity',
                      engineering='BLOCKED', validated_export=False, public_ready=False)
        if args.dry_run:
            require(scratch.parent.resolve() == scratch.parent, 'Unexpected outputs directory')
            scratch.parent.mkdir(exist_ok=True)
            with TemporaryDirectory(prefix='factory29-dry-', dir=scratch.parent) as temporary:
                report['rows'] = checked_rows(intake, receipt_run, keys, Path(temporary), progress)
            report.update(schema='fms-exercise-factory-dry-run/1', status_scope='receipt_preflight')
        else:
            previous = (retry_rows(args.retry_report, args.retry_sha256, args.run, receipt_run, keys)
                        if args.retry_report else None)
            pending = keys if previous is None else [row['variation_id'] for row in previous
                                                      if row['status'] == 'error']
            rows = {}
            if previous is not None:
                completed = {row['variation_id']: row for row in previous if row['status'] != 'error'}
                progress(f'Retry | failed rows: {len(pending)}, receipts to revalidate: {len(completed)}')
                rows.update((row['variation_id'], row) for row in
                            checked_rows(intake, receipt_run, list(completed), scratch, progress,
                                         previous=completed))
            if pending:
                result = prepare_batch(args.run, pending, profiles=intake.PROFILES,
                                       folder=lambda run, key: intake.family_folder(run, key, scope='factory29'),
                                       recipe=lambda key: intake.family_recipe(key, scratch_root=scratch),
                                       receipt_run=receipt_run, progress=progress)
                rows.update((row['variation_id'], row) for row in result['rows'])
            report['rows'] = [rows[key] for key in keys]
    except (OSError, ValueError) as error:
        parser.error(str(error))
    counts = row_counts(report['rows'])
    if args.dry_run:
        counts['would_prepare'] = sum(row['status'] == 'would_prepare' for row in report['rows'])
    status = batch_status(len(keys), counts['error'])
    report.update(status=status, receipt_run=receipt_run, counts=dict(selected=len(keys), **counts))
    scope = 'receipt preflight' if args.dry_run else 'receipt integrity'
    summary = ', '.join(f"{count} {label.replace('_', ' ')}" for label, count in counts.items())
    progress(f'{status} {scope} | {len(keys)} selected, {summary}')
    print(encoded(report).decode())
    return 0 if report['status'] == 'PASS' else 1


def checked_rows(intake, receipt_run, keys, scratch, progress, *, previous=None):
    rows = []
    for index, key in enumerate(keys, 1):
        label = f'[{index}/{len(keys)}] {key}'
        progress(f'{label}: checking source, rights and receipt')
        path = intake.ROOT / 'outputs' / receipt_run / key / 'add-exercise.json'
        row = check_receipt(key, path, f'{receipt_run}/{key}/add-exercise.json',
                            lambda key: intake.family_recipe(key, scratch_root=scratch),
                            previous=previous[key] if previous is not None else None)
        rows.append(row)
        progress(f"{label}: {row['status']}" + (f" ({row['error']})" if 'error' in row else ''))
    return rows


if __name__ == '__main__':
    sys.exit(main())
