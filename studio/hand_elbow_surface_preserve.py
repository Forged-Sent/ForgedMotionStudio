"""Record and recheck the protected inputs to the full-surface elbow study."""

import argparse
import hashlib
import json
from pathlib import Path

from hand_capabilities import output_path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'outputs/hand-capabilities'
REVIEWED = f'{BASE}/elbow-calibration-reviewed'
REPEAT = f'{BASE}/elbow-calibration-repeat'
SCRATCH = f'{BASE}/elbow-calibration-overnight'
START = 'work/elbow-full-surface-start.json'
PRIOR_START = 'work/elbow-overnight-start.json'
PRIOR_SEAL = f'{REVIEWED}/preservation.json'
PINS = {
    PRIOR_START: '1184ea53e5e31f879dcbfba5605d1c18ecc179555f2778e754dd75739949e4bc',
    PRIOR_SEAL: 'db504288d9c4cf9032106c5e740014a8dfc488b675d80c52119610645db32eb8',
    'work/elbow-overnight-audit.py': '29382a3f937648a6d9f02ccba5d655db20e52a6092fef7fdd157819d402057b3',
    f'{REVIEWED}/validation.json': '99bce2fa96159d80f737937767c3f26da632b82737c3aee752cb6a72de281cdf',
}
MILESTONE_FILES = (
    'studio/hand_elbow_calibration.py', 'studio/hand_elbow_field.py', 'studio/hand_elbow_weights.py',
    'studio/hand_elbow_static_capture.mjs', 'studio/hand_elbow_calibration_gallery.py',
    'studio/hand_elbow_calibration_verify.py', 'tests/test_hand_elbow_calibration.py',
    'docs/knowledge/handoffs/ELBOW-RECOVERY-OVERNIGHT.md',
    'work/elbow-calibration-blender.log', 'work/elbow-calibration-overnight-tests.log',
)


def path(name):
    file = ROOT / name
    if not file.resolve().is_relative_to(ROOT):
        raise ValueError(f'Path escapes checkout: {name}')
    return file


def digest(name):
    with path(name).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def read(name):
    return json.loads(path(name).read_bytes())


def write(name, document):
    with path(name).open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(document, handle, indent=2)
        handle.write('\n')


def bind(expected, name, value):
    if expected.setdefault(name, value) != value:
        raise ValueError(f'Conflicting expected hashes: {name}')


def bind_calibration(expected):
    validation = read(f'{REVIEWED}/validation.json')
    if validation['repeat_run'] != Path(REPEAT).name:
        raise ValueError('Calibration validation points to a different repeat run')
    bind(expected, PRIOR_SEAL, validation['preservation_sha256'])
    bind(expected, f'{REVIEWED}/manifest.json', validation['manifest_sha256'])
    for name, value in validation['repeat_sha256'].items():
        for run in (REVIEWED, REPEAT):
            bind(expected, f'{run}/{name}', value)
    for name, value in validation['checks_sha256'].items():
        bind(expected, f'{REVIEWED}/{name}', value)
    for run in (REVIEWED, REPEAT):
        report = read(f'{run}/capture/arm-views.json')
        bind(expected, f'{run}/capture/browser.json', report['source_browser_sha256'])
        bind(expected, f'{run}/manifest.json', report['manifest_sha256'])
        bind(expected, f'{run}/parity-samples.json', report['samples_sha256'])
        for shot in report['screenshots']:
            bind(expected, f'{run}/capture/{shot["file"]}', shot['sha256'])


def audit(snapshot):
    expected = snapshot['expected_sha256']
    changed = []
    for name, value in expected.items():
        observed = digest(name) if path(name).is_file() else None
        if observed != value:
            changed.append(dict(path=name, expected_sha256=value, actual_sha256=observed))
    return dict(status='FAIL' if changed else 'PASS', checkpoint=snapshot['checkpoint'],
                unique_files=len(expected), inherited_files=snapshot['inherited_files'],
                archive_counts=snapshot['archive_counts'],
                preexisting_user_edits=len(snapshot['preexisting_user_edits']),
                pins=snapshot['pins'], changed=changed)


def initialize():
    for name, value in PINS.items():
        if digest(name) != value:
            raise ValueError(f'Protected anchor mismatch: {name}')
    previous = read(PRIOR_START)
    seal = read(PRIOR_SEAL)
    expected = dict(previous['expected_sha256'])
    user_edits = previous['preexisting_user_edits']
    if (len(expected) != 24095 or len(user_edits) != 6 or not set(user_edits) <= expected.keys()
            or seal['status'] != 'PASS' or seal['changed'] or seal['unique_files'] != len(expected)
            or seal['start'] != PRIOR_START or seal['start_sha256'] != PINS[PRIOR_START]):
        raise ValueError('Previous preservation seal or user-edit coverage differs')
    for name, value in PINS.items():
        bind(expected, name, value)
    bind_calibration(expected)

    archive_counts = {}
    for run in (REVIEWED, REPEAT, SCRATCH):
        files = sorted(file.relative_to(ROOT).as_posix() for file in path(run).rglob('*') if file.is_file())
        if not files:
            raise ValueError(f'Missing calibration archive: {run}')
        archive_counts[run] = len(files)
        for name in files:
            if name not in expected:
                bind(expected, name, digest(name))
    for name in MILESTONE_FILES:
        bind(expected, name, digest(name))

    result = dict(checkpoint='64c6ec8', inherited_files=len(previous['expected_sha256']),
                  pins=PINS, archive_counts=archive_counts, milestone_files=MILESTONE_FILES,
                  preexisting_user_edits=user_edits, expected_sha256=dict(sorted(expected.items())))
    report = audit(result)
    if report['status'] != 'PASS':
        raise ValueError(json.dumps(report))
    write(START, result)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('start', 'check', 'seal'))
    parser.add_argument('--run', default='elbow-full-surface', help='Output run for a new preservation seal')
    args = parser.parse_args()
    report = initialize() if args.action == 'start' else audit(read(START))
    if args.action == 'seal' and report['status'] == 'PASS':
        filename = (output_path(args.run) / 'preservation.json').relative_to(ROOT).as_posix()
        write(filename, {**report, 'start': START, 'start_sha256': digest(START)})
    print(json.dumps(report, indent=2))
    raise SystemExit(report['status'] != 'PASS')
