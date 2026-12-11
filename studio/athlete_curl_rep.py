"""Export and measure a full-range MPFB curl candidate with the sealed right grip."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import (ATHLETE, DURATION_S, PARITY_TIMES, POSE_TOLERANCE, VARIATION,
                                      arc_weights, point, read, run_folder, seal, subtree)
from athlete_grip_reference import (CONTACT_FIT, decode_static, fixture, held_document, skin_primitive,
                                     verify as verify_station)
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_deformation_lab import dqs, unit
from hand_equipment_grip import proper
from hand_grip_motion import parity_samples
from hand_grip_rig import angle_between, axial_angle, perpendicular
from hand_grip_study import PARTS, write_json
from hand_grip_trajectory import SEATED_LIMIT, SeatedTrajectory
from hand_grip_transport import skin_groups
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_rigid_placement import connected_contact_faces
from hand_skin_support import posed_world
from heatsy_gltf import load, save


STATION = output_path('registered-grip-palm-evening-002')
BEFORE = output_path('curl-palm-registered-evening-002')
PINS = {
    STATION / 'validation.json': '2f660f73de09a18b59586cb80dc55a4af08c1807dae30fac98d029615f2d2ec0',
    STATION / 'supinated.glb': '6218f7ff3e3c652e90dfb3f0c80f5380ea6dee74923f8d084ed2187e0b75ec52',
    BEFORE / 'recipe.json': '38e5471b253ad9ae8f441208ed22766f208dde30606f8e318e750e737440aab9',
}
FLEXION_DEG = (15., 126.)
SHOULDER_ABDUCTION_DEG = 11.
SHOULDER_LIFT_DEG = 4.
START_PALM_OFFSET_DEG = -28.
PROXIMAL_ROLL_SHARE = .35
FIELD_GRID = np.linspace(0., 1., 13)
KEY_TIMES = np.linspace(0., DURATION_S, 65, dtype='<f4')


class CurlRep:
    def __init__(self, fx, held, held_points, unloaded, fit):
        self.held, self.held_points, self.rig = held, held_points, fx.rig
        self.skin = body(held.gltf, held.blob)
        self.morphed = static_morphed_body(held.gltf, held.blob, self.skin)
        self.grip = SeatedTrajectory(held, self.rig, fit)
        nodes = held.by_name
        self.upper, self.elbow, self.forearm, self.wrist = (nodes[name] for name in self.rig.arm)
        self.shoulder, self.tool = nodes['upperarm01.R'], nodes['Dumbbell']
        self.arm = (self.shoulder, self.upper, self.elbow, self.forearm)
        self.mount = proper(fit['wrist_from_equipment'])
        if held.parent.get(self.tool) != self.wrist or not np.allclose(
                np.linalg.solve(proper(held.world(0.)[self.wrist]), proper(held.world(0.)[self.tool])),
                self.mount, atol=1e-6, rtol=0.):
            raise ValueError('The closed reference uses a different wrist attachment')
        self.arm_seed = {i: Rotation.from_quat(unloaded.local(unloaded.by_name[held.nodes[i]['name']], 0.)[1])
                         for i in self.arm}
        self.reference = posed_world(held, {i: q.as_quat() for i, q in self.arm_seed.items()}, 0.)
        self.lateral = unit(point(self.reference, nodes['upperarm02.L']) - point(self.reference, self.upper))
        self.forward = unit(np.cross(self.lateral, [0., 1., 0.]))
        self.support = fx.support
        self.tri = self.skin['tri']
        attrs = self.skin['attributes']
        joints = np.asarray(self.skin['joints'])[attrs['JOINTS_0']]
        weights = attrs['WEIGHTS_0']
        moving = subtree(held, self.shoulder)
        self.fixed_nodes = set(range(len(held.nodes))) - moving
        self.affected = (np.isin(joints, list(moving)) & (weights > 0.)).any(axis=1)
        hand = self.support.sides[self.rig.side].surface
        self.arm_support = self.affected & ~hand
        self.arm_support &= self.support.whole_welds(self.arm_support)[self.support.weld]
        self.arm_strain = {}
        for name, node in (('shoulder', self.shoulder), ('elbow', self.elbow), ('forearm', self.forearm)):
            _, _, mixed = skin_groups(self.tri, joints, weights, subtree(held, node))
            self.arm_strain[name] = prepare_deformation(attrs['POSITION'], self.tri[mixed],
                                                        np.ones(len(joints), dtype=bool))
        self.soles = {}
        for side in ('L', 'R'):
            foot = np.isin(joints, list(subtree(held, nodes[f'foot.{side}']))) & (weights > 0.)
            selected = foot.any(axis=1)
            elevation = held_points[selected, 1].min()
            self.soles[side] = selected & (held_points[:, 1] <= elevation + .003)
            if self.affected[self.soles[side]].any():
                raise ValueError(f'Arm movement would affect the planted {side} foot')

    def rotations(self, phase):
        """Bend forward in the upper-arm plane. Axial roll stays in the forearm."""
        a, b, c = (point(self.reference, i) for i in (self.upper, self.elbow, self.wrist))
        lift = Rotation.from_rotvec(-np.deg2rad(SHOULDER_LIFT_DEG * phase) * self.lateral)
        shoulder = lift * Rotation.from_rotvec(-np.deg2rad(SHOULDER_ABDUCTION_DEG) * self.forward)
        parent = Rotation.from_matrix(self.reference[self.held.parent[self.shoulder]][:3, :3])
        q_shoulder = parent.inv() * shoulder * parent * self.arm_seed[self.shoulder]
        long = shoulder.apply(unit(b - a))
        original = shoulder.apply(unit(c - b))
        forward = perpendicular(self.forward, long)
        bend = np.deg2rad(np.interp(phase, [0., 1.], FLEXION_DEG))
        aimed = np.cos(bend) * long + np.sin(bend) * forward
        parent = shoulder * Rotation.from_matrix(self.reference[self.held.parent[self.elbow]][:3, :3])
        axis = unit(np.cross(original, aimed))
        swing = Rotation.from_rotvec(axis * angle_between(original, aimed))
        q_elbow = parent.inv() * swing * parent * self.arm_seed[self.elbow]
        q_forearm = self.arm_seed[self.forearm]
        rotations = {self.shoulder: q_shoulder.as_quat(), self.upper: self.arm_seed[self.upper].as_quat(),
                     self.elbow: q_elbow.as_quat(), self.forearm: q_forearm.as_quat()}
        world = posed_world(self.held, rotations, 0.)
        palm = world[self.wrist][:3, :3] @ self.rig.frame['normal']
        target = np.cos(bend) * forward - np.sin(bend) * long
        roll = axial_angle(palm, target, aimed) + np.deg2rad(START_PALM_OFFSET_DEG * (1. - phase))
        for node, rotation, share in ((self.elbow, q_elbow, PROXIMAL_ROLL_SHARE),
                                     (self.forearm, q_forearm, 1. - PROXIMAL_ROLL_SHARE)):
            local_axis = unit(self.held.local(self.forearm if node == self.elbow else self.wrist, 0.)[0])
            rotations[node] = (rotation * Rotation.from_rotvec(local_axis * roll * share)).as_quat()
        rotations.update(self.grip.rotations(SEATED_LIMIT * phase))
        return rotations, float(np.rad2deg(roll))

    def target(self, world):
        """Pull the welded arm-only DQS residual back through the original skin."""
        before = posed_vertices(self.morphed, world)
        delta = dqs(self.morphed, world) - before
        delta = delta[self.support.first][self.support.weld] * self.arm_support[:, None]
        active = np.linalg.norm(delta, axis=1) > 1e-10
        faces = self.tri[active[self.tri].any(axis=1)]
        normal_rows = np.isin(self.support.weld, self.support.weld[faces].ravel()) & self.arm_support
        after = before + delta * active[:, None]
        linear = skin_linear(self.skin, world)
        singular = float(np.linalg.svd(linear[active | normal_rows], compute_uv=False).min())
        if singular < .05:
            raise ValueError('The rotation field is incompatible with the existing four-weight skin')
        normal_delta = (smooth_normals(after, self.tri, self.support.weld)
                        - smooth_normals(before, self.tri, self.support.weld))
        position, normal = np.zeros_like(before), np.zeros_like(before)
        position[active] = np.linalg.solve(linear[active], delta[active, :, None])[..., 0]
        normal[normal_rows] = np.linalg.solve(linear[normal_rows], normal_delta[normal_rows, :, None])[..., 0]
        record = dict(position_rows=int(active.sum()), normal_rows=int(normal_rows.sum()),
                      displacement_m=float(np.linalg.norm(delta, axis=1).max()), minimum_operator=singular)
        return dict(POSITION=position, NORMAL=normal), before, after, record

    def export(self):
        document, blob = deepcopy(self.held.gltf), bytearray(self.held.blob)
        node, mesh, skin = skin_primitive(document)
        if mesh['extras']['targetNames'] != ['RegisteredHeldGrip'] or mesh['weights'] != [1.]:
            raise ValueError('Expected the exact registered hand corrective')
        construction = []
        for phase in FIELD_GRID:
            rotations, _ = self.rotations(phase)
            world = posed_world(self.held, rotations, 0.)
            channels, _, _, record = self.target(world)
            skin['targets'].append({name: sparse(document, blob, values) for name, values in channels.items()})
            mesh['extras']['targetNames'].append(f'ArmDQS{len(construction):02d}')
            construction.append(dict(phase=float(phase), **record))
        mesh['weights'] += [1.] + [0.] * (len(FIELD_GRID) - 1)

        phases = arc_weights(KEY_TIMES.astype(float))
        keys, roll = zip(*(self.rotations(phase) for phase in phases), strict=True)
        clock = add(document, blob, KEY_TIMES, 'SCALAR')
        animation = dict(name='Right-arm curl range and seated grip study', samplers=[], channels=[])

        def channel(target, property_name, values, kind):
            index = len(animation['samplers'])
            animation['samplers'].append(dict(input=clock, output=add(document, blob, values, kind), interpolation='LINEAR'))
            animation['channels'].append(dict(sampler=index, target=dict(node=target, path=property_name)))

        for joint in keys[0]:
            if joint == self.upper:
                document['nodes'][joint]['rotation'] = keys[0][joint].tolist()
                continue
            values = np.asarray([frame[joint] for frame in keys])
            for i in range(1, len(values)):
                if values[i - 1] @ values[i] < 0.:
                    values[i] *= -1.
            channel(joint, 'rotation', values, 'VEC4')
        weights = np.column_stack((np.ones(len(phases)), *(
            np.interp(phases, FIELD_GRID, column) for column in np.eye(len(FIELD_GRID)))))
        channel(node, 'weights', weights.ravel(), 'SCALAR')
        document['animations'] = [animation]
        document['buffers'][0]['byteLength'] = len(blob)
        return document, blob, construction, roll


def check_asset(candidate, study, fx):
    clip, held = candidate.clip, study.held
    wanted = {study.shoulder, study.elbow, study.forearm, *study.grip.axes}
    if (clip.duration != DURATION_S or set(clip.tracks) != wanted or clip.parent != held.parent or
            any(set(track) != {'rotation'} or track['rotation'][2] != 'LINEAR'
                or not np.array_equal(track['rotation'][0], KEY_TIMES) for track in clip.tracks.values()) or
            any(clip.local(i, 0.)[k] != held.local(i, 0.)[k] for i in range(len(clip.nodes)) for k in (0, 2)) or
            any(clip.local(i, 0.) != held.local(i, 0.) for i in set(range(len(clip.nodes))) - wanted - {study.upper}) or
            not np.array_equal(candidate.times, KEY_TIMES) or np.any(candidate.values < 0.) or
            np.any(candidate.values[:, 0] != 1.) or not np.allclose(candidate.values[:, 1:].sum(axis=1), 1.)):
        raise ValueError('Exported hierarchy, source pose or corrective channels differ')
    fx.shaft.check_mesh(clip, 'Dumbbell')
    custody = preservation(candidate.data, study.skin)
    custody.update({key: candidate.g.get(key) == held.gltf.get(key) for key in ('materials', 'images', 'textures', 'samplers')})
    custody['source_binary_prefix'] = candidate.b.startswith(held.blob)
    if not all(custody.values()):
        raise ValueError('The exported curl altered its original material or source data')
    return custody


def audit(candidate, study, fx, reference_faces):
    """Cross-check sampled exports against actual triangles, not the training positions."""
    times = sorted(set(KEY_TIMES) | set((KEY_TIMES[:-1] + KEY_TIMES[1:]) / 2.) |
                   {i / 30. for i in range(1, 60, 2)} | set(PARITY_TIMES))
    clip = candidate.clip
    base_world, base_points = clip.world(0.), candidate.posed(0.)
    rows, parity = [], []
    shared = {name: set(ids) for name, ids in reference_faces.items()}
    target_checks = {time for time in (.21875, .4375, .59375, .78125, .9375)}
    for time in times:
        time = float(time)
        world = {i: np.asarray(m) for i, m in clip.world(time).items()}
        points = candidate.posed(time)
        frozen = not np.any(points[~study.affected] != base_points[~study.affected])
        if not frozen or any(not np.array_equal(world[i], base_world[i]) for i in study.fixed_nodes):
            raise ValueError('Arm motion affected the planted body outside its skin support')
        tool = proper(world[study.tool])
        seat_error = float(abs(world[study.wrist] @ study.mount - tool).max())
        wrist_error = float((study.rig.wrist_rest.inv() * Rotation.from_quat(clip.local(study.wrist, time)[1])).magnitude())
        if seat_error >= POSE_TOLERANCE or wrist_error >= 1e-6:
            raise ValueError('The seated equipment or neutral wrist moved in local space')
        signal, angles = study.grip.measure(clip, time)
        result = fx.shaft.inspect(points, fx.regions, tool, {}, study.affected)
        pads = {}
        for name, pad in result['pads'].items():
            shared[name].intersection_update(pad['patch_faces'])
            pads[name] = dict(faces=pad['patch_faces'], gap_m=pad['lateral_witness']['gap_m'],
                              closest=pad['lateral_witness'], maximum_gap_m=pad['patch_maximum_m'],
                              least_opposed_normal_dot=pad.get('least_opposed_normal_dot'), passed=pad['passed'])
        checks = result['checks']
        arm_strain = {name: measure_deformation(points, region) for name, region in study.arm_strain.items()}
        strain_pass = checks['deformation'] and all(row['passed'] for row in arm_strain.values())
        crossings_pass = all(checks[key] for key in ('hand_crossings', 'arm_crossings', 'incident_body_clear'))
        clearance = {name: result['equipment'][name]['shaft_or_head_surface_gap_m'] for name in (PARTS[0], PARTS[-1])}
        equipment_pass = checks['equipment_clear'] and checks['solid_clear'] and min(clearance.values()) > 0.
        # Compare correction *displacement*, allowing any original export seam difference.
        uncorrected = posed_vertices(study.skin, world)
        change = points - uncorrected
        seam = float(np.linalg.norm(change - change[study.support.first][study.support.weld], axis=1).max())
        a, b, c = (point(world, i) for i in (study.upper, study.elbow, study.wrist))
        row = dict(time_s=time, elbow_deg=float(np.rad2deg(angle_between(b - a, c - b))),
                   elbow_m=b.tolist(), wrist_m=c.tolist(), dumbbell_m=tool[:3, 3].tolist(),
                   palm_normal_world=(world[study.wrist][:3, :3] @ study.rig.frame['normal']).tolist(),
                   arm_strain=arm_strain, hand_strain=result['deformation'], wrist_angle_error_rad=wrist_error,
                   mount_error=seat_error, finger_signal=signal, offset_deg=angles, pads=pads,
                   head_clearance_m=clearance, shaft_exact_clearance_m=result['equipment']['shaft']['shaft_or_head_surface_gap_m'],
                   entering_faces={name: part['entering_face_ids'] for name, part in result['equipment'].items()},
                   body_crossings=result['incident_body_crossings'], equipment_pass=equipment_pass,
                   strain_pass=strain_pass, crossings_pass=crossings_pass, patch_pass=checks['all_required_patches'],
                   added_seam_m=seam, planted_foot_drift_m={side: float(np.linalg.norm(
                       points[mask] - study.held_points[mask], axis=1).max()) for side, mask in study.soles.items()})
        if time in target_checks:
            _, _, expected, _ = study.target(world)
            row['off_grid_arm_field_error_m'] = float(np.linalg.norm(points - expected, axis=1).max())
        if time in PARITY_TIMES:
            parity.append((time, world, points))
        rows.append(row)
        if time in (0., .5, 1., 1.5, 2.):
            print(f'{time:.2f}s: {row["elbow_deg"]:.2f}°; patch={row["patch_pass"]}; clear={equipment_pass}; '
                  f'arm minimum={min(r["minimum"] for r in arm_strain.values()):.4f}; '
                  f'crossing pairs={len(row["body_crossings"]["proper"])}', flush=True)
    if clip.world(DURATION_S) != base_world or not np.array_equal(candidate.posed(DURATION_S), base_points):
        raise ValueError('The full lift and return failed to close')
    for name, ids in shared.items():
        ids = np.asarray(sorted(ids), dtype=int)
        groups = connected_contact_faces(study.tri[ids], study.support.weld, np.ones(len(ids), dtype=bool))
        shared[name] = ids[groups[0]].tolist() if groups else []
    return rows, parity, shared


def build(run):
    for path, digest in PINS.items():
        verify_file(dict(path=path.relative_to(ROOT).as_posix(), sha256=digest), ROOT)
    verify_recipe(read(BEFORE / 'recipe.json'), VARIATION)
    if verify_station(STATION) != 0:
        raise ValueError('The seated reference did not pass its static seal')
    fit = read(STATION / CONTACT_FIT)['holds']['supinated']['fit']
    held, _, held_points = decode_static(*load(STATION / 'supinated.glb'))
    fx = fixture()
    study = CurlRep(fx, held, held_points, Clip(*load(ATHLETE)), fit)
    document, blob, training, roll = study.export()
    folder = run_folder(run)
    folder.mkdir()
    parent = read(BEFORE / 'motion.json')
    sources = {record['path']: record for record in parent['inputs']}
    for path in (*PINS, STATION / CONTACT_FIT, BEFORE / 'wrist-mounted.glb', BEFORE / 'motion.json',
                 Path(__file__), ROOT / 'studio/hand_grip_trajectory.py', ROOT / 'studio/hand_deformation_lab.py'):
        record = fingerprint(path)
        sources[record['path']] = record
    motion = dict(schema=parent['schema'], variation=VARIATION, duration_s=DURATION_S, motion_kind='synthetic',
                  hand=fx.rig.side, wrist=fx.rig.wrist, wrist_from_palm=fit['wrist_from_palm'],
                  palm_from_equipment=fit['palm_from_equipment'], wrist_from_equipment=fit['wrist_from_equipment'],
                  shoulder_abduction_deg=SHOULDER_ABDUCTION_DEG, shoulder_lift_deg=SHOULDER_LIFT_DEG,
                  start_palm_offset_deg=START_PALM_OFFSET_DEG, proximal_roll_share=PROXIMAL_ROLL_SHARE,
                  construction_flexion_deg=FLEXION_DEG, times_s=KEY_TIMES.tolist(), axial_roll_keys_deg=roll,
                  field=training, scope='Full-range synthetic right-arm curl candidate. Movement review pending.',
                  finger_scope='Measured closed-grip flexion corridor. Grip forces and release are unverified.',
                  inputs=list(sources.values()))
    write_json(folder / 'motion.json', motion)
    document['asset']['extras']['diagnostic'].update(motion_sha256=sha(folder / 'motion.json'), public_ready=False)
    path = folder / 'wrist-mounted.glb'
    save(path, document, blob)
    candidate = LabClip(path)
    custody = check_asset(candidate, study, fx)
    rows, parity, shared = audit(candidate, study, fx, fit['expected_patch_faces'])
    shape_pass = all(row['strain_pass'] and row['crossings_pass'] and row['added_seam_m'] < POSE_TOLERANCE for row in rows)
    patch_pass = all(row['patch_pass'] for row in rows) and all(len(ids) >= 3 for ids in shared.values())
    equipment_pass = all(row['equipment_pass'] for row in rows)
    # Legacy receipt combines exercise geometry and contact. Individual gates
    # remain visible in this report even when the diagnostic is blocked.
    combined = shape_pass and patch_pass and equipment_pass
    report = dict(schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION, custody=custody,
                  status='PARTIAL' if combined else 'BLOCKED', contact_pass=combined,
                  all_six_patches_pass=patch_pass, equipment_clearance_pass=equipment_pass,
                  deformation_pass=shape_pass, wrist_mount_pass=True, planted_feet=True, loop_equal=True,
                  shared_patch_faces=shared, samples=len(rows), glb_sha256=sha(path),
                  motion_sha256=sha(folder / 'motion.json'), movement='pending', appearance='pending',
                  public_ready=False, measurements=rows)
    write_json(folder / 'geometry.json', report)
    calibration = dict(schema='fms-mpfb-curl-rep-calibration/1', wrist=fx.rig.wrist,
                       wrist_neutral_xyzw=fx.rig.wrist_rest.as_quat().tolist(),
                       arm={held.nodes[i]['name']: q.as_quat().tolist() for i, q in study.arm_seed.items()},
                       finger_coordinates={key: dict(joint=name, axis_local=axis.tolist(),
                                                     held_xyzw=fit['rotations_xyzw'][name])
                                           for key, (name, axis) in study.grip.coordinates.items()})
    write_json(folder / 'rig-calibration.json', calibration)
    shutil.copytree(STATION / 'licenses', folder / 'licenses')
    shutil.copyfile(STATION / 'ATTRIBUTION.md', folder / 'ATTRIBUTION.md')
    before = LabClip(BEFORE / 'wrist-mounted.glb')
    control_doc = held_document(before, 1., 'Dumbbell')
    save(folder / 'control.glb', control_doc, before.b)
    control, moving = read(BEFORE / 'manifest.json')['cases']
    control.update(sha256=sha(folder / 'control.glb'), name='Earlier bounded lift at peak')
    moving.update(sha256=sha(path), name='Full-range right curl diagnostic',
                  notes='Six pad regions and the complete upper-limb strain are measured over the lift and return. '
                        'See the review report for blocked gates. Human review is pending.')
    moving['animation']['geometryPassed'] = shape_pass
    manifest = dict(schema='hand-capabilities/1', cases=[control, moving], geometry_sha256=sha(folder / 'geometry.json'),
                    bilateral_allowed=False, human_approval='PENDING', cameraDistance=.60, contactDistance=.40)
    write_json(folder / 'manifest.json', manifest)
    frozen, world, points = decode_static(*load(folder / 'control.glb'))
    samples = [(0., {i: np.asarray(m) for i, m in world.items()}, points)]
    base = SimpleNamespace(base={'data': study.skin}, eq=frozen.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, control, samples, base), parity_samples(folder, moving, parity, base)]))
    print(f'{run}: {len(rows)} samples, six persistent patches={patch_pass}, equipment={equipment_pass}, '
          f'deformation={shape_pass}. Exercise {report["status"]}.', flush=True)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    return seal(args.run) if args.seal else build(args.run)


if __name__ == '__main__':
    raise SystemExit(main())
