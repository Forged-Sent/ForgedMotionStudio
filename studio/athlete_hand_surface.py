"""Build and verify two held-out motion studies on the same unloaded athlete skin."""

import argparse
import json
from pathlib import Path
import re
import shutil

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_wrist_build import ATHLETE, input_records
from hand_capabilities_validate import Clip, body, load, preservation, sha
from hand_collision_candidates import incident_pairs
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_diagnostics import crossing_flags
from hand_lab_validate import LabClip
from hand_skin_basis import FrozenHandBasis, fit, json_file
from hand_skin_export import pose_clip
from hand_skin_support import COORDINATES, SIDES
from heatsy_gltf import save


PARENT = ROOT/'outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb'
PARENT_SHA256 = '3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da'
SOURCE_FILES = ('studio/athlete_hand_surface.py', 'studio/hand_skin_support.py', 'studio/hand_skin_basis.py',
                'studio/hand_skin_export.py', 'studio/hand_reusable.py', 'studio/hand_reusable_export.py',
                'studio/hand_deformation_lab.py', 'studio/hand_cycle.py', 'studio/hand_grip_rig.py',
                'studio/hand_relaxed.py', 'studio/hand_grip_study.py', 'studio/athlete_elbow_blend.py',
                'studio/hand_collision_candidates.py', 'studio/hand_elbow_diagnostics.py',
                'studio/hand_lab_validate.py', 'studio/hand_cycle_validate.py',
                'studio/hand_capabilities_validate.py', 'studio/heatsy_gltf.py', 'pipeline/qa_glb.py')
NOTICES = ('MPFB-LICENSE.md', 'MPFB-ASSETS-CC0.md', 'MPFB-CODE-GPL3.md',
           'OPENGYM-MIT.txt', 'THREE-LICENSE.txt')
SCHEMA = 'fms-unloaded-athlete-hand-study/1'
POSITION_LIMIT_M = 1e-5
MOTIONS = ('articulation', 'asynchronous')
ARTICULATION_WINDOW_S = (1., 3.)


def output(run):
    if not re.fullmatch(r'wrist-skin-[a-z0-9]+(?:-[a-z0-9]+)*', run):
        raise ValueError('Expected a fresh wrist-skin-* run name')
    folder = PARENT.parent.parent/run
    if folder != folder.resolve():
        raise ValueError('Unexpected hand study directory')
    return folder


def source():
    inputs = list(input_records().values())
    if sha(PARENT) != PARENT_SHA256:
        raise ValueError('The exact saved relaxed-wrist elbow control is required')
    return Clip(*load(PARENT)), inputs + [fingerprint(PARENT), *(fingerprint(ROOT/f) for f in SOURCE_FILES)]


def pose(**values):
    by_name = {name.replace('_', '-'): value for name, value in values.items()}
    if set(by_name) - set(COORDINATES):
        raise ValueError('Unknown hand angle')
    return np.array([by_name.get(name, 0.) for name in COORDINATES])


def articulation(times):
    # Independent pose knots. The matched unmodified MPFB control receives
    # exactly these rotations at the same times.
    wrist = pose(wrist_flexion=35.4, wrist_deviation=-10.7, thumb_opposition=5.6,
                 index_mcp=6.2, middle_pip=8.8, ring_mcp=7.5, little_pip=8.3)
    web = pose(wrist_flexion=12.7, wrist_deviation=6.6, thumb_opposition=25.2, thumb_mcp=4.6, thumb_ip=6.5,
               index_mcp=17.3, index_pip=13.9, index_dip=6.2, middle_pip=14.8, ring_mcp=6.2)
    neighbors = pose(wrist_flexion=-8.2, wrist_deviation=7.4, thumb_opposition=12.1, thumb_ip=5.2,
                     index_mcp=11.2, index_pip=16.3, index_dip=6.4, middle_mcp=14.6, middle_pip=17.3,
                     ring_mcp=19.3, ring_pip=15.9, ring_dip=6.1, little_mcp=12.3, little_pip=20.7)
    extension = pose(wrist_flexion=-28.4, wrist_deviation=12.2, thumb_opposition=14.7,
                     thumb_mcp=5.6, index_mcp=13.9, middle_mcp=8.6, middle_dip=9.2,
                     ring_pip=13.1, little_mcp=9.5, little_pip=18.2, little_dip=7.7)
    left = np.array([pose(), wrist, web, neighbors, extension, pose()])
    right = np.array([pose(), .86*neighbors, .93*wrist, .96*web, .88*extension, pose()])
    return {side: eased(times, knots, values) for side, knots, values in (
        ('L', [0., .8, 1.5, 2.35, 3.18, 4.], left), ('R', [0., .65, 1.36, 2.45, 3.42, 4.], right))}


def eased(times, knots, values):
    interval = np.clip(np.searchsorted(knots, times, side='right')-1, 0, len(knots)-2)
    span = np.asarray(knots)
    x = (times - span[interval]) / (span[interval+1] - span[interval])
    factor = x**3 * (10. + x * (-15. + 6.*x))
    return values[interval] + (values[interval+1] - values[interval])*factor[:, None]


def asynchronous(times):
    """A fresh timing and off-grid angle pattern across thirteen flexion axes."""
    strengths = np.array([31.5, 14.8, 24.1, 7.3, 7.5, 19.5, 23.2, 10.6, 20.1,
                          21.6, 9.2, 19.2, 21.2, 11.4, 17.8, 22.5, 10.8])
    phase = (np.arange(len(COORDINATES)) * .683)[None, :]
    angles = {}
    envelope = np.sin(np.pi*times.astype(float)/4.)**2
    for side, delay in (('L', .18), ('R', 1.39)):
        carrier = times[:, None] * (1.32 + .018*np.arange(len(COORDINATES))) + phase + delay
        q = strengths * envelope[:, None] * (.36 + .64*np.sin(carrier)**2)
        q[:, :2] = strengths[:2] * envelope[:, None] * np.sin(carrier[:, :2])
        q[(times == 0.) | (times == 4.)] = 0.
        angles[side] = q
    return angles


def hand_time(times):
    """Fit the stress test inside the source's mid-rep hand clearance window."""
    start, stop = ARTICULATION_WINDOW_S
    return 4. * np.clip((times - start)/(stop - start), 0., 1.)


def build(run, existing_basis):
    clip, inputs = source()
    data = body(clip.gltf, clip.blob)
    folder = output(run)
    folder.mkdir(exist_ok=False)
    library = folder/'basis'
    if existing_basis is None:
        fit(library, clip, data)
    else:
        existing = Path(existing_basis).resolve()
        if not any(existing.is_relative_to(ROOT/p) for p in ('work', 'outputs')):
            raise ValueError('Load the existing basis from the local work or output lanes')
        library.mkdir()
        for name in ('basis.json', 'basis.npz'):
            shutil.copyfile(existing/name, library/name)
    basis = FrozenHandBasis(library, clip, data)
    (folder/'licenses').mkdir()
    for name in NOTICES:
        notice = ATHLETE.parent/'licenses'/name
        canonical = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        if notice.read_bytes() != canonical.read_bytes():
            raise ValueError(f'Changed athlete license {name}')
        shutil.copyfile(notice, folder/'licenses'/name)
        inputs.extend((fingerprint(notice), fingerprint(canonical)))
    attribution = folder/'ATTRIBUTION.md'
    attribution.write_bytes((ATHLETE.parent/'ATTRIBUTION.md').read_bytes() + (
        '\nThe two unloaded hand diagnostics derive from the saved synthetic Counterbalance clip. '
        'The original MPFB rig and skin geometry are retained. The candidate adds weight and morph corrections. '
        'Appearance, anatomy and movement await human review.\n').encode())
    times = np.linspace(0., clip.duration, 121, dtype='<f4')
    paths, pose_data = {}, {}
    pose_times = hand_time(times)
    for name, values in (('articulation', articulation(pose_times)), ('asynchronous', asynchronous(pose_times))):
        control, candidate = pose_clip(clip, basis, values, times)
        paths[name] = {}
        for label, (doc, blob) in (('control', control), ('corrected', candidate)):
            path = folder/f'{name}-{label}.glb'
            save(path, doc, blob)
            paths[name][label] = fingerprint(path)
        pose_data[name] = {side: values[side].tolist() for side in SIDES}
    poses = folder/'poses.json'
    json_file(poses, dict(coordinates=list(COORDINATES), times_s=times.tolist(), motions=pose_data,
                          articulation_window_s=list(ARTICULATION_WINDOW_S)))
    json_file(folder/'build.json', dict(schema=SCHEMA, inputs=inputs, sources={'elbow_control': fingerprint(PARENT),
              'saved_athlete': fingerprint(ATHLETE)}, glbs=paths, poses=fingerprint(poses),
              basis=[fingerprint(library/name) for name in ('basis.json','basis.npz')],
              notices=[fingerprint(folder/'licenses'/name) for name in NOTICES] + [fingerprint(attribution)],
              human_appearance='PENDING', human_movement='PENDING', public_ready=False))
    return folder


def motion_isolation(source_clip, control, candidate, basis):
    """Check the binary prefix, candidate skin fields and all unrelated tracks."""
    if not control.b.startswith(source_clip.blob) or not candidate.b.startswith(control.b):
        raise ValueError('Inherited GLB binary data changed')
    for model in (control, candidate):
        for key in {'nodes', 'skins', 'materials', 'textures', 'images', 'scenes', 'scene'}:
            if source_clip.gltf.get(key) != model.g.get(key):
                raise ValueError(f'Inherited {key} changed')
    preservation(control.data, body(source_clip.gltf, source_clip.blob))
    weights = candidate.data['attributes']['WEIGHTS_0']
    np.testing.assert_array_equal(weights, basis.weights)
    preservation({**candidate.data, 'attributes': {**candidate.data['attributes'],
                 'WEIGHTS_0': control.data['attributes']['WEIGHTS_0']}}, control.data)
    original, = source_clip.gltf['animations']
    base, = control.g['animations']
    revised, = candidate.g['animations']
    if base['channels'] != original['channels'] or revised['channels'][:-1] != base['channels'] or (
            revised['channels'][-1]['target']['path'] != 'weights' or revised['samplers'][:-1] != base['samplers']):
        raise ValueError('Unexpected skeletal or morph channel changes')
    moving = {source_clip.by_name[name] for support in basis.support.sides.values() for name, _ in support.axes}
    for channel in original['channels']:
        row = channel['target']
        if row['node'] in moving and row['path'] == 'rotation':
            continue
        slot = channel['sampler']
        if original['samplers'][slot] != base['samplers'][slot]:
            raise ValueError('Unrelated source motion changed')


def summarize(measurements, time, posed, prepared):
    for key, args in prepared.items():
        row = measurements.setdefault(key, dict(minimum=2., maximum=0., failed_samples=0, collapsed_faces=0))
        m = measure_deformation(posed, args)
        if m['minimum'] < row['minimum']:
            a, b = args[0].T
            index = np.argmin(np.linalg.norm(posed[a]-posed[b], axis=1)/args[1])
            row.update(minimum=m['minimum'], minimum_edge=args[0][index].tolist(), minimum_time_s=float(time))
        row['maximum'] = max(row['maximum'], m['maximum'])
        row['failed_samples'] += not m['passed']
        row['collapsed_faces'] = max(row['collapsed_faces'], m['triangles_below_tenth_area'])


def crossings(points, tri, weld, patches):
    pairs = incident_pairs(points[tri], patches)
    a, b = weld[tri[pairs[:, 0]]], weld[tri[pairs[:, 1]]]
    pairs = pairs[~np.any(a[:, :, None] == b[:, None, :], axis=(1, 2))]
    proper, margin = crossing_flags(points, tri, pairs)
    return dict(proper=pairs[proper].tolist(), margin=pairs[margin].tolist())


def geometry(control, candidate, times, support):
    rest, tri, weld = support.rest, support.tri, support.weld
    affected = np.logical_or.reduce([s.surface for s in support.sides.values()])
    distal = np.concatenate([s.distal for s in support.sides.values()])
    surface = [np.flatnonzero(region.surface[tri].any(axis=1)) for region in support.sides.values()]
    masks = {f'{side}.{label}': mask for side, s in support.sides.items() for label, mask in (
        ('wrist', s.regions['wrist_boundary']), ('web', s.regions['thumb_web']), ('hand', s.surface))}
    moved = np.any(candidate.data['attributes']['WEIGHTS_0'] != control.data['attributes']['WEIGHTS_0'], axis=1)
    moved |= np.logical_or.reduce([np.any(target != 0., axis=1) for target in candidate.targets])
    if np.any(moved & ~affected) or np.any(moved[distal]):
        raise ValueError('Added deform support reaches the outside skin or distal pads')
    # Capture every edge and face incident to a change as well as the named windows.
    incident = np.zeros(len(rest), dtype=bool)
    incident[np.unique(tri[moved[tri].any(axis=1)])] = True
    masks['incident'] = incident
    prepared = {key: prepare_deformation(rest, tri, mask) for key, mask in masks.items()}
    controls, corrected = {}, {}
    intersections = {'control': {}, 'corrected': {}}
    max_delta, max_frozen, max_pad, max_seam = 0., 0., 0., 0.
    for t in times:
        a, b = control.posed(t), candidate.posed(t)
        summarize(controls, t, a, prepared)
        summarize(corrected, t, b, prepared)
        delta = b - a
        lengths = np.linalg.norm(delta, axis=1)
        max_delta = max(max_delta, float(lengths.max()))
        max_frozen = max(max_frozen, float(lengths[~affected].max()))
        max_pad = max(max_pad, float(lengths[distal].max()))
        max_seam = max(max_seam, float(np.linalg.norm(delta-delta[support.first][weld], axis=1).max()))
        for label, points in (('control', a), ('corrected', b)):
            hits = crossings(points, tri, weld, surface)
            if hits['proper'] or hits['margin']:
                intersections[label][str(float(t))] = hits
    loop = float(np.linalg.norm(candidate.posed(times[0]) - candidate.posed(times[-1]), axis=1).max())
    passed = (not any(row['failed_samples'] for row in corrected.values()) and not intersections['corrected'] and
              max(max_frozen, max_pad, max_seam, loop) < POSITION_LIMIT_M)
    return dict(samples=len(times), passed=passed, control=controls, corrected=corrected, crossings=intersections,
                maximum_change_m=max_delta, exact_pad_vertices=len(np.unique(distal)), max_pad_m=max_pad,
                maximum_untouched_vertex_m=max_frozen, maximum_added_seam_m=max_seam, loop_m=loop)


def verify_build(folder):
    info = json.loads((folder/'build.json').read_bytes())
    if info['schema'] != SCHEMA or set(info['glbs']) != set(MOTIONS):
        raise ValueError('Incomplete hand study build')
    source_clip, expected = source()
    if not all(record in info['inputs'] for record in expected):
        raise ValueError('Hand study inputs no longer match this build source')
    records = [*info['inputs'], *info['notices'], *info['basis'], info['poses'],
               *[record for pair in info['glbs'].values() for record in pair.values()]]
    for record in records:
        verify_file(record, ROOT)
    return source_clip, info


def validate(run):
    folder = output(run)
    if (folder/'geometry.json').exists():
        raise FileExistsError('Retain the existing hand study geometry record')
    build_sha256 = sha(folder/'build.json')
    src, info = verify_build(folder)
    basis = FrozenHandBasis(folder/'basis', src, body(src.gltf, src.blob))
    poses = json.loads((folder/'poses.json').read_bytes())
    keys = np.asarray(poses['times_s'])
    times = np.sort(np.r_[keys, (keys[1:] + keys[:-1])/2])
    result = {}
    for name in MOTIONS:
        models = [LabClip(ROOT/info['glbs'][name][label]['path']) for label in ('control','corrected')]
        motion_isolation(src, *models, basis)
        result[name] = geometry(*models, times, basis.support)
        print(name, 'PASS' if result[name]['passed'] else 'FAIL', flush=True)
    if sha(folder/'build.json') != build_sha256:
        raise ValueError('Hand study build changed during validation')
    verify_build(folder)
    status = 'PASS' if all(row['passed'] for row in result.values()) else 'PARTIAL'
    json_file(folder/'geometry.json', dict(schema='fms-unloaded-hand-geometry/1', status=status,
              build_sha256=build_sha256, cases=result,
              thresholds=dict(edge_floor=.5, edge_ceiling=2., area_floor=.1, positional_parity_m=POSITION_LIMIT_M),
              scope='Decoded GLB keys and midpoints. Nonadjacent proper crossings with the complete body. Unloaded poses.',
              human_review='PENDING', equipment_contact='NOT VERIFIED'))
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--basis', help='Reuse a frozen basis under local work or outputs')
    parser.add_argument('--validate', action='store_true', help='Measure an existing run from its exported meshes')
    args = parser.parse_args()
    if args.validate:
        return 0 if validate(args.run) == 'PASS' else 2
    print(build(args.run, args.basis))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
