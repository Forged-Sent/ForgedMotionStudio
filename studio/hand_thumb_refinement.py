"""Refine thumb opposition late in the preserved MPFB bare-hand cycle."""

import argparse
import copy
import json
from pathlib import Path
import shutil

import numpy as np

from hand_capabilities_validate import POSITION_TOLERANCE_M, sha
from hand_knuckle_creases import smooth01
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_mcp_web import run_folder
from hand_opposition_experiment import copy_finger_controls, write_comparison
from hand_opposition_validate import OppositionChecks, screen, verify_tracks
from hand_pad_seating import source_clip
from hand_reusable import smooth_normals
from hand_reusable_export import sparse
from hand_thumb_export import add_wrist_correction, channel_key, matrix_at, rewrite_tracks, save_new
from hand_thumb_opposition import (OPPOSITION_FOLDER, OPPOSITION_GLB_SHA, OPPOSITION_MANIFEST_SHA,
                                   REVIEW_TIMES, ThumbRig, opposition_checkpoint, thumb_amount, unit)
from heatsy_gltf import accessor


CHECKPOINT_ANGLES = np.array([-9., 30.643, 23.835, 27.015, 30.735])
REFINED_ANGLES = (-6.454, 32.193, 24.446, 24.834, 28.314)
SETTLE_BOUNDS = (2.02, 2.48)
WEB_CENTER_MM = (28., 84., 24.)
WEB_RADII_MM = (24., 29., 12.)
WEB_DISPLACEMENT_M = .00098
SIDE_WINDOW = (322, 316, 353, 358)
LATE_PHASES = (2.02, 2.16, 2.30, 2.48, 3.52, 3.70, 3.84, 3.98)


def settle(time):
    start, end = SETTLE_BOUNDS
    return float(smooth01((min(time, 6. - time) - start) / (end - start)))


def thumb_keys(rig, goal):
    goal = np.asarray(goal)
    animation = rig.clip.g['animations'][0]
    channels = {channel_key(channel): animation['samplers'][channel['sampler']] for channel in animation['channels']}
    keys = []
    for node in rig.nodes:
        sampler = channels[(node, 'rotation')]
        np.testing.assert_array_equal(accessor(rig.clip.g, rig.clip.b, sampler['input'])[:, 0], rig.clip.times)
        keys.append(accessor(rig.clip.g, rig.clip.b, sampler['output']))
    rotations = np.stack(keys, axis=1)
    for i, time in enumerate(rig.clip.times):
        amount = settle(float(time))
        if amount:
            angles = CHECKPOINT_ANGLES + amount * (goal - CHECKPOINT_ANGLES)
            rotations[i] = rig.rotations(angles, thumb_amount(float(time)))
    return rotations


def web_delta(pose, checks):
    """Move the mixed-influence thumb-side web with a smooth, welded falloff."""
    rig = checks.rig
    position = rig.in_hand_frame(pose)
    radius2 = np.sum(((position - WEB_CENTER_MM) / WEB_RADII_MM)**2, axis=1)
    strength = np.maximum(0., 1. - radius2)**3 * smooth01(rig.mass.sum(1) / .04)
    allowed = rig.web & rig.affected & ~rig.outside
    allowed[checks.pads] = False
    strength[~allowed] = 0.
    welded = np.ones(rig.weld.max() + 1)
    np.minimum.at(welded, rig.weld, strength)
    return welded[rig.weld, None] * WEB_DISPLACEMENT_M * rig.axis_frame[2]


def add_web_contour(clip, checks, path):
    time = 3.
    rig = checks.rig
    pose = clip.posed(time)
    delta = web_delta(pose, checks)
    maximum = float(np.linalg.norm(delta, axis=1).max())
    if not 0. < maximum < .001 or np.any(delta[checks.pads]) or np.any(delta[rig.outside]):
        raise ValueError('Thumb-side web correction exceeds its scope')
    normal = (smooth_normals(pose + delta, rig.tri, rig.weld) - smooth_normals(pose, rig.tri, rig.weld))
    normal[rig.outside] = 0.
    document, binary = copy.deepcopy(clip.g), bytearray(clip.b)
    targets = {}
    for kind, change in (('POSITION', delta), ('NORMAL', normal)):
        ids = np.flatnonzero(np.any(change, axis=1))
        mapping = matrix_at(clip, ids, time)
        if not len(ids) or np.linalg.svd(mapping, compute_uv=False).min() < .05:
            raise ValueError('Ill-conditioned thumb-web morph transform')
        target = np.zeros_like(rig.rest)
        target[ids] = np.linalg.solve(mapping, change[ids, :, None])[..., 0]
        targets[kind] = sparse(document, binary, target)
    node = next(i for i, item in enumerate(document['nodes']) if 'skin' in item)
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    mesh['primitives'][0]['targets'].append(targets)
    mesh.setdefault('extras', {}).setdefault('targetNames', []).append('thumb-web-closure')
    animation = document['animations'][0]
    channel = next(channel for channel in animation['channels'] if channel_key(channel) == (node, 'weights'))
    weights = np.column_stack((clip.values, [settle(float(t)) for t in clip.times]))
    animation['samplers'][channel['sampler']]['output'] = add(document, binary, weights.ravel(), 'SCALAR')
    mesh['weights'] = weights[0].tolist()
    save_new(path, document, binary)
    return dict(center_mm=WEB_CENTER_MM, radii_mm=WEB_RADII_MM, maximum_displacement_m=maximum,
                position_vertices=int(np.count_nonzero(np.any(delta, axis=1))),
                normal_vertices=int(np.count_nonzero(np.any(normal, axis=1))),
                skin_weight_changes=0)


def side_aperture(points, faces, view, up):
    """Count uncovered subpixel samples in the checkpoint's fixed closed side window."""
    depth_axis = unit(np.asarray(view['direction']))
    right = unit(np.cross(up, depth_axis))
    up = np.cross(depth_axis, right)
    origin = np.asarray(view['target']) + view['distance'] * depth_axis
    local = (points - origin) @ np.column_stack((right, -up, -depth_axis))
    depth = local[faces, 2]
    visible = np.all((depth > view['distance'] - .19) & (depth < view['distance'] + .19), axis=1)
    focal = 320 / np.tan(np.deg2rad(35 / 2))
    triangles = (local[:, :2] * focal / np.maximum(local[:, 2:], .005) + 320)[faces[visible]]
    left, top, right_edge, bottom = SIDE_WINDOW
    overlaps = np.all((triangles.max(1) >= [left, top]) & (triangles.min(1) <= [right_edge, bottom]), axis=1)
    xx, yy = np.meshgrid(left + (np.arange((right_edge - left)*3) + .5)/3,
                         top + (np.arange((bottom - top)*3) + .5)/3)
    filled = np.zeros(xx.shape, bool)
    for tri in triangles[overlaps]:
        sides = np.roll(tri, -1, axis=0) - tri
        area = sides[0, 0]*sides[1, 1] - sides[0, 1]*sides[1, 0]
        if abs(area) < 1e-12:
            continue
        turns = sides[:, 0, None, None]*(yy - tri[:, 1, None, None]) - sides[:, 1, None, None]*(xx - tri[:, 0, None, None])
        filled |= np.all(np.sign(area)*turns >= 0., axis=0)
    return float(np.count_nonzero(~filled) / 9)


def build(run, angles, thumb_only=False):
    rows, dense = opposition_checkpoint()
    base = rows['cycle-native']
    control = source_clip(OPPOSITION_FOLDER, base)
    rig = ThumbRig(control, base)
    folder = run_folder(run)
    folder.mkdir(exist_ok=False)
    shutil.copyfile(OPPOSITION_FOLDER/base['glb'], folder/'cycle-original.glb')
    if sha(folder/'cycle-original.glb') != OPPOSITION_GLB_SHA:
        raise ValueError('The accepted clip was not copied byte-for-byte')

    raw_path, target_path = folder/'cycle-skeletal.glb', folder/'cycle-native.glb'
    wrist_path = target_path if thumb_only else folder/'cycle-wrist.glb'
    document, binary, _ = rewrite_tracks(control, rig, None, False, rotation_keys=thumb_keys(rig, angles))
    save_new(raw_path, document, binary)
    raw = LabClip(raw_path)
    correction = add_wrist_correction(control, raw, rig, wrist_path, False, amount_at=settle,
                                      bounds=SETTLE_BOUNDS, target_prefix='thumb-wrist-settle')
    checks = OppositionChecks(rig, correction['wrist_vertices'])
    wrist = LabClip(wrist_path)
    if not thumb_only:
        correction['web'] = add_web_contour(wrist, checks, target_path)
    candidate = wrist if thumb_only else LabClip(target_path)
    proof = verify_tracks(control, raw, candidate, rig)
    geometry = screen(control, candidate, checks, False)

    phases = sorted({*REVIEW_TIMES, *LATE_PHASES, 6.})
    contacts, normals = [], []
    expected_error = 0.
    for time in phases:
        before, after = control.posed(time), candidate.posed(time)
        contacts.append(dict(time=time, control=checks.contacts(before), candidate=checks.contacts(after)))
        normals.append(dict(time=time, control=checks.normals(control, before, time), candidate=checks.normals(candidate, after, time)))
        progress = settle(time)
        analytic_angles = CHECKPOINT_ANGLES + progress*(np.asarray(angles) - CHECKPOINT_ANGLES)
        expected = rig.frame(time).posed(analytic_angles, thumb_amount(time)) if progress else before
        expected_error = max(expected_error, float(np.linalg.norm(raw.posed(time)-expected, axis=1).max()))
    normal_pass = all(not (set(item['candidate']['reversed_vertices']) - set(item['control']['reversed_vertices'])) for item in normals)
    held_phase_error = max(float(np.max(abs(candidate.posed(t)-control.posed(t)))) for t in (0., 1.6, 1.9, 4.1, 4.4, 6.))
    closed = next(item for item in contacts if item['time'] == 3.)
    median_changes = {digit: closed['candidate']['fingertip_palm'][digit]['pad_mm']['median'] -
                      closed['control']['fingertip_palm'][digit]['pad_mm']['median'] for digit in checks.rig.diagnostic.pads}
    seating_preserved = max(median_changes.values()) < POSITION_TOLERANCE_M*1000.
    status = 'PASS' if (geometry['passed'] and normal_pass and held_phase_error == 0. and seating_preserved
                        and expected_error < POSITION_TOLERANCE_M) else 'PARTIAL'
    view = base['oppositionViews']['side']
    apertures = {name: side_aperture(item.posed(3.), rig.faces, view, rig.axis_frame[1]) for name, item in
                 (('control', control), ('thumb_only', wrist), ('candidate', candidate))}
    apertures['window'] = SIDE_WINDOW
    print(status, 'edge minimum', geometry['minimum_edge'], 'failures', len(geometry['failures']), 'normal check',
          normal_pass, 'reference delta (um)', expected_error*1e6, 'fixed-phase error', held_phase_error, flush=True)

    cases = [('cycle-original', control, True, dense['minimum_edge'], dense['maximum_edge']),
             ('cycle-native', candidate, status == 'PASS', geometry['minimum_edge'], geometry['maximum_edge'])]
    finger_cases, options = copy_finger_controls(folder, OPPOSITION_FOLDER, rows, checks)
    cases.extend(finger_cases)
    study = dict(title='MPFB late thumb opposition', default_pose='cycle',
                 pose_options=[('cycle', 'Open / close cycle'), *options],
                 baseline_label='Passing MPFB checkpoint', candidate_label='Late thumb opposition',
                 description='Matched bare-hand cycles. Human review pending. Handhold and bilateral fitting are blocked.',
                 report='../docs/HAND_THUMB_REFINEMENT_REVIEW.md', opposition_review=True)
    report = dict(schema='hand-opposition-validation/1', status=status, isolated=False, thumb_only=thumb_only,
                  source_manifest_sha256=OPPOSITION_MANIFEST_SHA, source_cycle_sha256=OPPOSITION_GLB_SHA,
                  script_sha256=sha(Path(__file__)), angles_degrees=list(angles), settle_seconds=SETTLE_BOUNDS,
                  correction=correction, deformation=geometry, held_joint_and_surface_proof=proof,
                  normal_witnesses=normals, normal_pass=normal_pass, fixed_phase_max_m=held_phase_error,
                  reference=dict(phases=phases, maximum_error_m=expected_error, passed=expected_error<POSITION_TOLERANCE_M),
                  phase_contacts=contacts, closed_pad_median_change_mm=median_changes, seating_preserved=seating_preserved,
                  closed_side_aperture_pixels=apertures, visual='PENDING', human='PENDING', bilateral='BLOCKED', handhold='BLOCKED')
    write_comparison(folder, OPPOSITION_FOLDER, base, rig, cases, base['oppositionViews'], study, status, report,
                     extra_phases=LATE_PHASES)
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--angles', type=float, nargs=5, default=REFINED_ANGLES)
    parser.add_argument('--thumb-only', action='store_true')
    args = parser.parse_args()
    if not args.run.startswith('deform-opposition-refinement-'):
        parser.error('Expected a fresh deform-opposition-refinement run name')
    raise SystemExit(0 if build(args.run, args.angles, args.thumb_only) == 'PASS' else 2)
