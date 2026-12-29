"""Audit the two-dumbbell grip study. A complete diagnostic still exits 2, never a release."""

import argparse
from copy import deepcopy
import json
from pathlib import Path

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_carry import checked_consumers
from athlete_carry_grip_holdout import lower_setup, lower_shape
from athlete_carry_grip_station import SIDES, TOOL
from athlete_grip_reference import CARRY, read
from carry_geometry import FLOOR_BAND_M, SLIP_LIMIT_M, TOLERANCE_M, floor_measurement
import carry_grip_contacts as contacts
from carry_grip_stride import (ARCHIVE_SHA256, BLOCKS, PROFILE, STRIDES, VARIATION, clocks,
                               source, study_folder)
from carry_loaded_geometry import retained_patch
from hand_capabilities_validate import Clip, posed_vertices, sha
from hand_grip_study import DEFORMATION_REGIONS, PARTS, write_json
from hand_shaft_contact import MAXIMUM_NORMAL_DOT, MINIMUM_PATCH_FACES
from hand_transverse_grip import CONTACT_BANDS
from locomotion import FLAT_END, FLAT_START, INTERVALS, STANCE_END, StandingRig, matrix, point


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def open_study(folder, digest):
    verify_file(dict(path='study.json', sha256=digest), folder)
    receipt = read(folder / 'study.json')
    lane = receipt['lane']
    require(lane in STRIDES, 'Unknown stride')
    context = source(lane)
    files = [fingerprint(folder / name, folder) for name in
             ('carry.glb', 'capture-plan.json', 'parity-samples.json')]
    expected = dict(schema=PROFILE, lane=lane, variation=VARIATION, parent_sha256=context.stride.glb,
                    grip_manifest_sha256=ARCHIVE_SHA256, inputs=context.inputs, rights=context.rights,
                    files=files, **BLOCKS)
    require(json.dumps(receipt, sort_keys=True) == json.dumps(expected, sort_keys=True),
            'Study inputs, status, rights or output digests changed')
    for name, value in context.rights.items():
        verify_file(dict(path=name, sha256=value), folder)
    return context


def grade_side(row, reference):
    """Recheck the numeric witnesses, independently of the stored verdict."""
    if (row['passed'] is not True or not 0 <= row['mount_error'] < TOLERANCE_M
            or not 0 <= row['neutral_deg'] < .001 or not .8 < row['inward'] <= 1.
            or not 0 <= row['hand_drift_m'] < TOLERANCE_M or not row['leg_clearance_m'] > 0.
            or row['incident']['proper']):
        return False
    checks = {'all_required_patches', 'equipment_clear', 'deformation', 'hand_crossings', 'arm_crossings',
              'retained_seed_contacts', 'thumb_patch', 'solid_clear', 'incident_body_clear'}
    if set(row['checks']) != checks or not all(value is True for value in row['checks'].values()):
        return False
    if set(row['deformation']) != set(DEFORMATION_REGIONS) or set(row['equipment']) != set(PARTS):
        return False
    for region in row['deformation'].values():
        if (region['passed'] is not True or not .5 <= region['minimum'] <= region['maximum'] <= 2.
                or region['below_half'] or region['over2'] or region['triangles_below_tenth_area']):
            return False
    for name, part in row['equipment'].items():
        if (not 0 <= part['vertex_penetration_m'] <= 1e-6 or part['crossings']['proper_triangle_crossing_pairs']
                or part['entering_face_count'] or part['entering_face_ids']
                or (name != 'shaft' and not part['shaft_or_head_surface_gap_m'] > 0.)):
            return False
    if any(set(row[key]) != set(CONTACT_BANDS) for key in ('after', 'before', 'lost', 'lost_analytic')):
        return False
    for pad, band in CONTACT_BANDS.items():
        patch = row['after'][pad]
        faces = set(patch['faces'])
        if (patch['passed'] is not True or row['lost'][pad] or row['lost_analytic'][pad]
                or len(faces) != len(patch['faces']) or len(faces) < MINIMUM_PATCH_FACES
                or not faces.issuperset(reference[pad]['patch_faces'])
                or not 0 <= patch['gap_m'] <= patch['worst_gap_m'] <= band
                or not -1.0000001 <= patch['worst_dot'] <= MAXIMUM_NORMAL_DOT):
            return False
    return True


def contact_review(report, reader, lane, digest):
    fields = {'schema', 'lane', 'glb_sha256', 'reader_sha256', 'samples', 'finite_and_solid_pass', *BLOCKS}
    require(set(report) == fields and report['schema'] == 'fms-carry-grip-contacts/1' and report['lane'] == lane
            and report['glb_sha256'] == digest and report['reader_sha256'] == sha(contacts.__file__)
            and all(report[key] == value for key, value in BLOCKS.items()) and report['public_ready'] is False,
            'Unexpected contact evidence or approval')
    rows = report['samples']
    times = np.concatenate(clocks(reader.clip)).tolist()
    require([row['time_s'] for row in rows] == times, 'Incomplete or reordered contact probes')
    require(all(set(row['sides']) == set(SIDES) for row in rows), 'Both named hands are required')
    failures = [row['time_s'] for row in rows if not (
        row['passed'] is True and row['pair_clearance_m'] > 0. and 0 <= row['seam_m'] < TOLERANCE_M
        and all(grade_side(row['sides'][s], reader.reference[s]) for s in SIDES))]
    require(report['finite_and_solid_pass'] is (not failures), 'Contact checks disagree with reported verdict')
    overview = {}
    for side in SIDES:
        hand = [row['sides'][side] for row in rows]
        patches = {}
        for name in ('before', 'after'):
            patches[name] = {}
            for pad in CONTACT_BANDS:
                samples = [row[name][pad] for row in hand]
                shared = sorted(set.intersection(*(set(p['faces']) for p in samples)))
                patches[name][pad] = dict(passes=sum(p['passed'] for p in samples), shared_faces=shared,
                                          max_closest_m=max(p['gap_m'] for p in samples),
                                          worst_gap_m=max((p['worst_gap_m'] for p in samples if p['passed']),
                                                          default=None))
        overview[side] = dict(**patches, min_leg_m=min(r['leg_clearance_m'] for r in hand),
                              max_hand_drift_m=max(r['hand_drift_m'] for r in hand),
                              max_mount_error=max(r['mount_error'] for r in hand),
                              min_gap_m={k: min(r['equipment'][k]['shaft_or_head_surface_gap_m']
                                                for r in hand) for k in PARTS})
    return dict(samples=len(rows), failed_times_s=failures, passed=not failures, sides=overview,
                min_pair_m=min(row['pair_clearance_m'] for row in rows),
                max_added_seam_m=max(row['seam_m'] for row in rows))


def prior_contacts(context):
    """A registered hold has different contacts from the four-patch Studio attachment."""
    # source_evidence verifies the exact parent motion.json containing this reference.
    record = read(CARRY / 'motion.json')['grip_transport']
    verify_file(record, ROOT)
    old = read(ROOT / record['path'])
    require(old['schema'] == 'fms-neutral-grip-transport/2' and set(old['sides']) == set(SIDES),
            'Expected both historical ring-grip attachments')
    for side, grip in old['sides'].items():
        expected = context.history['contact_at_start'][side]['exact_patches']
        faces = grip['source_patch_faces']
        require(grip['hand'] == side and grip['wrist'] == context.grips[side].rig.wrist
                and set(faces) == {'palm', 'thumb', 'little', 'ring'}
                and all(ids and set(ids) <= set(expected[k]['patch_faces']) for k, ids in faces.items()),
                'Historical hand or source faces do not match this stride')
    return record, old['sides']


def prior_losses(clip, world, points, faces, polygon, grips):
    """Apply Studio's original analytic face test without redefining a retained pad."""
    lost = {}
    for side in SIDES:
        target = matrix(world, clip.by_name[TOOL[side]])
        local = (points - target[:3, 3]) @ target[:3, :3]
        half = grips[side]['shaft_exposed_half_m']
        lost[side] = {}
        for name, ids in grips[side]['source_patch_faces'].items():
            kept, _ = retained_patch(local, faces[ids], polygon, half, CONTACT_BANDS[name])
            lost[side][name] = np.asarray(ids)[~kept].tolist()
    return lost


def gait_review(context, clip, data):
    """Replay the original stance witnesses, also checking interleaved off-grid poses."""
    base = deepcopy(context.parent.gltf)
    base.pop('animations')
    rig = StandingRig(Clip(base, context.parent.blob), context.fx.carry.data)
    regions = lower_setup(context.fx.carry.data)
    record, grips = prior_contacts(context)
    prior = {side: {name: set() for name in grip['source_patch_faces']} for side, grip in grips.items()}
    lost_times = []
    grid, offsets = clocks(clip)
    history = {r['time_s']: r for r in context.history['rows']}
    require(sorted(history) == grid.tolist(), 'Mismatched gait control clock')
    start = clip.world(0.)
    first = posed_vertices(data, start)
    phases, previous, flat, grid_previous, grid_phases = {}, {}, {}, {}, {}
    result = []
    for t in np.sort(np.r_[grid, offsets]):
        world = clip.world(t)
        points = posed_vertices(data, world)
        old_world = context.parent.world(t)
        control = posed_vertices(context.fx.carry.data, old_world)
        common = data['tri'], context.fx.shaft.polygon, grips
        baseline = prior_losses(context.parent, old_world, control, *common)
        require(not any(any(pads.values()) for pads in baseline.values()), 'Parent lost a required face')
        missing = prior_losses(clip, world, points, *common)
        if any(any(pads.values()) for pads in missing.values()):
            lost_times.append(float(t))
        for side, pads in missing.items():
            for name, ids in pads.items():
                prior[side][name].update(ids)
        feet = {}
        position = float(np.interp(t, grid, np.arange(len(grid)) / 2))
        for side, leg in rig.legs.items():
            step = (position - (0 if side == 'L' else INTERVALS // 2)) % INTERVALS
            vertices = points[leg.vertices]
            require(np.array_equal(vertices, control[leg.vertices]), 'Grip moved sole vertices')
            if step == FLAT_START:
                flat[side] = vertices.copy()
            anchor = flat.get(side) if FLAT_START <= step <= FLAT_END else None
            feet[side] = floor_measurement(points, leg.vertices, anchor, step, previous.get(side),
                                           side in phases and phases[side] < step <= STANCE_END)
            phases[side], previous[side] = step, vertices
            if t in history:
                # Added probes must never hide an original interval's slip.
                original = floor_measurement(points, leg.vertices, anchor, step, grid_previous.get(side),
                                             side in grid_phases and grid_phases[side] < step <= STANCE_END)
                require(original == history[t]['feet'][side], 'Original support witness changed')
                grid_phases[side], grid_previous[side] = step, vertices
        lower = lower_shape(points, regions)
        require(lower == lower_shape(control, regions), 'Grip changed the measured lower skin')
        if t in history:
            for region, measured in history[t]['lower_shape'].items():
                require(all(lower[region][k] == v for k, v in measured.items()), 'Original strain result changed')
        result.append(dict(time_s=float(t), feet=feet, lower=lower, floor_m=float(points[:, 1].min())))
    travel = point(world, rig.root) - point(start, rig.root)
    seam = float(np.linalg.norm(points - travel - first, axis=1).max())
    summary = {}
    for side in SIDES:
        observations = [r['feet'][side] for r in result]
        gap = max(abs(r['lowest_m']) for r in observations if r['support'])
        swing = max(r['lowest_m'] for r in observations if not r['support'])
        flat_drift = max(r['flat_displacement_m'] or 0. for r in observations)
        slip = max(r['contact_step_m'] or 0. for r in observations)
        summary[side] = dict(max_abs_support_m=gap, swing_m=swing, flat_m=flat_drift, step_m=slip,
                             passed=gap < FLOOR_BAND_M and swing > .025 and max(flat_drift, slip) < SLIP_LIMIT_M)
    minimum = min(r['floor_m'] for r in result)
    passed = (minimum >= -FLOOR_BAND_M and all(r['passed'] for r in summary.values())
              and seam < TOLERANCE_M and np.allclose(travel, [0., 0., context.stride.distance],
                                                      atol=TOLERANCE_M, rtol=0))
    strain = {}
    for name in regions:
        values = [row['lower'][name] for row in result]
        worst = min(result, key=lambda row: row['lower'][name]['minimum'])
        strain[name] = dict(failed=sum(not r['passed'] for r in values), time_s=worst['time_s'],
                            minimum=worst['lower'][name]['minimum'], edge=worst['lower'][name]['minimum_edge'],
                            maximum=max(r['maximum'] for r in values),
                            max_collapsed=max(r['triangles_below_tenth_area'] for r in values))
    retention = dict(source=record, parent_pass=True, passed=not lost_times, failed_times_s=lost_times,
                     lost_faces={s: {k: sorted(ids) for k, ids in pads.items()} for s, pads in prior.items()})
    return dict(samples=len(result), support=summary, floor_minimum_m=minimum, support_pass=bool(passed),
                prior_retention=retention,
                relative_seam_m=seam, travel_m=travel.tolist(), lower=strain, control_samples=len(history),
                lower_shape_pass=not any(r['failed'] for r in strain.values()), rows=result)


def audit(folder, digest, workers, contact_digest=None):
    context = open_study(folder, digest)
    reader = contacts.GripReadback(folder / 'carry.glb', context)
    plan = read(folder / 'capture-plan.json')
    equipment = {TOOL[s]: context.grips[s].rig.wrist for s in SIDES}
    require(plan['equipment'] == equipment and len(plan['cases']) == 1, 'Wrong parity plan')
    records = checked_consumers(folder, plan)
    if contact_digest is None:
        contacts.measure(folder, context.lane, workers)
        contact_digest = sha(folder / 'contacts.json')
    verify_file(dict(path='contacts.json', sha256=contact_digest), folder)
    hands = contact_review(read(folder / 'contacts.json'), reader, context.lane, sha(folder / 'carry.glb'))
    legs = gait_review(context, reader.clip, reader.data)
    verify_file(dict(path='study.json', sha256=digest), folder)
    retained = legs.pop('prior_retention')
    result = dict(schema='fms-carry-grip-audit/1', study_sha256=digest, contacts_sha256=contact_digest,
                  verifier=fingerprint(Path(__file__)), consumers=[fingerprint(folder / name, folder)
                                                                  for name in records],
                  lane=context.lane, registered_contacts=hands, original_retention=retained, gait=legs,
                  grip_transfer_pass=hands['passed'] and retained['passed'], **BLOCKS)
    write_json(folder / 'qualification.json', result)
    print(folder.name, 'BLOCKED', 'registered contact', hands['passed'], 'old faces', retained['passed'],
          'support', legs['support_pass'], 'lower shape', legs['lower_shape_pass'],
          'qualification', sha(folder / 'qualification.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--study-sha256', required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--workers', type=int, choices=range(1, 9), default=1)
    group.add_argument('--contacts-sha256', help='Reuse an independently pinned full contact measurement')
    args = parser.parse_args()
    audit(study_folder(args.run), args.study_sha256, args.workers, args.contacts_sha256)
    raise SystemExit(2)
