"""Export distal wrist skin support on the retained relaxed athlete."""

import argparse
import json
from pathlib import Path

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_hand_surface import NOTICES, PARENT
from athlete_wrist_build import LANE, directory, input_records
from hand_capabilities_validate import load
from hand_skin_basis import json_file
from hand_wrist_support import bake_wrist_support
from heatsy_gltf import save


SCHEMA = 'fms-athlete-wrist-support/1'
CONTROL = LANE/'wrist-relaxed-cycle006'/'relaxed.glb'
CONTROL_REVIEW = CONTROL.with_name('review.json')
CONTROL_REVIEW_SHA = 'f409f5be8fdd35f20075bdd40bc08335818c4e0d98f0fa1ba04ee8f71942ccbe'
TARGET = 'wrist-supported.glb'
SOURCES = (
    'studio/hand_wrist_support.py', 'studio/athlete_wrist_support_build.py',
    'studio/athlete_wrist_support_validate.py', 'studio/hand_grip_rig.py',
    'studio/hand_skin_support.py', 'studio/hand_thumb_relaxation.py',
    'studio/athlete_elbow_blend.py', 'studio/hand_capabilities_validate.py',
    'studio/hand_cycle_validate.py', 'studio/hand_collision_candidates.py',
    'studio/squat_arm_clearance.py', 'studio/heatsy_gltf.py', 'pipeline/qa_glb.py',
)


def records():
    refs = input_records()
    refs.update(control=fingerprint(CONTROL), neutral=fingerprint(PARENT), review=fingerprint(CONTROL_REVIEW))
    if refs['review']['sha256'] != CONTROL_REVIEW_SHA:
        raise ValueError('Expected the exact Cycle 006 review of the relaxed MPFB clip')
    review = json.loads(CONTROL_REVIEW.read_bytes())
    if (review['model'] != refs['control'] or review['engineering'] != 'PASS'
            or review['human_review'] != 'pending' or review['public_ready'] is not False
            or refs['neutral'] not in review['references']):
        raise ValueError('Relaxed wrist, rig and review evidence refer to different clips')
    for ref in review['references']:
        verify_file(ref, ROOT)
    return refs


def notice_bytes():
    notices = {}
    for name in NOTICES:
        content = (CONTROL.parent/'licenses'/name).read_bytes()
        canonical = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        if content != canonical.read_bytes():
            raise ValueError(f'Changed MPFB athlete notice {name}')
        notices[name] = content
    return notices


def build(run):
    inputs, notices = records(), notice_bytes()
    doc, binary, calibration = bake_wrist_support(*load(CONTROL))
    out = directory(run)
    out.mkdir(exist_ok=False)
    (out/'licenses').mkdir()
    for name, content in notices.items():
        (out/'licenses'/name).write_bytes(content)
    attribution = out/'ATTRIBUTION.md'
    attribution.write_bytes((CONTROL.parent/'ATTRIBUTION.md').read_bytes() +
        b'\nThis unloaded variant transfers weights within the existing distal forearm blend. '
        b'Appearance and movement await human review.\n')
    revisions = [fingerprint(ROOT/path) for path in SOURCES]
    target = out/TARGET
    save(target, doc, binary)
    json_file(out/'build.json', dict(schema=SCHEMA, inputs=inputs, asset=fingerprint(target),
        sources=revisions, calibration=calibration,
        notices=[fingerprint(out/'licenses'/name) for name in NOTICES] + [fingerprint(attribution)],
        appearance='pending', movement='pending', human_review='pending', public_ready=False))
    return out


def verify_build(out):
    record = json.loads((out/'build.json').read_bytes())
    if (record['schema'] != SCHEMA or record['inputs'] != records() or record['asset'] != fingerprint(out/TARGET)
            or record['appearance'] != 'pending' or record['movement'] != 'pending'
            or record['human_review'] != 'pending' or record['public_ready'] is not False
            or record['sources'] != [fingerprint(ROOT/path) for path in SOURCES]):
        raise ValueError('Unverified wrist support build, revisions or review scope')
    expected = [fingerprint(out/'licenses'/name) for name in NOTICES] + [fingerprint(out/'ATTRIBUTION.md')]
    if (record['notices'] != expected or any((out/'licenses'/name).read_bytes() != data
                                             for name, data in notice_bytes().items())):
        raise ValueError('Missing or changed wrist support notices')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', help='Fresh wrist-* output directory')
    print(build(parser.parse_args().run))
