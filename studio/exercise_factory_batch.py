"""List diagnostic profiles, prepare family receipts, and screen source nominations."""

import argparse
import sys

from add_exercise_batch import prepare_batch
from fns_crosswalk import BODYWEIGHT, CANDIDATES, candidate, profiles
from squat_portable import encoded, require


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
        receipt_run = f'factory29-{args.run}'
        scratch = intake.ROOT / 'outputs' / receipt_run
        require(scratch.resolve() == scratch, 'Unexpected factory29 receipt scope')
        report = prepare_batch(args.run, args.variations, profiles=intake.PROFILES,
                               folder=lambda run, key: intake.family_folder(run, key, scope='factory29'),
                               recipe=lambda key: intake.family_recipe(key, scratch_root=scratch),
                               receipt_run=receipt_run, progress=progress)
    except ValueError as error:
        parser.error(str(error))
    counts = {status: sum(row['status'] == status for row in report['rows'])
              for status in ('prepared', 'reused', 'error')}
    report.update(receipt_run=receipt_run, counts=dict(selected=len(args.variations), **counts))
    progress(f"{report['status']} receipt integrity | {len(args.variations)} selected, "
             f"{counts['prepared']} prepared, {counts['reused']} reused, {counts['error']} errors")
    print(encoded(report).decode())
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
