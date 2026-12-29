"""Check the exact inputs for a prospective Carry derivative without building it."""

import argparse
import json

from animation_recipe import ROOT, fingerprint, reference_path, verify_file, verify_recipe
from animation_recipe_archive import digest
from athlete_carry import ATHLETE, EQUIPMENT, PACKET, PINS, SOURCE, SOURCE_CLIP, SOURCE_NOTICE, check_seconds
from athlete_carry_loaded import CONTACTS, GRIP, INPUT_PINS, PARENT, SOURCES, verify_grip
from carry_review import ARCHIVER, ARCHIVER_SHA, GENERATOR, GENERATOR_SHA, PARENT_ARCHIVER_SHA, VARIATION
from hand_grip_study import HANDHOLD
from motion_clips import encoded


SCHEMA = 'fms-carry-preflight/1'
VERIFIER = 'studio/animation_recipe.py'
PARENT_TOOLS = {
    VERIFIER: 'ec5b6ada01f9d1664e6a18dc65620e97ba99b31e3703c7ff97ea0d0877feece3',
    ARCHIVER: PARENT_ARCHIVER_SHA,
}
CURRENT_TOOLS = {
    VERIFIER: 'da93069e4954912a9613b536b572cc2ae14fee89ae5e1bb76a568acd809d23d6',
    ARCHIVER: ARCHIVER_SHA,
    GENERATOR: GENERATOR_SHA,
}
PARENT_MOTION_SHA = '0d6f79234665cd891949c02cf73f2a2a0db7de62918bf19264c8d2467761f530'
INPUTS_SHA256 = 'e3373d7a786b2cf932bd31e9862a8c97fa7b7a277ddf91e244a4fcb2b737cdb6'


def merge(records, rows):
    for row in rows:
        path = reference_path(row).as_posix()
        if path in records and records[path] != row:
            raise ValueError(f'Conflicting Carry input: {path}')
        records[path] = row


def pins(values):
    return [dict(path=path.relative_to(ROOT).as_posix() if not isinstance(path, str) else path,
                 sha256=sha256) for path, sha256 in values.items()]


def checked_inputs():
    records = {}
    motion_path = PARENT/'motion.json'
    merge(records, pins({**INPUT_PINS, **PINS, motion_path: PARENT_MOTION_SHA, **CURRENT_TOOLS}))
    for row in records.values():
        verify_file(row, ROOT)

    recipe = json.loads((PARENT/'recipe.json').read_bytes())
    verify_recipe(recipe, VARIATION)
    motion = json.loads(motion_path.read_bytes())
    geometry = json.loads((PARENT/'geometry.json').read_bytes())
    if (recipe['motion']['source'] != records[motion_path.relative_to(ROOT).as_posix()] or
            geometry['cases']['carry']['gait_pass'] is not True or verify_grip(GRIP.name)['status'] != 'PARTIAL'):
        raise ValueError('Expected the pinned planted stride and partial neutral grip study')

    manifest = json.loads((GRIP/'manifest.json').read_bytes())
    if motion['handhold_revision'] != HANDHOLD or manifest['handhold_revision'] != HANDHOLD:
        raise ValueError('Unexpected Handhold revision')
    inherited = {}
    merge(inherited, motion['inputs'] + manifest['inputs'])
    for row in pins(PARENT_TOOLS):
        if inherited.pop(row['path'], None) != row:
            raise ValueError(f'Unexpected historical Carry tool: {row["path"]}')
    merge(records, inherited.values())
    extra = [PACKET, GRIP/'manifest.json', GRIP/'validation.json', GRIP/'poses.json',
             GRIP/'l-neutral-candidate.glb', GRIP/'r-neutral-candidate.glb',
             *(ROOT/path for path in SOURCES)]
    merge(records, (fingerprint(path) for path in extra))
    for row in records.values():
        verify_file(row, ROOT)
    return [records[path] for path in sorted(records)]


def preflight(version, seconds):
    if version != SCHEMA:
        raise ValueError('Unknown Carry preflight version')
    seconds = check_seconds(seconds)
    inputs = checked_inputs()
    if digest(encoded(inputs)) != INPUTS_SHA256:
        raise ValueError('Carry preflight inputs differ from the registered version')
    by_path = {row['path']: row for row in inputs}
    return dict(schema=SCHEMA, status='PASS', status_scope='input_integrity', variation_id=VARIATION,
                engineering='BLOCKED', human_review='PENDING', public_ready=False,
                equipment={'dumbbell': 2}, duration_s=seconds, grip_seed_contacts=list(CONTACTS),
                source_action=SOURCE_CLIP, source_license='CC0-1.0',
                source=by_path[SOURCE.relative_to(ROOT).as_posix()],
                source_notice=by_path[SOURCE_NOTICE.relative_to(ROOT).as_posix()],
                rig=by_path[ATHLETE.relative_to(ROOT).as_posix()],
                implement=by_path[EQUIPMENT.relative_to(ROOT).as_posix()],
                parent_tools=pins(PARENT_TOOLS), current_tools=pins(CURRENT_TOOLS),
                inputs_sha256=INPUTS_SHA256, inputs=inputs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True)
    parser.add_argument('--duration', required=True, type=float)
    args = parser.parse_args()
    try:
        result = preflight(args.version, args.duration)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(json.dumps(dict(status='BLOCKED', status_scope='input_integrity', reason=str(error))))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
