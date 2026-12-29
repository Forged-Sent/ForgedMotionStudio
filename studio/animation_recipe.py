"""Bind an exact variation to its local inputs, outputs and review evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'fms-animation-recipe/1'
VERDICTS = ('PASS', 'PARTIAL', 'BLOCKED', 'NOT VERIFIED')
ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')


def fingerprint(path, root=ROOT):
    path = path.resolve()
    relative = path.relative_to(root.resolve()).as_posix()
    return dict(path=relative, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def reference_path(expected):
    if not isinstance(expected, dict) or not isinstance(expected.get('path'), str):
        raise ValueError('Missing file reference')
    relative = PurePosixPath(expected['path'])
    if (relative.is_absolute() or '..' in relative.parts or not relative.parts or
            any(':' in part or '\\' in part for part in relative.parts) or relative.as_posix() != expected['path']):
        raise ValueError(f'Invalid relative file path {expected["path"]}')
    if (set(expected) != {'path', 'sha256'} or not isinstance(expected['sha256'], str) or
            not re.fullmatch(r'[a-f0-9]{64}', expected['sha256'])):
        raise ValueError(f'Invalid file fingerprint: {relative}')
    return relative


def verify_file(expected, root):
    relative = reference_path(expected)
    if fingerprint(root.joinpath(*relative.parts), root) != expected:
        raise ValueError(f'File fingerprint mismatch: {relative}')


def _recipe_bindings(recipe, variation_id):
    """Validate review scope and collect the exact files it binds."""
    if not ID.fullmatch(variation_id) or recipe['schema'] != SCHEMA or recipe['variation_id'] != variation_id:
        raise ValueError('Recipe variation or schema mismatch')
    rig, motion = recipe['rig'], recipe['motion']
    contact, rights, review = (recipe[key] for key in ('equipment_contact', 'source_rights', 'review'))
    outputs = recipe['outputs']
    references = {}
    if rig is not None:
        if not ID.fullmatch(rig['id']):
            raise ValueError('Invalid rig ID')
        references['rig.source'] = rig.get('source')
    if motion is not None:
        seconds = motion['duration_s']
        if (motion['kind'] not in ('synthetic', 'captured') or type(seconds) not in (int, float) or
                not math.isfinite(seconds) or seconds <= 0):
            raise ValueError('Invalid motion kind or duration')
        references['motion.source'] = motion.get('source')
    if any(not ID.fullmatch(name) or type(count) is not int or count < 1
           for name, count in contact['implements'].items()):
        raise ValueError('Invalid equipment identity or count')
    surfaces = contact['surfaces']
    if not isinstance(surfaces, list) or any(not isinstance(name, str) or not name.strip() for name in surfaces):
        raise ValueError('Contact surfaces must be named')
    if contact['status'] not in VERDICTS or rights['status'] not in ('pending', 'documented'):
        raise ValueError('Invalid contact or source-rights status')
    if contact['status'] == 'PASS' and (contact['coverage'] != 'full-cycle' or not surfaces or not contact['evidence']):
        raise ValueError('Contact PASS requires full-cycle evidence')
    if rights['status'] == 'documented':
        if not isinstance(rights['motion_license'], str) or not rights['motion_license'].strip() or not rights['evidence']:
            raise ValueError('Documented rights require a license or grant and its evidence')
        if motion is not None and motion['kind'] == 'captured' and 'performer_consent' not in rights['evidence']:
            raise ValueError('Captured motion requires documented performer consent')
    if (review['engineering'] not in VERDICTS or not review['scope'] or review['movement'] != 'pending' or
            review['appearance'] != 'pending' or review['public_ready'] is not False):
        raise ValueError('Local engineering recipes require pending human review')
    if review['engineering'] == 'PASS':
        missing = [label for label, present in (
            ('rig source', rig is not None),
            ('motion source', motion is not None),
            ('documented source rights', rights['status'] == 'documented'),
            ('full-cycle contact evidence', contact['status'] == 'PASS'),
            ('GLB output', 'glb' in outputs),
            ('engineering review evidence', review['evidence']),
        ) if not present]
        if missing:
            raise ValueError('Engineering PASS requires ' + ', '.join(missing))
    for section, files in (
        ('equipment_contact.evidence', contact['evidence']), ('source_rights.evidence', rights['evidence']),
        ('outputs', outputs), ('review.evidence', review['evidence']),
    ):
        references.update((f'{section}.{key}', value) for key, value in files.items())
    paths = {}
    for field, expected in references.items():
        try:
            name = reference_path(expected).as_posix()
        except ValueError as error:
            raise ValueError(f'{field}: {error}') from error
        if name in paths and paths[name][1] != expected:
            raise ValueError(f'Conflicting file fingerprints: {name}')
        paths.setdefault(name, (field, expected))
    return paths


def recipe_references(recipe, variation_id):
    return {path: expected for path, (_, expected) in _recipe_bindings(recipe, variation_id).items()}


def verify_recipe(recipe, variation_id, root=ROOT):
    """Check a local review manifest against its intended variation and file bytes."""
    for field, expected in _recipe_bindings(recipe, variation_id).values():
        try:
            verify_file(expected, root)
        except FileNotFoundError as error:
            raise ValueError(f'{field}: Missing file: {expected["path"]}') from error


def athlete_benchmark(browser_path, native_path, gltf_path):
    from athlete_material import OUTPUT, RECIPE, SOURCE, SOURCE_SHA
    from squat_timing import ARM_PATHS, COUNTERBALANCE, source_digest

    def read(path):
        return json.loads(path.read_bytes())

    model = fingerprint(OUTPUT / 'athlete.glb')
    source = fingerprint(SOURCE)
    motion_file = SOURCE.parent / ARM_PATHS[COUNTERBALANCE]['motion']
    sole_file = SOURCE.parent / 'sole-motion.json'
    saved, verdict, sole = (read(path) for path in
                            (OUTPUT / 'provenance.json', SOURCE.parent / 'validation.json', sole_file))
    if (source['sha256'] != SOURCE_SHA or saved['source_sha256'] != SOURCE_SHA or
            saved['model_sha256'] != model['sha256'] or saved['recipe'] != RECIPE or
            source_digest(motion_file.read_bytes()) != ARM_PATHS[COUNTERBALANCE]['motion_digest'] or
            verdict['glb_sha256'] != SOURCE_SHA or verdict['technical_pass'] is not True or
            verdict['geometry_sha256'][sole_file.name] != fingerprint(sole_file)['sha256'] or
            sole['status'] != 'PASS' or sole['glb_sha256'] != SOURCE_SHA):
        raise ValueError('Source squat or planted-foot evidence does not match the benchmark')

    browser, native, gltf = (read(path) for path in (browser_path, native_path, gltf_path))
    loop = fingerprint(ROOT / browser['loop']['file'])
    if (browser['status'] != 'PASS' or browser['hashes'] != {'skin': model['sha256'], 'original': SOURCE_SHA} or
            browser['loop']['sha256'] != loop['sha256'] or
            not 0 <= browser['browserParity']['maximum_m'] < 1e-5 or
            native['status'] != 'PASS' or native['glb_sha256'] != model['sha256'] or
            not 0 <= native['maximum_m'] < 1e-5 or gltf['glb_sha256'] != model['sha256'] or
            gltf['issues']['numErrors'] != 0):
        raise ValueError('GLB, browser, loop or native evidence does not match the benchmark')
    for file, expected in browser['viewerSha256'].items():
        verify_file(dict(path=file, sha256=expected), ROOT)

    recipe = dict(
        schema=SCHEMA, variation_id=RECIPE['variation'],
        rig=dict(id='mpfb-default-163', source=source),
        motion=dict(kind='synthetic', source=fingerprint(motion_file), duration_s=RECIPE['duration_s']),
        equipment_contact=dict(implements={}, surfaces=['left sole to floor', 'right sole to floor'],
                               coverage='full-cycle', status='PASS', evidence={'sole_motion': fingerprint(sole_file)}),
        source_rights=dict(status='documented', motion_license='MIT', evidence={
            'attribution': fingerprint(OUTPUT / 'ATTRIBUTION.md'),
            'mpfb_assets': fingerprint(OUTPUT / 'licenses' / 'MPFB-ASSETS-CC0.md'),
            'synthetic_motion': fingerprint(ROOT / 'LICENSE'),
        }),
        outputs=dict(glb=model, loop=loop),
        review=dict(engineering='PASS', scope='Presentation export, playback and inherited sole measurements',
                    movement='pending', appearance='pending', public_ready=False, evidence={
                        'browser': fingerprint(browser_path), 'native': fingerprint(native_path),
                        'gltf': fingerprint(gltf_path), 'source_validation': fingerprint(SOURCE.parent / 'validation.json'),
                    }),
    )
    verify_recipe(recipe, RECIPE['variation'])
    return recipe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    benchmark = sub.add_parser('athlete', help='Emit the reviewed air-squat benchmark recipe on stdout')
    benchmark.add_argument('browser', type=Path)
    benchmark.add_argument('native', type=Path)
    benchmark.add_argument('gltf', type=Path)
    check = sub.add_parser('verify', help='Check local files and review scope for a recipe')
    check.add_argument('recipe', type=Path)
    check.add_argument('--variation', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'athlete':
            print(json.dumps(athlete_benchmark(args.browser, args.native, args.gltf), indent=2))
        else:
            verify_recipe(json.loads(args.recipe.read_bytes()), args.variation)
            print(f'PASS: verified recipe file bindings for {args.variation}')
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f'Recipe not verified. {error}\n')


if __name__ == '__main__':
    main()
