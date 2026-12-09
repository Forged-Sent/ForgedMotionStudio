"""Measure the flexion-bisector study using the original collision and dense shape gates."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from hand_capabilities_validate import Clip, body, load, sha
from squat_knee_bisector import export
from squat_knee_support import ABDOMEN, ABDOMEN_SHA, source
from squat_pelvis_audit import PARENT, PARENT_SHA, ROOT, check_skin
from squat_residual_audit import audit
from squat_residual_shape import measure
from squat_residuals import CONTROL, CONTROL_SHA


def audit_run(run, stage):
    source()
    model = run / ABDOMEN.name
    receipt = json.loads((run / 'provenance.json').read_bytes())
    if receipt['glb_sha256'] != sha(model) or receipt['parent_sha256'] != ABDOMEN_SHA:
        raise ValueError('Wrong candidate or parent fingerprint')
    with tempfile.TemporaryDirectory(prefix='bisector-', dir=ROOT / 'work') as temp:
        # Add the identical two *unused* leaf bones to each pinned control.
        # This permits the strict same-rig gates to run without skipping a
        # single ancestor, track, inverse bind, corner, or welded skin check.
        controls = {}
        for path, digest in ((PARENT, PARENT_SHA), (CONTROL, CONTROL_SHA), (ABDOMEN, ABDOMEN_SHA)):
            if sha(path) != digest:
                raise ValueError('Changed control: ' + str(path))
            aligned = Path(temp) / (digest + '.glb')
            export(path, aligned, 0.)
            check_unused_drivers(path, aligned)
            controls[path] = aligned

        def read_skin(before, after):
            return check_skin(controls[before], controls.get(after, after))

        if stage == 'crossings':
            return 0 if audit(model, run / 'crossings', abdominal_control=True, skin_reader=read_skin) else 2
        return measure(model, receipt['glb_sha256'], run / 'shape.json', skin_reader=read_skin)


def check_unused_drivers(path, aligned):
    before_doc, before_bin = load(path)
    after_doc, after_bin = load(aligned)
    before, after = body(before_doc, before_bin), body(after_doc, after_bin)
    count = len(before['joints'])
    if after['joints'][:count] != before['joints'] or len(after['joints']) != count + 2:
        raise ValueError('Unexpected extension of the skin palette')
    np.testing.assert_array_equal(before['ibm'], after['ibm'][:count])
    np.testing.assert_array_equal(before['tri'], after['tri'])
    for key in before['attributes']:
        np.testing.assert_array_equal(before['attributes'][key], after['attributes'][key])
    if after_bin[:len(before_bin)] != before_bin:
        raise ValueError('An original accessor changed in the rig-aligned control')
    for i, original in enumerate(before_doc['nodes']):
        current = dict(after_doc['nodes'][i])
        if 'children' in current:
            current['children'] = [index for index in current['children'] if index < len(before_doc['nodes'])]
        if original != current:
            raise ValueError('Changed original node on aligned control')
    original_clip, aligned_clip = Clip(before_doc, before_bin), Clip(after_doc, after_bin)
    if any(original_clip.tracks[i] != aligned_clip.tracks[i] for i in original_clip.tracks):
        raise ValueError('Changed original animation on aligned control')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('stage', choices=('crossings', 'shape'))
    args = parser.parse_args()
    raise SystemExit(audit_run(args.run.resolve(), args.stage))
