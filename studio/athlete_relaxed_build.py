"""Author a versioned relaxed MPFB athlete from the retained neutral-wrist clip."""
import argparse
import json
from pathlib import Path

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_hand_surface import NOTICES, PARENT, PARENT_SHA256
from athlete_wrist_build import ATHLETE, directory, input_records
from hand_capabilities_validate import load, sha
from hand_skin_basis import json_file
from hand_thumb_relaxation import bake_relaxed_thumbs
from heatsy_gltf import save


SCHEMA = 'fms-athlete-relaxed-hands/1'
PARENT_REPORT = PARENT.with_name('geometry-review.json')
PARENT_REPORT_SHA256 = '5e09ae221897b93aa4befcb0b5100dd322241c1a0ce8c10c081f86d3bf4e5dac'
CASES = {'rotation-only': False, 'relaxed': True}
SOURCES = (
    'athlete_relaxed_build.py', 'athlete_relaxed_validate.py', 'hand_thumb_relaxation.py',
    'hand_skin_support.py', 'hand_grip_rig.py', 'hand_relaxed.py',
    'hand_capabilities_validate.py', 'hand_cycle_validate.py', 'athlete_elbow_blend.py',
    'hand_collision_candidates.py', 'hand_elbow_diagnostics.py', 'squat_pelvis_consumers.py',
)


def records():
    inputs = input_records()
    inputs.update(neutral_clip=fingerprint(PARENT), neutral_geometry=fingerprint(PARENT_REPORT))
    report = json.loads(PARENT_REPORT.read_bytes())
    if (inputs['neutral_clip']['sha256'] != PARENT_SHA256
            or inputs['neutral_geometry']['sha256'] != PARENT_REPORT_SHA256
            or report['asset'] != inputs['neutral_clip'] or report['status'] != 'PASS'
            or not all(report['checks'].values()) or report['public_ready'] is not False):
        raise ValueError('Expected the exact qualified neutral-wrist control and its geometry receipt')
    return inputs


def build(run):
    inputs = records()
    source = load(PARENT)
    cases = {case: bake_relaxed_thumbs(*source, support_web=with_support)
             for case, with_support in CASES.items()}
    notices = {}
    for name in NOTICES:
        saved = ATHLETE.parent/'licenses'/name
        canonical = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        if saved.read_bytes() != canonical.read_bytes():
            raise ValueError(f'Changed athlete notice {name}')
        notices[name] = saved.read_bytes()
    out = directory(run)
    out.mkdir(exist_ok=False)
    (out/'licenses').mkdir()
    for name, data in notices.items():
        (out/'licenses'/name).write_bytes(data)
    attribution = out/'ATTRIBUTION.md'
    attribution.write_bytes((PARENT.parent/'ATTRIBUTION.md').read_bytes() + (
        '\nRelaxed unloaded thumbs use mirror-calibrated CMC adduction. '
        'The relaxed variant smooths the existing four-slot thumb web weights. '
        'Movement and appearance await human review.\n').encode())
    models = {}
    for case, (document, blob, calibration) in cases.items():
        target = out/(case+'.glb')
        save(target, document, blob)
        models[case] = dict(asset=fingerprint(target), calibration=calibration)
    json_file(out/'build.json', dict(schema=SCHEMA, inputs=inputs, models=models,
        sources=[fingerprint(ROOT/'studio'/name) for name in SOURCES] + [fingerprint(ROOT/'pipeline/qa_glb.py')],
        notices=[fingerprint(out/'licenses'/name) for name in NOTICES] + [fingerprint(attribution)],
        appearance='pending', movement='pending', human_review='pending', public_ready=False))
    return out


def verify_build(out):
    manifest = json.loads((out/'build.json').read_bytes())
    if (manifest['schema'] != SCHEMA or manifest['inputs'] != records()
            or manifest['appearance'] != 'pending' or manifest['movement'] != 'pending'
            or manifest['human_review'] != 'pending' or manifest['public_ready'] is not False
            or set(manifest['models']) != set(CASES)):
        raise ValueError('Unverified athlete build inputs or review scope')
    for case, row in manifest['models'].items():
        if row['asset'] != fingerprint(out/(case+'.glb')):
            raise ValueError(f'Changed {case} GLB')
    for field, expected in (
            ('sources', [ROOT/'studio'/name for name in SOURCES] + [ROOT/'pipeline/qa_glb.py']),
            ('notices', [out/'licenses'/name for name in NOTICES] + [out/'ATTRIBUTION.md'])):
        if manifest[field] != [fingerprint(path) for path in expected]:
            raise ValueError(f'Missing or changed athlete {field}')
        for entry in manifest[field]:
            verify_file(entry, ROOT)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', help='Fresh wrist-* output directory')
    print(build(parser.parse_args().run))
