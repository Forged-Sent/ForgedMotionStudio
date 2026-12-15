"""Measure one exported MPFB elbow arc with a fixed palm-to-dumbbell attachment."""

import argparse
from copy import deepcopy
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import Clip
from hand_contact_alignment import case_data, frame
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_grip_motion import GripMotion, PARITY_LIMIT_M, REGIONS, counts
from hand_index_feasibility import write_json
from hand_index_pad_corrective import intact_shape
from hand_lab_validate import self_crossings
from hand_transverse_grip import POSE_LIMITS
from head_support_validate import box_pairs, influence_masks, surface_gap
from heatsy_gltf import save


CHECKPOINT = 'ca6c509'
PRIOR = output_path('grip-motion-reviewed')
PINS = {
    'control.glb': '8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70',
    'static-control.json': 'b9384e958a979565a4d4d8f0fe1b7d2c7f59c21a25c23f224e293ac82afac28e',
    'rigid-control.glb': '8ebd93cadba8a452f2f3f7c56c0abecb685319328e0ecdff3f94e3a654c9bf85',
    'rigid-control.json': '25c80e17f6dc586dbb6d6f18cfb7a02dc0b26da6bbf8ebc11e017959e61f9a93',
    'manifest.json': '399d103e41fb915190c4052c2fcc71ca4090765a735d0fc525d39f479d05e2c5',
    'validation.json': 'c040f2e224342208b1d5d640d80a601246d74a3fe83b3caf208e38b19beef241',
}
ELBOW = 'lowerarm01.L'
WRIST = 'wrist.L'
ANGLES = (0., .25, .5, 1., 2.5, 5., 7.5, 10., 12.5, 15., 17.5, 20.)


def rigid_frame(matrix):
    """Read translation and the proper rotation without transporting node scale."""
    matrix = np.asarray(matrix)
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all() or np.linalg.det(matrix[:3, :3]) <= 0.:
        raise ValueError('Expected a finite, right-handed world transform')
    result = np.eye(4)
    result[:3, :3] = Rotation.from_matrix(matrix[:3, :3]).as_matrix()
    result[:3, 3] = matrix[:3, 3]
    return result


@dataclass(frozen=True)
class PalmAttachment:
    """Two constant local frames derived from a held grip. Translation is in metres."""

    wrist_from_palm: np.ndarray
    palm_from_equipment: np.ndarray

    @classmethod
    def bind(cls, world_wrist, world_palm, world_equipment):
        wrist, palm, equipment = (rigid_frame(m) for m in (world_wrist, world_palm, world_equipment))
        return cls(np.linalg.solve(wrist, palm), np.linalg.solve(palm, equipment))

    def world_palm(self, world_wrist):
        return rigid_frame(world_wrist) @ self.wrist_from_palm

    def world_equipment(self, world_wrist):
        return self.world_palm(world_wrist) @ self.palm_from_equipment


def skin_groups(tri, joints, joint_weights, subtree):
    """Partition faces by actual nonzero skin influences across the hinge."""
    moving = np.isin(joints, list(subtree))
    transported = (moving & (joint_weights > 0.)).any(axis=1)
    stationary = (~moving & (joint_weights > 0.)).any(axis=1)
    if not (transported | stationary).all():
        raise ValueError('Empty skin influence list')
    mixed = transported[tri].any(axis=1) & stationary[tri].any(axis=1)
    return (np.flatnonzero(~transported[tri].any(axis=1)),
            np.flatnonzero(~stationary[tri].any(axis=1)), np.flatnonzero(mixed))


def deformation_witnesses(points, prepared):
    edges, rest_length, faces, rest_area = prepared
    low, high, area_limit = POSE_LIMITS
    ratios = np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1) / rest_length
    triangles = points[faces]
    areas = .5 * np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
    eligible = rest_area > 1e-12
    collapsed = eligible & (areas < rest_area * area_limit)
    worst = int(np.argmin(ratios))
    return dict(worst_edge=dict(vertices=edges[worst].tolist(), ratio=float(ratios[worst]),
                                rest_m=float(rest_length[worst]), posed_m=float(ratios[worst] * rest_length[worst])),
                compressed=edges[ratios < low].tolist(), stretched=edges[ratios > high].tolist(),
                collapsed=faces[collapsed].tolist(), minimum_area_ratio=float((areas[eligible] / rest_area[eligible]).min()))


def limit_changes(current, reference):
    return {kind: sorted(set(map(tuple, current[kind])) - set(map(tuple, reference[kind])))
            for kind in ('compressed', 'stretched', 'collapsed')}


class TransportStudy:
    def __init__(self):
        if any(digest(PRIOR / name) != expected for name, expected in PINS.items()):
            raise ValueError('The sealed static or rigid control changed')
        self.grip = GripMotion()
        self.base = self.grip.base
        self.archived_static = json.loads((PRIOR/'static-control.json').read_bytes())['metrics']
        self.tri, self.names = self.grip.tri, self.grip.names
        self.elbow, self.wrist, self.equipment = (self.names[name] for name in (ELBOW, WRIST, 'Dumbbell'))

        segments = self.segments(self.base['world'])
        axis_world = unit(np.cross(*segments))
        world_elbow = rigid_frame(self.base['world'][self.elbow])
        self.axis_local = world_elbow[:3, :3].T @ axis_world
        self.base_rotation = Rotation.from_quat(self.base['g']['nodes'][self.elbow]['rotation'])

        hand = frame(self.base)
        palm = np.eye(4)
        palm[:3, :3] = np.column_stack([hand[k] for k in ('across', 'normal', 'longitudinal')])
        patch = self.base['posed'][self.tri[self.grip.study.held_faces['palm']]]
        area = np.linalg.norm(np.cross(patch[:, 1] - patch[:, 0], patch[:, 2] - patch[:, 0]), axis=1)
        palm[:3, 3] = np.average(patch.mean(axis=1), axis=0, weights=area)
        self.attachment = PalmAttachment.bind(self.base['world'][self.wrist], palm, self.base['world'][self.equipment])

        self.subtree = set()
        parents = self.base['clip'].parent
        for i in range(len(self.base['g']['nodes'])):
            node = i
            while node in parents and node != self.elbow:
                node = parents[node]
            if node == self.elbow:
                self.subtree.add(i)
        if self.wrist not in self.subtree or self.equipment in parents:
            raise ValueError('Unexpected forearm chain or dumbbell parent')
        body = self.base['data']
        attributes = body['attributes']
        joint_slots, weights = attributes['JOINTS_0'].astype(int), attributes['WEIGHTS_0']
        joints = np.asarray(body['joints'])[joint_slots]
        self.groups = skin_groups(self.tri, joints, weights, self.subtree)
        mixed = self.tri[self.groups[2]]
        self.transition = prepare_deformation(attributes['POSITION'], mixed, np.ones(len(joints), dtype=bool))
        self.reference_witness = {'elbow':deformation_witnesses(self.base['posed'], self.transition),
                                  'forearm':deformation_witnesses(self.base['posed'], self.grip.study.prepared['forearm'])}
        self.contact_ids = {name:np.unique(self.tri[faces]) for name, faces in self.grip.study.held_faces.items()}
        moving = np.isin(joints, list(self.subtree))
        self.mixed_weights = ((weights > 0.) & moving).any(axis=1) & ((weights > 0.) & ~moving).any(axis=1)
        self.equipment_vertices = np.unique(self.grip.equipment_faces.reshape(-1, 3), axis=0)
        little = influence_masks(body['names'], joint_slots, weights)['L']['digit5']
        self.little_faces = self.tri[little[self.tri].all(axis=1)]
        self.arm_faces = self.tri[self.grip.study.arm[self.tri].any(axis=1)]

    def segments(self, world):
        start, pivot, end = (world[self.names[joint]][:3, 3] for joint in ('upperarm02.L', ELBOW, 'lowerarm02.L'))
        return pivot - start, end - pivot

    def record_attachment(self):
        return dict(schema='hand-palm-attachment/1', checkpoint=CHECKPOINT, source_sha256=PINS['control.glb'],
            wrist_joint=WRIST, equipment_node='Dumbbell', palm_origin='area-weighted centroid of accepted palm faces',
            palm_axes=['across', 'normal', 'longitudinal'], length_units='m',
            wrist_from_palm=self.attachment.wrist_from_palm.tolist(),
            palm_from_equipment=self.attachment.palm_from_equipment.tolist(), driver=ELBOW,
            hinge_axis_local=self.axis_local.tolist(),
            corrective_names=['CoupledGripReference', 'LittleFingerReach', 'FinalIndexReference', 'LocalizedIndexPad'],
            corrective_weights=[1., 1., 1., 1.])

    def export_sample(self, path, degrees):
        if not 0. <= degrees <= ANGLES[-1]:
            raise ValueError('Outside the single declared flexion arc')
        if degrees == 0.:
            shutil.copyfile(PRIOR/'control.glb', path)
        else:
            doc = deepcopy(self.base['g'])
            rotation = self.base_rotation * Rotation.from_rotvec(self.axis_local * np.deg2rad(degrees))
            doc['nodes'][self.elbow]['rotation'] = rotation.as_quat().tolist()
            world = Clip(doc, self.base['b']).world(0.)
            tool_world = self.attachment.world_equipment(world[self.wrist])
            tool = doc['nodes'][self.equipment]
            tool['translation'] = tool_world[:3, 3].tolist()
            tool['rotation'] = Rotation.from_matrix(tool_world[:3, :3]).as_quat().tolist()
            save(path, doc, self.base['b'])
        exported = case_data(path)
        candidate = deepcopy(exported['g'])
        for node, fields in ((self.elbow, ('rotation',)), (self.equipment, ('translation', 'rotation'))):
            original = self.base['g']['nodes'][node]
            for field in fields:
                candidate['nodes'][node][field] = original[field]
        if candidate != self.base['g'] or exported['b'] != self.base['b']:
            raise ValueError('Pose export changed fixed scene or geometry data')
        for i, matrix in exported['world'].items():
            if i not in self.subtree and i != self.equipment and not np.array_equal(matrix, self.base['world'][i]):
                raise ValueError('A frozen joint or scene node moved')
        return exported

    def crossing_scope(self, points):
        def broad_phase(triangles, _centres, _radii):
            groups = self.groups
            results = []
            # Within the fixed or wholly transported group the same rigid skin
            # operators preserve intersections. The hand has its own scan.
            for i, j in ((0, 1), (0, 2), (1, 2), (2, 2)):
                candidates = box_pairs(triangles[groups[i]], triangles[groups[j]])
                if i == j:
                    candidates = candidates[candidates[:, 0] < candidates[:, 1]]
                results.append(np.column_stack((groups[i][candidates[:, 0]], groups[j][candidates[:, 1]])))
            return np.concatenate(results)

        report = self_crossings(points, self.tri, self.grip.study.weld, broad_phase=broad_phase)
        report['sample_faces'] = [dict(face_ids=pair, vertices=self.tri[pair].tolist()) for pair in report.pop('pairs')]
        return report

    def measure(self, exported, degrees):
        points, world = exported['posed'], exported['world']
        base = self.base
        grip = self.grip.measure(points, world)
        equipment = world[self.equipment]
        local = self.grip.study.local(points, equipment)
        transported_pad = local @ self.grip.study.equipment[:3, :3].T + self.grip.study.equipment[:3, 3]
        grip['shape'] = self.grip.study.shape(transported_pad, self.grip.active)
        grip['checks']['localized_shape'] = intact_shape(grip['shape'])
        grip['passed'] = all(grip['checks'].values())

        palm = self.attachment.world_palm(world[self.wrist])
        relative_equipment = np.linalg.solve(palm, rigid_frame(equipment))
        mount_error = float(np.linalg.norm(relative_equipment[:3, 3] - self.attachment.palm_from_equipment[:3, 3]))
        mount_angle = Rotation.from_matrix(relative_equipment[:3, :3].T @ self.attachment.palm_from_equipment[:3, :3])
        mount_rotation_error = float(mount_angle.magnitude())
        frame_delta = equipment - self.attachment.world_equipment(world[self.wrist])
        equipment_error = float(np.linalg.norm(self.equipment_vertices @ frame_delta[:3, :3].T + frame_delta[:3, 3], axis=1).max())
        shaft = self.grip.study.scene.parts[1]['triangles']
        negative_head = self.grip.study.scene.parts[0]['triangles']
        shaft_gap = surface_gap(local[self.arm_faces], shaft)
        little_gap = surface_gap(local[self.little_faces], negative_head)
        shift = np.linalg.norm(points - base['posed'], axis=1)
        transport_error = np.linalg.norm(local - self.grip.control_local, axis=1)
        pad_error = {name:float(transport_error[ids].max()) for name, ids in self.contact_ids.items()}
        upper, forearm = self.segments(world)
        bend = float(np.degrees(np.arctan2(np.linalg.norm(np.cross(upper, forearm)), upper @ forearm)))
        elbow = measure_deformation(points, self.transition)
        arm_witness = {'elbow':deformation_witnesses(points, self.transition),
                       'forearm':deformation_witnesses(points, self.grip.study.prepared['forearm'])}
        arm_checks = self.crossing_scope(points)
        grip_pass = grip['passed'] and equipment_error < PARITY_LIMIT_M
        arm_pass = elbow['passed'] and grip['deformation']['forearm']['passed'] and arm_checks['margin'] == 0
        return dict(offset_degrees=degrees, elbow_flexion_deg=bend, grip_pass=grip_pass,
            arm_pass=arm_pass, full_pass=grip_pass and arm_pass, grip=grip,
            equipment_excursion_m=float(np.linalg.norm(equipment[:3, 3] - base['world'][self.equipment][:3, 3])),
            wrist_excursion_m=float(np.linalg.norm(world[self.wrist][:3, 3] - base['world'][self.wrist][:3, 3])),
            peak_elbow_transition_vertex_excursion_m=float(shift[self.mixed_weights].max()),
            peak_transition_departure_from_equipment_transport_m=float(transport_error[self.mixed_weights].max()),
            attachment_translation_error_m=mount_error, attachment_rotation_error_rad=mount_rotation_error,
            equipment_attachment_vertex_error_m=equipment_error,
            patch_transport_error_m=pad_error, shaft_clearance_m=shaft_gap, little_finger_head_clearance_m=little_gap,
            elbow_deformation=elbow, arm_self_crossings=arm_checks, arm_deformation_witnesses=arm_witness,
            new_deformation_violations={k:limit_changes(r, self.reference_witness[k]) for k,r in arm_witness.items()})


def passing_prefix(rows, key):
    boundary = None
    for row in rows:
        if not row[key]:
            break
        boundary = row['offset_degrees']
    return boundary


def build(run):
    start = perf_counter()
    study = TransportStudy()
    folder = output_path(run)
    folder.mkdir()
    write_json(folder/'attachment.json', study.record_attachment())
    samples = []
    # Each sample is a static GLB round trip. Preserve fingerprints and exact
    # mesh evidence, and only deliver motion media after a full arc passes.
    with TemporaryDirectory(dir=folder) as dirname:
        temporary = Path(dirname).resolve()
        if temporary.parent != folder.resolve():
            raise ValueError('Temporary pose must stay inside this run')
        for angle in ANGLES:
            path = temporary/'pose.glb'
            row = study.measure(study.export_sample(path, angle), angle)
            row['export_sha256'] = digest(path)
            if not angle and (row['export_sha256'] != PINS['control.glb'] or not row['grip_pass'] or
                    counts(row['grip']) != REGIONS or
                    {k:r['patch_faces'] for k,r in row['grip']['contacts'].items()} !=
                    {k:r['patch_faces'] for k,r in study.archived_static['contacts'].items()}):
                raise ValueError('The frozen static grip did not reproduce')
            samples.append(row)
            print(f'{angle:g} degrees grip={row["grip_pass"]} arm={row["arm_pass"]} '
                  f'head={1000*row["little_finger_head_clearance_m"]:.6f} mm '
                  f'elbow compressed={row["elbow_deformation"]["below_half"]} '
                  f'collapsed={row["elbow_deformation"]["triangles_below_tenth_area"]} '
                  f'arm crossing pairs={row["arm_self_crossings"]["margin"]}', flush=True)

    grip_max = passing_prefix(samples, 'grip_pass')
    arm_max = passing_prefix(samples, 'full_pass')
    status = 'PASS' if arm_max == ANGLES[-1] else 'PARTIAL' if grip_max and grip_max > 0. else 'BLOCKED'
    prior = json.loads((PRIOR/'rigid-control.json').read_bytes())
    rigid = dict(status=prior['status'], source_sha256=PINS['rigid-control.json'],
                 shift_m=prior['vector_world_m'], max_relative_surface_error_m=max(r['relative_surface_error_m'] for r in prior['samples']),
                 preserved_contact_counts=counts(prior['samples'][-1]['metrics']),
                 head_gaps_m=prior['samples'][-1]['metrics']['head_gaps_m'], scope=prior['scope'])
    write_json(folder/'transport-validation.json', dict(status=status, checkpoint=CHECKPOINT, input_sha256=PINS,
        tested_offsets_deg=list(ANGLES), sampled_grip_prefix_deg=grip_max, sampled_full_prefix_deg=arm_max,
        motion_media_eligible=status=='PASS', human_approved=False, exercise_approved=False, bilateral='BLOCKED',
        arm_crossing_scope='Nonadjacent fixed/moving/transition face pairs across the elbow. Same 0.1 mm margin as prior hand self-crossings.',
        skin_faces_by_elbow_group=dict(zip(('stationary', 'transported', 'transition'), map(len, study.groups))),
        mixed_skin_vertices=int(study.mixed_weights.sum()), rigid_reference=rigid, seconds=perf_counter()-start, samples=samples))
    with (folder/'transport.csv').open('x', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(('offset_deg', 'flexion_deg', 'grip_pass', 'arm_pass', *REGIONS, 'shaft_um', 'negative_head_mm',
                         'positive_head_mm', 'little_head_mm', 'elbow_min_edge_ratio', 'elbow_compressed',
                         'elbow_collapsed', 'arm_self_crossings', 'dumbbell_travel_mm'))
        for row in samples:
            grip = row['grip']
            writer.writerow((row['offset_degrees'], row['elbow_flexion_deg'], row['grip_pass'], row['arm_pass'],
                *counts(grip).values(), 1e6*row['shaft_clearance_m'], 1000*grip['head_gaps_m']['negative'],
                1000*grip['head_gaps_m']['positive'], 1000*row['little_finger_head_clearance_m'], row['elbow_deformation']['minimum'],
                row['elbow_deformation']['below_half'], row['elbow_deformation']['triangles_below_tenth_area'],
                row['arm_self_crossings']['margin'], 1000*row['equipment_excursion_m']))
    print(status, 'geometry seconds', round(perf_counter()-start, 2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='grip-articulated-transport')
    build(parser.parse_args().run)
