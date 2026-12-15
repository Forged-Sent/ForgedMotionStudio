"""Qualify a narrower standing curl path on the sealed right MPFB grip."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import DURATION_S, HOLD_S, PARITY_TIMES, POSE_TOLERANCE, VARIATION, point, read, run_folder, subtree
from athlete_curl_fold import move_normals
from athlete_curl_material import CornerNormals, PARENT as ELBOW_REFERENCE, PINS as ELBOW_PINS, protected_vertices
from athlete_curl_shoulder import PARENT as SHOULDER_REFERENCE, PARENT_GLB, weight_sampler
from athlete_grip_reference import decode_static, fixture, held_document, skin_primitive
from athlete_hand_surface import crossings
from hand_capabilities import output_path
from hand_capabilities_validate import posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_deformation_lab import unit
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges
from hand_elbow_material import ElbowMaterial
from hand_equipment_grip import proper
from hand_grip_motion import parity_samples
from hand_grip_rig import angle_between
from hand_grip_study import PARTS, bounded_surface_gap, write_json
from hand_grip_transport import skin_groups
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_rigid_placement import connected_contact_faces
from hand_shaft_contact import MINIMUM_PATCH_FACES, ShaftWall
from hand_shoulder_transport import ShoulderTransport
from hand_thumb_contact import solid_entry_faces
from heatsy_gltf import accessor, load, save


SOURCE = output_path('curl-profile-evening-012-first')
SOURCE_PINS = {
    SOURCE / 'wrist-mounted.glb': '87fe5f6c1a6d6fe4d3ab4adc8b9473dd5dc756f7586e0c84ea32499f365f93dd',
    SOURCE / 'manifest.json': '17c859601fdd57f29d85b67af96c55fbc8bfba9cf512ce6b9e6803ab8a97426f',
    SOURCE / 'review.zip': '2c050f54a2b875be6edd1390e2a43eb33aedb32645a0653d172f1c536b66815b',
    SHOULDER_REFERENCE / 'wrist-mounted.glb': PARENT_GLB,
    ELBOW_REFERENCE / 'wrist-mounted.glb': ELBOW_PINS['wrist-mounted.glb'],
}
DEGREES = 8.
ANCHORS = np.r_[0., np.linspace(.25, 1., 7)]


def shoulder_sampler(document, node):
    animation, = document['animations']
    channel, = [row for row in animation['channels'] if row['target'] == dict(node=node, path='rotation')]
    sampler = animation['samplers'][channel['sampler']]
    if sampler.get('interpolation', 'LINEAR') != 'LINEAR':
        raise ValueError('Expected a quaternion shoulder track with LINEAR interpolation')
    return sampler


def morph_weights(times):
    phase = np.minimum(times, DURATION_S - times)
    # Use one identical shape throughout both standing holds. A second
    # independently fitted shape during the hold can visibly shift loop pixels.
    blend_times = np.maximum(ANCHORS, HOLD_S)
    return np.column_stack([np.interp(phase, blend_times, column) for column in np.eye(len(ANCHORS))])


def full_rep_camera(samples, tool_node, faces):
    """Frame the standing athlete and both heads across the recorded curl."""
    local = faces.reshape(-1, 3)
    bounds = []
    for _, world, body in samples:
        tool = world[tool_node]
        equipment = local @ tool[:3, :3].T + tool[:3, 3]
        bounds.append((np.minimum(body.min(axis=0), equipment.min(axis=0)),
                       np.maximum(body.max(axis=0), equipment.max(axis=0))))
    lower = np.min([row[0] for row in bounds], axis=0)
    upper = np.max([row[1] for row in bounds], axis=0)
    # Fit the enclosing sphere in the recorder's square, 35° perspective view.
    radius = np.linalg.norm(upper - lower) / 2.
    distance = 1.05 * radius / np.sin(np.deg2rad(35. / 2.))
    return dict(contextFocus=((upper + lower) / 2.).tolist(), contextDistance=float(distance))


def shape_data(model, time):
    positions = model.data['attributes']['POSITION'].astype(float)
    weights = np.array([np.interp(time, model.times, column) for column in model.values.T])
    for index in np.flatnonzero(weights):
        positions += weights[index] * model.targets[index]
    return dict(model.data, attributes=dict(model.data['attributes'], POSITION=positions))


def export(model, original, field, motion_hash):
    document, binary = deepcopy(model.g), bytearray(model.b)
    sampler = shoulder_sampler(document, field.node)
    quaternions = accessor(model.g, model.b, sampler['output'])
    new_rotations = (field.local_turn * Rotation.from_quat(quaternions)).as_quat()
    sampler['output'] = add(document, binary, new_rotations, 'VEC4')
    _, mesh, primitive = skin_primitive(document)
    basis_faces = np.union1d(field.collar_faces, np.flatnonzero(field.pinned[field.tri].any(axis=1)))
    basis = CornerNormals(model, field.tri[basis_faces])
    selected = field.corrected[basis.vertices]
    if not np.array_equal(basis.vertices[selected], np.flatnonzero(field.corrected)):
        raise ValueError('A transported shoulder weld lacks incident corners')
    fits = []
    for i, time in enumerate(ANCHORS):
        source = model.posed(time)
        world = field.world(model.clip.world(time))
        raw = posed_vertices(shape_data(model, time), world)
        goal, fit = field.fit(source, raw, original.posed(time))
        linear = skin_linear(model.data, world)[field.corrected]
        if np.linalg.svd(linear, compute_uv=False).min() < .05:
            raise ValueError('The transported shoulder has an ill-conditioned skin operator')
        old, new = (smooth_normals(points, field.tri, field.weld)[field.corrected] for points in (raw, goal))
        normals = basis.basis(time)[selected]
        inherited = np.einsum('vij,vj->vi', linear, normals)
        normal_change = move_normals(inherited, old, new) - inherited
        pinned = field.pinned[field.corrected]
        old_linear = skin_linear(model.data, model.clip.world(time))[field.pinned]
        normal_change[pinned] = np.einsum('vij,vj->vi', old_linear, normals[pinned]) - inherited[pinned]
        targets = {}
        for key, delta in (('POSITION', (goal - raw)[field.corrected]), ('NORMAL', normal_change)):
            values = np.zeros_like(source)
            values[field.corrected] = np.linalg.solve(linear, delta[..., None])[..., 0]
            targets[key] = sparse(document, binary, values)
        primitive['targets'].append(targets)
        mesh['extras']['targetNames'].append(f'ShoulderTransport{i:02d}')
        fits.append(dict(time_s=float(time), **fit, maximum_delta_m=float(np.linalg.norm(goal - raw, axis=1).max())))
    mesh['weights'].extend([0.] * len(ANCHORS))
    coefficients = np.column_stack((model.values, morph_weights(model.times)))
    weight_sampler(document)['output'] = add(document, binary, coefficients.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    document['asset']['extras']['diagnostic'].update(motion_sha256=motion_hash, shoulder_transport_deg=DEGREES)
    return document, binary, fits


def check_export(model, candidate, field):
    custody = preservation(candidate.data, model.data)
    keys = ('nodes', 'skins', 'scenes', 'materials', 'images', 'textures', 'samplers')
    custody.update({key + '_identical': candidate.g.get(key) == model.g.get(key) for key in keys})
    animation = deepcopy(candidate.g['animations'])
    edited = {'animations': animation}
    shoulder_sampler(edited, field.node)['output'] = shoulder_sampler(model.g, field.node)['output']
    weight_sampler(edited)['output'] = weight_sampler(model.g)['output']
    custody['other_animation_tracks_identical'] = animation == model.g['animations']
    custody['source_payload_identical'] = candidate.b.startswith(model.b)
    prior = len(model.targets)
    _, old_mesh, old = skin_primitive(model.g)
    _, new_mesh, new = skin_primitive(candidate.g)
    custody['source_targets_identical'] = new['targets'][:prior] == old['targets']
    custody['unanimated_weights_identical'] = new_mesh['weights'] == old_mesh['weights'] + [0.] * len(ANCHORS)
    for target in new['targets'][prior:]:
        for attribute in ('POSITION', 'NORMAL'):
            if np.any(accessor(candidate.g, candidate.b, target[attribute])[~field.corrected]):
                raise ValueError('A shoulder target escaped its welded support')
    if (not all(custody.values()) or not np.array_equal(candidate.times, model.times) or
            not np.array_equal(candidate.values[:, :prior], model.values) or
            not np.array_equal(candidate.values[:, prior:], morph_weights(model.times).astype('<f4'))):
        raise ValueError('Shoulder transport changed a pinned GLB member')
    return custody


class CurlReadback:
    """Recheck the rotated skin, literal dumbbell and anchored distal surface."""

    def __init__(self, model, candidate, original, elbow_reference, field, fx, motion):
        self.model, self.candidate, self.original, self.reference = model, candidate, original, elbow_reference
        self.field, self.fx = field, fx
        self.wall = ShaftWall.from_grip(fx.shaft)
        self.clip = candidate.clip
        self.upper, self.elbow_node, self.forearm, self.wrist = (self.clip.by_name[name] for name in fx.rig.arm)
        self.tool = self.clip.by_name['Dumbbell']
        self.mount = np.asarray(motion['wrist_from_equipment'])
        self.lateral = np.asarray(motion['shoulder_transport']['lateral_axis_world'])
        self.elbow = ElbowMaterial(elbow_reference.clip, elbow_reference.data, fx.rig.arm[:3],
                                   protected_vertices(elbow_reference, fx.rig.side))
        self.elbow_pairs = fold_edges(self.elbow, self.elbow.mobile)
        tri = field.tri
        if (self.clip.parent[self.tool] != self.wrist or
                not field.rigid[tri[self.elbow.incident_faces]].all() or
                not field.rigid[tri[np.concatenate(tuple(fx.regions.pads.values()))]].all()):
            raise ValueError('A seated pad or elbow surface is outside the rigid arm transport')
        fx.shaft.check_mesh(self.clip, 'Dumbbell')
        attrs = candidate.data['attributes']
        joints = np.asarray(candidate.data['joints'])[attrs['JOINTS_0']]
        self.arm_strain = {}
        for name, node in (('elbow', self.elbow_node), ('forearm', self.forearm)):
            _, _, mixed = skin_groups(tri, joints, attrs['WEIGHTS_0'], subtree(self.clip, node))
            self.arm_strain[name] = prepare_deformation(field.rest, tri[mixed], np.ones(len(joints), bool))
        self.shoulder_normals = tuple(CornerNormals(clip, tri[field.collar_faces]) for clip in (model, candidate))
        self.copies = np.flatnonzero(field.first[field.weld] != np.arange(len(field.weld)))
        self.representatives = field.first[field.weld[self.copies]]

    def surfaces(self, time):
        model, field, candidate = self.model, self.field, self.candidate
        source, points = model.posed(time), candidate.posed(time)
        world = {node: np.asarray(matrix) for node, matrix in self.clip.world(time).items()}
        target = field.world(model.clip.world(time))
        if not np.array_equal(points[field.fixed], source[field.fixed]):
            raise ValueError('The shoulder path reached fixed body skin')
        pin_error = float(np.linalg.norm(points[field.pinned] - source[field.pinned], axis=1).max(initial=0.))
        expected = field.rotation.apply(source[field.rigid] - field.pivot) + field.pivot
        delta = np.linalg.norm(points[field.rigid] - expected, axis=1).max()
        matrix_error = max(float(np.max(abs(target[node] - world[node]))) for node in target)
        if max(delta, matrix_error, pin_error) >= POSE_TOLERANCE:
            raise ValueError('The rotated arm changed decoded local motion, seated skin or pinned body')
        shoulder = field.measure(source, points, self.original.posed(time))
        shoulder['fixed_body_error_m'] = pin_error
        original = self.reference.posed(time)
        old, new = (fold_angles(item, self.elbow.tri, self.elbow_pairs) for item in (original, points))
        added = new - old
        elbow = dict(maximum_fold_deg=float(new.max()), maximum_fold_faces=self.elbow_pairs[new.argmax()].tolist(),
                     maximum_added_fold_deg=float(added.max()),
                     maximum_added_fold_faces=self.elbow_pairs[added.argmax()].tolist(),
                     added_fold_pass=bool(added.max() <= MAX_FOLD_INCREASE_DEG))
        return source, points, world, shoulder, elbow, float(delta), matrix_error

    def measure(self, previous):
        field, fx = self.field, self.fx
        time = previous['time_s']
        source, points, world, shoulder, elbow, drift, matrix_error = self.surfaces(time)
        pose = proper(world[self.tool])
        wrist = proper(world[self.wrist])
        seat_error = float(abs(wrist @ self.mount - pose).max())
        wrist_error = float((fx.rig.wrist_rest.inv() * Rotation.from_quat(self.clip.local(self.wrist, time)[1])).magnitude())
        if max(seat_error, wrist_error * 10.) >= POSE_TOLERANCE:
            raise ValueError('The wrist calibration or equipment seat changed')
        pads = self.wall.pads(points, fx.regions, pose)
        local = (points - pose[:3, 3]) @ pose[:3, :3]
        tri = field.tri
        solids = {name: dict(gap_m=bounded_surface_gap(local[tri], part['triangles']),
                            entering=solid_entry_faces(local, tri, part))
                  for name, part in zip(PARTS, fx.shaft.parts, strict=True)}
        heads = (PARTS[0], PARTS[-1])
        arm_strain = {name: measure_deformation(points, region) for name, region in
                      {**self.arm_strain, 'elbow_support': self.elbow.strain['elbow_support']}.items()}
        arm_strain['shoulder'] = shoulder['strain']
        hand_strain = fx.regions.shape(points)
        self_contacts = crossings(points, tri, field.weld, [field.incident_faces])
        normals = [basis.opposition(time, surface, skin_linear(model.data, model.clip.world(time)))
                   for basis, surface, model in zip(self.shoulder_normals, (source, points),
                                                   (self.model, self.candidate), strict=True)]
        opposed = field.collar_faces[(normals[1] & ~normals[0]).any(axis=1)].tolist()
        baseline = posed_vertices(self.candidate.data, world)
        displacement = points - baseline
        seam = float(np.linalg.norm(displacement[self.copies] - displacement[self.representatives], axis=1).max())
        a, b, c = (point(world, i) for i in (self.upper, self.elbow_node, self.wrist))
        row = dict(previous, elbow_deg=float(np.rad2deg(angle_between(b - a, c - b))),
                   elbow_m=b.tolist(), wrist_m=c.tolist(), dumbbell_m=pose[:3, 3].tolist(),
                   palm_normal_world=(wrist[:3, :3] @ fx.rig.frame['normal']).tolist(),
                   arm_strain=arm_strain, hand_strain=hand_strain, pads=pads, wrist_angle_error_rad=wrist_error,
                   mount_error=seat_error, head_clearance_m={name: solids[name]['gap_m'] for name in heads},
                   shaft_exact_clearance_m=solids['shaft']['gap_m'], added_seam_m=seam,
                   entering_faces={name: part['entering'] for name, part in solids.items()},
                   equipment_pass=all(value['gap_m'] > 0. and not value['entering'] for value in solids.values()),
                   strain_pass=all(part['passed'] for part in (*arm_strain.values(), *hand_strain.values())),
                   body_crossings=self_contacts, crossings_pass=not self_contacts['proper'],
                   patch_pass=all(pad['passed'] for pad in pads.values()),
                   elbow_material=dict(previous['elbow_material'], **elbow))
        shoulder.update(time_s=time, newly_opposed_faces=opposed, rigid_surface_error_m=drift,
                        joint_transport_error=matrix_error, lateral_tool_m=float(pose[:3, 3] @ self.lateral),
                        head_to_fixed_body_m={name: bounded_surface_gap(local[tri[field.fixed_faces]], fx.shaft.parts[i]['triangles'])
                                              for i, name in ((0, heads[0]), (2, heads[1]))})
        return row, shoulder, (time, world, points)

    def dense(self, old_rows):
        readings, shoulder = [], []
        for prior in old_rows:
            time = prior['time_s']
            _, points, _, current, elbow, drift, matrix_error = self.surfaces(time)
            shape = measure_deformation(points, self.elbow.strain['elbow_support'])
            readings.append(dict(prior, added_deg=elbow['maximum_added_fold_deg'], faces=elbow['maximum_added_fold_faces'],
                                 minimum_edge_ratio=shape['minimum'], strain_pass=shape['passed']))
            shoulder.append(dict(current, time_s=time, rigid_surface_error_m=drift, joint_transport_error=matrix_error))
        failures = sum(row['added_deg'] > MAX_FOLD_INCREASE_DEG or not row['strain_pass'] for row in readings)
        return dict(readings=readings, failures=failures, passed=not failures,
                    worst_fold=max(readings, key=lambda row: row['added_deg'])), shoulder


def build(run):
    recipe = SOURCE / 'recipe.json'
    for path, digest in SOURCE_PINS.items():
        verify_file(dict(path=path.relative_to(ROOT).as_posix(), sha256=digest), ROOT)
    with ZipFile(SOURCE / 'review.zip') as archive:
        for name in ('recipe.json', 'geometry.json', 'motion.json', 'manifest.json', 'wrist-mounted.glb'):
            member = name if name == 'recipe.json' else (SOURCE / name).relative_to(ROOT).as_posix()
            if (SOURCE / name).read_bytes() != archive.read(member):
                raise ValueError(f'The loose source differs from the sealed curl: {name}')
    verify_recipe(read(recipe), VARIATION)
    source = read(SOURCE / 'geometry.json')
    if not all(source[name] is True for name in ('deformation_pass', 'all_six_patches_pass', 'equipment_clearance_pass')):
        raise ValueError('Expected the sampled, sealed profile curl')
    model, original, reference = (LabClip(folder / 'wrist-mounted.glb')
                                  for folder in (SOURCE, SHOULDER_REFERENCE, ELBOW_REFERENCE))
    fx = fixture()
    world, nodes = model.clip.world(0.), model.clip.by_name
    lateral = unit(point(world, nodes['upperarm02.L']) - point(world, nodes['upperarm02.R']))
    forward = unit(np.cross(lateral, [0., 1., 0.]))
    field = ShoulderTransport(model.clip, model.data, fx.rig, forward, DEGREES)
    folder = run_folder(run)
    folder.mkdir()
    motion = read(SOURCE / 'motion.json')
    motion['inputs'].extend(fingerprint(path) for path in (
        *SOURCE_PINS, recipe, Path(__file__), Path(__file__).with_name('hand_shoulder_transport.py')))
    motion['shoulder_transport'] = dict(degrees=DEGREES, axis_world=forward.tolist(), lateral_axis_world=lateral.tolist(),
                                        anchors_s=ANCHORS.tolist(), support=field.details,
                                        scope='Constant shoulder adduction on the measured right curl')
    write_json(folder / 'motion.json', motion)
    motion_hash = sha(folder / 'motion.json')
    path = folder / 'wrist-mounted.glb'
    document, binary, fits = export(model, original, field, motion_hash)
    save(path, document, binary)
    candidate = LabClip(path)
    custody = check_export(model, candidate, field)
    audit = CurlReadback(model, candidate, original, reference, field, fx, motion)
    rows, shoulders, parity = [], [], []
    shared = {name: set(faces) for name, faces in fx.regions.pads.items()}
    for previous in source['measurements']:
        row, shoulder, sample = audit.measure(previous)
        for name, pad in row['pads'].items():
            shared[name].intersection_update(pad['patch_faces'])
        if row['time_s'] in PARITY_TIMES:
            parity.append(sample)
        rows.append(row)
        shoulders.append(shoulder)
        if row['time_s'] in (0., .5, 1., 1.5, 2.):
            print(f'{row["time_s"]:g}s six pads={row["patch_pass"]}, clearance={row["equipment_pass"]}, '
                  f'shoulder={shoulder["passed"]}, opposed={len(shoulder["newly_opposed_faces"])}', flush=True)
    for name, face_ids in shared.items():
        ids = np.array(sorted(face_ids), dtype=int)
        groups = connected_contact_faces(field.tri[ids], field.weld, np.ones(len(ids), bool))
        shared[name] = ids[groups[0]].tolist() if groups else []
    patches = all(row['patch_pass'] for row in rows) and min(map(len, shared.values())) >= MINIMUM_PATCH_FACES
    clearance = all(row['equipment_pass'] for row in rows)
    folds = all(row['elbow_material']['added_fold_pass'] for row in rows)
    strain = all(row['strain_pass'] for row in rows)
    clear = all(row['crossings_pass'] for row in rows)
    opposed = all(not row['elbow_material']['newly_opposed_faces'] for row in rows)
    seam = max(row['added_seam_m'] for row in rows)
    old_fold = source['elbow_fold_relaxation']
    dense, dense_shoulder = audit.dense(old_fold['between_keys']['readings'])
    between = dict(old_fold['between_keys'], **dense)
    shoulder_pass = (all(item['passed'] and not item['newly_opposed_faces'] for item in shoulders)
                     and all(item['passed'] for item in dense_shoulder))
    deformation = folds and strain and clear and opposed and seam < POSE_TOLERANCE and between['passed'] and shoulder_pass
    loop = candidate.clip.world(0.) == candidate.clip.world(DURATION_S) and np.array_equal(
        candidate.posed(0.), candidate.posed(DURATION_S))
    if not loop:
        raise ValueError('The shoulder transport opened the curl loop')
    trajectory = np.array([row['lateral_tool_m'] for row in shoulders])
    earlier = np.array([row['dumbbell_m'] for row in source['measurements']]) @ lateral
    geometry = dict(source, glb_sha256=sha(path), motion_sha256=motion_hash, custody=custody,
                    measurements=rows, deformation_pass=deformation, contact_pass=deformation and patches and clearance,
                    all_six_patches_pass=patches, equipment_clearance_pass=clearance, shared_patch_faces=shared,
                    elbow_material=dict(source['elbow_material'], added_fold_pass=folds, strain_pass=strain,
                                        crossings_pass=clear, no_new_opposed_corners=opposed),
                    elbow_fold_relaxation=dict(old_fold, added_seam_m=seam, seam_pass=seam < POSE_TOLERANCE,
                                               between_keys=between),
                    shoulder_transport=dict(motion['shoulder_transport'], anchors=fits, passed=shoulder_pass,
                                            readings=shoulders, between_keys=dense_shoulder,
                                            source_lateral_span_m=float(np.ptp(earlier)),
                                            lateral_span_m=float(np.ptp(trajectory))))
    write_json(folder / 'geometry.json', geometry)
    shutil.copytree(SOURCE / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'rig-calibration.json'):
        shutil.copyfile(SOURCE / name, folder / name)
    save(folder / 'control.glb', held_document(model, 1., 'Dumbbell'), model.b)
    manifest = read(SOURCE / 'manifest.json')
    control, moving = manifest['cases']
    control.update(sha256=sha(folder / 'control.glb'), name='Sealed profile curl before the shoulder path change')
    moving.update(sha256=sha(path), name='Seated curl with a narrower shoulder path',
                  notes='Right-arm trajectory diagnostic with preserved elbow, wrist and grip.',
                  **full_rep_camera(parity, audit.tool, fx.shaft.faces))
    moving['animation']['geometryPassed'] = deformation
    manifest['geometry_sha256'] = sha(folder / 'geometry.json')
    write_json(folder / 'manifest.json', manifest)
    static, world, points = decode_static(*load(folder / 'control.glb'))
    samples = [(control, [(0., {i: np.asarray(matrix) for i, matrix in world.items()}, points)]), (moving, parity)]
    base = SimpleNamespace(base={'data': model.data}, eq=static.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, entry, case_samples, base) for entry, case_samples in samples]))
    print(f'{run}: seated pads={patches}, equipment={clearance}, shoulder={shoulder_pass}, arm={deformation}, '
          f'medial span={np.ptp(trajectory)*1000:.3f}mm. Exercise BLOCKED. GLB {sha(path)}', flush=True)
    return 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(build(parser.parse_args().run))
