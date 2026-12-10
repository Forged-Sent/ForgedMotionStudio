"""Export two versioned unloaded-hand candidates beside the saved athlete."""
import argparse
import json
from pathlib import Path
import re

from animation_recipe import fingerprint, verify_file
from athlete_material import OUTPUT, RECIPE, ROOT, SOURCE, SOURCE_SHA
from hand_capabilities_validate import load, sha
from hand_relaxed import PRESETS, bake_unloaded_hand
from heatsy_gltf import save
from squat_timing import ARM_PATHS, COUNTERBALANCE, source_digest


ATHLETE = OUTPUT / 'athlete.glb'
ATHLETE_SHA = '41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99'
MOTION = SOURCE.parent / ARM_PATHS[COUNTERBALANCE]['motion']
PACKET = ROOT / 'reference-library/exercises/squat/air-squat.md'
LANE = OUTPUT.parent
SOURCE_FILES = ('studio/hand_relaxed.py', 'studio/athlete_wrist_build.py',
                'studio/hand_capabilities_validate.py', 'studio/hand_lab_export.py',
                'studio/heatsy_gltf.py', 'pipeline/qa_glb.py')


def directory(run):
    if not re.fullmatch(r'wrist-[a-z0-9]+(?:-[a-z0-9]+)*', run):
        raise ValueError('Use a new wrist-* athlete run name.')
    out = LANE / run
    if out.resolve() != out or LANE.resolve() != LANE:
        raise ValueError('The wrist study directory must stay in the athlete output lane.')
    return out


def input_records():
    provenance = json.loads((OUTPUT / 'provenance.json').read_bytes())
    if (sha(ATHLETE) != ATHLETE_SHA or provenance['model_sha256'] != ATHLETE_SHA or
            sha(SOURCE) != SOURCE_SHA or provenance['source_sha256'] != SOURCE_SHA or
            provenance['recipe'] != RECIPE or provenance['public_ready'] is not False or
            source_digest(MOTION.read_bytes()) != ARM_PATHS[COUNTERBALANCE]['motion_digest']):
        raise ValueError('Expected the pinned four-second athlete and its normalized Counterbalance source.')
    return {key: fingerprint(path) for key, path in dict(
        athlete=ATHLETE, athlete_provenance=OUTPUT/'provenance.json', rig_clip=SOURCE,
        normalized_motion=MOTION, reference_packet=PACKET).items()}


def build(run):
    inputs = input_records()
    notices = {}
    for name in ('MPFB-LICENSE.md', 'MPFB-ASSETS-CC0.md', 'MPFB-CODE-GPL3.md',
                 'OPENGYM-MIT.txt', 'THREE-LICENSE.txt'):
        original = OUTPUT / 'licenses' / name
        data = original.read_bytes()
        canonical = ROOT / 'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT / 'studio/licenses' / name
        if data != canonical.read_bytes():
            raise ValueError(f'Expected the saved license notice {name}.')
        notices[name] = data
    out = directory(run)
    doc, blob = load(ATHLETE)
    produced = {preset: bake_unloaded_hand(doc, blob, preset) for preset in PRESETS}
    for record in inputs.values():
        verify_file(record, ROOT)
    out.mkdir(exist_ok=False)
    (out / 'licenses').mkdir()
    for name, data in notices.items():
        (out / 'licenses' / name).write_bytes(data)
    attribution = out / 'ATTRIBUTION.md'
    attribution.write_bytes((OUTPUT / 'ATTRIBUTION.md').read_bytes() + (
        '\nThis local derivative changes the unloaded wrist and optional finger rotation tracks. '
        'The normalized synthetic movement, original MPFB mesh and skin, and material maps are inherited. '
        'Human appearance and movement review are pending.\n').encode())
    models = {}
    for preset, (model, data, calibration) in produced.items():
        path = out / (preset + '.glb')
        save(path, model, data)
        models[preset] = dict(asset=fingerprint(path), calibration=calibration)
    record = dict(schema='fms-athlete-unloaded-hand/1', recipe=RECIPE, inputs=inputs, models=models,
                  sources=[fingerprint(ROOT / f) for f in SOURCE_FILES],
                  notices=[fingerprint(out/'licenses'/name) for name in notices] + [fingerprint(attribution)],
                  appearance='pending', movement='pending', human_review='pending', public_ready=False)
    (out / 'build.json').write_text(json.dumps(record, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', help='New output directory name beginning with wrist-')
    args = parser.parse_args()
    print(build(args.run))


if __name__ == '__main__':
    main()
