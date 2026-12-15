"""Build frozen MPFB fold fields and export independent unloaded pose studies."""

import argparse
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import shutil

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_hand_surface import NOTICES, PARENT, PARENT_SHA256, hand_time
from athlete_wrist_build import ATHLETE, directory, input_records
from hand_capabilities_validate import Clip, body, sha
from hand_cycle import append_tracks
from hand_fold_basis import FoldBasis, append_correctives, fit_field, write_basis
from hand_grip_rig import HandRig
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_oriented_skin import OrientedPatch
from hand_skin_basis import json_file, with_weights
from hand_skin_support import COORDINATES, HandSkinSupport, rotations
from hand_thumb_relaxation import thumb_adduction_axis, thumb_web_weights
from heatsy_gltf import load, save


SCHEMA = 'fms-athlete-fold-study/1'
ARCHIVED = PARENT.parent.parent/'wrist-thumb-holdout-cycle006'
WEB_GRID = ((0., 8., 12., 14., 16., 18., 19.), (0., 3., 6., 9.), (0., 8.), (0., 12.))
WEB_POSE_FILES = {
    'control.glb': '8567a23c567b5decbf7cdf66801f4aac4b1aa83be363ec18ac6a7efcfbcece54',
    'supported.glb': '674531efd4bce20a13cf775b40c8f31a3551302c52f9269dc78a3a41a4c214ea',
    'angles.json': '7e3dc38ddc081def6aec9b71b74447985a11675005a5f9f73b864fe1c2fcc1c3',
}
SOURCES = ('athlete_fold_study.py', 'hand_oriented_skin.py', 'hand_fold_basis.py',
           'hand_skin_basis.py', 'hand_skin_support.py', 'hand_thumb_relaxation.py',
           'hand_reusable.py', 'hand_reusable_export.py', 'hand_grip_rig.py',
           'hand_capabilities_validate.py', 'hand_lab_validate.py', 'hand_cycle.py', 'heatsy_gltf.py')


def pinned(path, expected):
    ref = fingerprint(path)
    if ref['sha256'] != expected:
        raise ValueError(f'Unexpected saved input {ref["path"]}')
    return ref


def inputs():
    notices = {}
    for name in NOTICES:
        original = ATHLETE.parent/'licenses'/name
        canonical = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        if original.read_bytes() != canonical.read_bytes():
            raise ValueError(f'Changed athlete notice {name}')
        notices[name] = original
    refs = [pinned(PARENT, PARENT_SHA256), *input_records().values()]
    refs.extend(fingerprint(ROOT/'studio'/name) for name in SOURCES)
    refs.extend(fingerprint(path) for path in notices.values())
    refs.append(fingerprint(ATHLETE.parent/'ATTRIBUTION.md'))
    return refs, notices


def web_setup():
    clip = Clip(*load(PARENT))
    original = body(clip.gltf, clip.blob)
    support = HandSkinSupport(clip, original)
    rigs = {side: HandRig.from_skin(clip, original, side) for side in support.sides}
    skin = with_weights(original, thumb_web_weights(clip, original, rigs))
    fields, drivers = {}, {}
    for side, rim in support.sides.items():
        rig = rigs[side]
        axes = list(rim.axes)
        axes[2] = (rig.chains['thumb'][0], thumb_adduction_axis(rig))
        drivers[side] = axes
        movable = rim.projection & rim.regions['thumb_web']
        movable[rim.palm] = False
        movable &= support.whole_welds(movable)[support.weld]
        fields[f'{side}-thumb-web'] = ([axes[i] for i in (2, 3, 4, 5)], movable, rim.surface)
    return clip, skin, support, fields, drivers


def output(run):
    if not run.startswith('wrist-fold-'):
        raise ValueError('Use a separate wrist-fold-* study')
    return directory(run)


def fit(run):
    records, notices = inputs()
    clip, skin, support, specs, _ = web_setup()
    out = output(run)
    out.mkdir(exist_ok=False)
    (out/'licenses').mkdir()
    for name, original in notices.items():
        shutil.copyfile(original, out/'licenses'/name)
    (out/'ATTRIBUTION.md').write_bytes((ATHLETE.parent/'ATTRIBUTION.md').read_bytes() + (
        '\nThe unloaded hand-fold studies use the saved synthetic Counterbalance motion and original MPFB rig. '
        'Local orientation-preserving correctives are derivative geometry. Appearance and movement are pending.\n'
    ).encode())
    fields = {}
    grid = np.array(list(product(*WEB_GRID)))
    for name, (axes, move, shade) in specs.items():
        patch = OrientedPatch(support, move, edge_floor=.55, area_floor=.16)
        arrays, measures = fit_field(clip, skin, support, patch, axes, grid, shade)
        fields[name] = (axes, grid, arrays, measures)
        print(name, measures, flush=True)
    for ref in records:
        verify_file(ref, ROOT)
    write_basis(out/'basis', clip, skin, fields, records)
    return out


def asynchronous(times, drivers, clip):
    """A new off-grid timing over the neutral-wrist squat's clearance window."""
    t = hand_time(times).astype(float)/4.
    envelope = np.sin(np.pi*t)**2
    envelope[(t == 0.) | (t == 1.)] = 0.
    phases = np.arange(len(COORDINATES)) * .519
    carrier = t[:, None] * (4.9 + .19*np.arange(len(COORDINATES))) + phases
    scale = np.array([9.7, 6.3, 4.68, 8.4, 6.6, 10.4, 14.3, 7.1, 6.3,
                      9.1, 3.2, 6.2, 9.4, 3.1, 6.3, 10.5, 5.2])
    poses, tracks = {}, {}
    for side, phase, thumb_phase in (('L', .45, .80), ('R', 1.98, .70)):
        wave = np.sin(carrier + phase)
        angles = envelope[:, None] * scale * (.29 + .71*wave**2)
        angles[:, :2] = envelope[:, None] * scale[:2] * wave[:, :2]
        angles[:, 2] = 14. + envelope * scale[2] * np.sin(2*np.pi*(t + thumb_phase))
        poses[side] = angles.tolist()
        samples = [rotations(clip, drivers[side], q, float(time)) for time, q in zip(times, angles, strict=True)]
        for joint in dict.fromkeys(joint for joint, _ in drivers[side]):
            tracks[joint] = [row[clip.by_name[joint]] for row in samples]
    return poses, tracks


def apply_weights(document, blob, skin):
    result, binary = deepcopy(document), bytearray(blob)
    primitive, = result['meshes'][0]['primitives']
    primitive['attributes']['WEIGHTS_0'] = add(result, binary, skin['attributes']['WEIGHTS_0'], 'VEC4')
    result['buffers'][0]['byteLength'] = len(binary)
    return result, binary


def load_basis(out, clip, skin, specs, records):
    basis = FoldBasis(out/'basis', clip, skin, specs)
    if basis.meta['inputs'] != records:
        raise ValueError('Fold construction inputs changed')
    return basis


def export(run):
    records, notices = inputs()
    clip, skin, support, specs, drivers = web_setup()
    out = output(run)
    if (out/'build.json').exists():
        raise FileExistsError('Keep the previous fold study export')
    basis = load_basis(out, clip, skin, specs, records)
    pinned_files = {name: pinned(ARCHIVED/name, digest) for name, digest in WEB_POSE_FILES.items()}
    archived = json.loads((ARCHIVED/'angles.json').read_bytes())
    cases = {'archived': dict(control=pinned_files['control.glb'], supported=pinned_files['supported.glb'],
                              poses=pinned_files['angles.json'])}
    times = np.linspace(0., clip.duration, 121, dtype='<f4')
    poses, tracks = asynchronous(times, drivers, clip)
    doc, blob = append_tracks(clip.gltf, clip.blob, tracks, times, 'Unloaded asynchronous hand fold test', allowed=tracks)
    control, supported = (out/f'asynchronous-{name}.glb' for name in ('control', 'supported'))
    save(control, doc, blob)
    save(supported, *apply_weights(doc, blob, skin))
    motion = out/'asynchronous-poses.json'
    coords = list(COORDINATES)
    coords[2] = 'thumb-adduction'
    json_file(motion, dict(keys_s=times.tolist(), coordinates=coords, angles_deg=poses,
                          controlled_joints={side: [joint for joint, _ in axes] for side, axes in drivers.items()}))
    cases['asynchronous'] = dict(control=fingerprint(control), supported=fingerprint(supported), poses=fingerprint(motion))
    for name, key_times in (('archived', archived['keys_s']), ('asynchronous', times)):
        source = LabClip(ROOT/cases[name]['supported']['path'])
        path = out/f'{name}-corrected.glb'
        save(path, *append_correctives(source, basis, key_times))
        cases[name]['corrected'] = fingerprint(path)
    notice_refs = [fingerprint(out/'licenses'/name) for name in notices] + [fingerprint(out/'ATTRIBUTION.md')]
    for name, original in notices.items():
        if original.read_bytes() != (out/'licenses'/name).read_bytes():
            raise ValueError(f'Changed study notice {name}')
    json_file(out/'build.json', dict(schema=SCHEMA, sources=records, cases=cases, notices=notice_refs,
              basis=[fingerprint(out/'basis'/name) for name in ('fold.json', 'fold.npz')],
              appearance='PENDING', movement='PENDING', equipment='NOT VERIFIED', public_ready=False))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('fit', 'export'))
    parser.add_argument('run')
    args = parser.parse_args()
    print((fit if args.command == 'fit' else export)(args.run))


if __name__ == '__main__':
    main()
