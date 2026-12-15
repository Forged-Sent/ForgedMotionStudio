"""Export and measure bounded one-hand candidates on the original MPFB skin."""
import argparse
from copy import deepcopy
import json
import re
import subprocess

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation, sha
from hand_contact_fit import minimum_clearance_lift
from hand_contact_geometry import closest_surface
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_deformation_lab import unit
from hand_grip_rig import DIGITS, GRIP_PRESETS, HandRig, axial_angle, solve_wrist
from hand_grip_transport import rigid_frame
from hand_lab_validate import self_crossings
from hand_rigid_placement import extrusion, feasible_shifts, shaft_polygon
from hand_transverse_grip import CONTACT_BANDS, connected_patch
from head_support_validate import convex_components, crossings, equipment_triangles, penetration_depth, surface_gap
from heatsy_gltf import load, save


ATHLETE = ROOT / 'outputs/realistic-athlete/wrist-cycle001'
EQUIPMENT = ROOT / 'outputs/equipment-library/dumbbell.glb'
PRIOR = ROOT / 'outputs/hand-capabilities/index-pad-corrective-reviewed'
REFERENCE = ROOT / 'reference-library/packets'
NOTICE = ROOT / 'docs/research/HANDHOLD-MIT.txt'
HANDHOLD = '270b74ee4d5c64f8e7d7ac19aea760115d3aba59'
PINS = {
    ATHLETE/'open-neutral.glb': 'f7bccfb7b8425c3da7975ffba90c32b8fce675beacb92fd4d9ab053d0156f036',
    ATHLETE/'open-relaxed.glb': '57304739e08b0af931eb1a13f3cf25d2654965ebcd394a4d8af8ef4bee79814e',
    EQUIPMENT: 'eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d',
    PRIOR/'index-candidate.glb': '8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70',
    PRIOR/'validation.json': '9d8585aeec3cc0a9475bb1b6999f1dfeac49a9aae7d13cccd93ed0b9db0ad489',
    NOTICE: 'f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563',
}
SOURCE_FILES = ('studio/hand_grip_study.py', 'studio/hand_grip_rig.py', 'studio/handhold_grip.ts',
                'studio/handhold_grip.mjs', 'studio/hand_relaxed.py', 'studio/hand_transverse_grip.py',
                'studio/hand_contact_geometry.py', 'studio/hand_contact_fit.py', 'studio/hand_rigid_placement.py',
                'studio/head_support_validate.py', 'studio/hand_cycle_validate.py', 'studio/hand_lab_validate.py',
                'studio/hand_capabilities_validate.py', 'studio/hand_review_evidence.mjs',
                'studio/hand-capabilities.html', 'studio/hand_capabilities_capture.mjs',
                'studio/heatsy_gltf.py', 'pipeline/qa_glb.py')
NOTICE_NAMES = ('MPFB-LICENSE.md', 'MPFB-ASSETS-CC0.md', 'MPFB-CODE-GPL3.md',
                'OPENGYM-MIT.txt', 'THREE-LICENSE.txt')
PARTS = ('head-negative', 'shaft', 'head-positive')
SAMPLE_TIME = 0.
DEFORMATION_REGIONS = ('hand', 'thumb_web', 'wrist_boundary', 'forearm')
POSES = {'neutral': 'NEUTRAL_CARRY', 'supinated': 'SUPINATED_DUMBBELL_CURL'}
FRACTIONS = (.25, .5, .75, 1.)
REVIEW_PROFILE = 'fms-named-grip-study/1'


def write_json(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def run_path(run):
    if not re.fullmatch(r'named-grip-[a-z0-9]+(?:-[a-z0-9]+)*', run):
        raise ValueError('Use a fresh named-grip-* run name')
    return output_path(run)


def input_records():
    records = [fingerprint(path) for path in PINS]
    if any(PINS[ROOT/row['path']] != row['sha256'] for row in records):
        raise ValueError('An exact athlete, equipment, approval record or license pin changed')
    files = (ATHLETE/'build.json', ATHLETE/'geometry-review.json',
             *(REFERENCE/f'{name}.md' for name in ('standing-single-arm-dumbbell-supinated-biceps-curl',
                                                  'farmers-carry-two-dumbbells', 'high-bar-barbell-back-squat')),
             *(ROOT/name for name in SOURCE_FILES))
    project_mit = EQUIPMENT.parent/'licenses/PROJECT-MIT.txt'
    if project_mit.read_bytes() != (ROOT/'LICENSE').read_bytes():
        raise ValueError('Original equipment MIT notice changed')
    records.append(fingerprint(project_mit))
    notices = {'HANDHOLD-MIT.txt': NOTICE.read_bytes(), 'PROJECT-MIT.txt': project_mit.read_bytes()}
    for name in NOTICE_NAMES:
        path = ATHLETE/'licenses'/name
        canonical = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        data = path.read_bytes()
        if data != canonical.read_bytes():
            raise ValueError('Original notice changed: ' + name)
        notices[name] = data
        records.extend((fingerprint(path), fingerprint(canonical)))
    return records + [fingerprint(p) for p in files], notices


def snapshot(clip, rotations):
    result = deepcopy(clip.gltf)
    result.pop('animations')
    nodes = result['nodes']
    selected = {clip.by_name[name]: value for name, value in rotations.items()}
    for i in clip.tracks.keys() | selected.keys():
        t, q, s = clip.local(i, SAMPLE_TIME)
        nodes[i].update(translation=list(t), rotation=list(selected.get(i, q)), scale=list(s))
    return result


def append_dumbbell(document, binary, implement, implement_binary, matrix):
    """Append the catalog's self-contained mesh, retaining its vertex and material bytes."""
    if (implement['nodes'] != [{'mesh': 0, 'name': 'Dumbbell'}] or len(implement['meshes']) != 1 or
            any(implement.get(k) for k in ('animations', 'skins', 'extensionsUsed', 'textures')) or
            'Dumbbell' in {node['name'] for node in document['nodes']}):
        raise ValueError('Expected the standalone dumbbell and an equipment-free athlete')
    binary = bytearray(binary)
    binary.extend(b'\0' * (-len(binary) % 4))
    offset = len(binary)
    binary.extend(implement_binary)
    views = len(document['bufferViews'])
    for view in implement['bufferViews']:
        if view['buffer'] != 0:
            raise ValueError('Expected one embedded dumbbell buffer')
        document['bufferViews'].append({**view, 'byteOffset': offset + view.get('byteOffset', 0)})
    accessors = len(document['accessors'])
    for accessor in implement['accessors']:
        if 'sparse' in accessor:
            raise ValueError('Unexpected sparse equipment geometry')
        document['accessors'].append({**accessor, 'bufferView': views + accessor['bufferView']})
    materials = len(document['materials'])
    document['materials'].extend(deepcopy(implement['materials']))
    mesh, = deepcopy(implement['meshes'])
    for primitive in mesh['primitives']:
        primitive['attributes'] = {name: i + accessors for name, i in primitive['attributes'].items()}
        primitive['indices'] += accessors
        primitive['material'] += materials
    node = dict(name='Dumbbell', mesh=len(document['meshes']), translation=matrix[:3, 3].tolist(),
                rotation=Rotation.from_matrix(matrix[:3, :3]).as_quat().tolist())
    document['meshes'].append(mesh)
    document['scenes'][document.get('scene', 0)]['nodes'].append(len(document['nodes']))
    document['nodes'].append(node)
    document['buffers'][0]['byteLength'] = len(binary)
    return binary


def local_axes(rig):
    return np.column_stack((rig.frame['across'], rig.frame['normal'],
                            np.cross(rig.frame['across'], rig.frame['normal'])))


def opened_angles(rig):
    return {name: np.array([item['open'] for item in axes]) for f in rig.fingers.values()
            for name, axes in zip(f['names'], f['dofs'], strict=True)}


class SkinRegions:
    def __init__(self, data, rig):
        self.rig = rig
        self.tri = data['tri']
        rest = data['attributes']['POSITION']
        self.weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)[1]
        regions = masks(data, rig.side)
        self.deformation = {k: prepare_deformation(rest, self.tri, regions[k]) for k in DEFORMATION_REGIONS}
        self.hand_faces = self.tri[regions['hand'][self.tri].all(axis=1)]
        self.arm_faces = self.tri[(regions['hand'] | regions['forearm'] | regions['wrist_boundary'])[self.tri].all(axis=1)]
        palm = rig.points[self.tri]
        oriented = np.cross(palm[:, 1] - palm[:, 0], palm[:, 2] - palm[:, 0])
        size = np.linalg.norm(oriented, axis=1)
        outward = oriented / np.maximum(size[:, None], 1e-20)
        self.pads = {'palm': np.flatnonzero(regions['palm'][self.tri].all(axis=1) & (outward @ rig.frame['normal'] > .5))}
        for label, names in rig.chains.items():
            tip = np.asarray(rig.fingers[label]['tip'])
            pivot = rig.pivot(names[-1])
            terminal = unit(tip - pivot)
            length = np.linalg.norm(tip - pivot)
            along = (rig.points - pivot) @ terminal
            eligible = (rig.joint_mass[names[-1]] > .65) & (along > .1 * length) & (along < 1.03 * length)
            hint = rig.frame['normal'] - rig.frame['across'] if label == 'thumb' else rig.frame['normal']
            hint = unit(hint - (hint @ terminal) * terminal)
            self.pads[label] = np.flatnonzero(eligible[self.tri].all(axis=1) & (outward @ hint > .45))
        if any(len(ids) < 3 for ids in self.pads.values()):
            raise ValueError('No resolvable palm or distal pad faces on ' + rig.side)

    def model(self):
        rig = self.rig
        normal, across = rig.frame['normal'], rig.frame['across']
        palm = rig.points[np.unique(self.tri[self.pads['palm']])]
        center = palm.mean(axis=0)
        spheres = []
        for midpoint in np.quantile(palm @ across, [.25, .50, .75]):
            nearby = palm[np.abs(palm @ across - midpoint) < .008]
            crown = nearby[np.argmax(nearby @ normal)]
            sphere_center = crown - normal * .010
            spheres.append(dict(center=sphere_center.tolist(), radius=.008))
        return rig.model(center, spheres)

    def shape(self, points):
        return {key: measure_deformation(points, prepared) for key, prepared in self.deformation.items()}


def place_implement(rig, wrist, posed, regions, parts):
    """Seat the actual shaft at the palm, recording obstructions without moving the wrist."""
    axes = wrist[:3, :3] @ local_axes(rig)
    roots = np.array([rig.pivot(rig.chains[name][0]) for name in DIGITS[1:]])
    station = roots.mean(axis=0) - .012 * rig.frame['up']
    origin = wrist[:3, 3] + wrist[:3, :3] @ station
    local = (posed - origin) @ axes
    head_lo, shaft, head_hi = map(extrusion, parts)
    half = min(-head_lo['right'], head_hi['left'])
    travel = (-.015, .015)
    dx = max(abs(head_lo['left']), abs(head_hi['right'])) + travel[1] + .002
    radius = max(head_lo['radius'], head_hi['radius'])
    near = local[(np.abs(local[:, 0]) < dx) & (np.abs(local[:, 2]) < radius + .002)]
    # Seat on the chosen palm surface. Projecting until the open thumb clears
    # would move the shaft out of the grip pocket by several centimetres.
    palm = local[np.unique(regions.tri[regions.pads['palm']])]
    lift = minimum_clearance_lift(palm, (parts[1],), [0, 1, 0], clearance=.0006, maximum=.060)
    if lift is None:
        raise ValueError('No bounded shaft placement')
    clear = feasible_shifts(near - [0., lift, 0.], [head_lo, shaft, head_hi], travel, clearance=.0003)
    slide = 0.
    if clear:
        best = min(clear, key=lambda interval: abs(np.clip(0., *interval)))
        inset = min(.0005, (best[1] - best[0]) / 2)
        slide = float(np.clip(0., best[0] + inset, best[1] - inset))
    transform = np.eye(4)
    transform[:3, :3], transform[:3, 3] = axes, origin + axes @ [slide, lift, 0.]
    return transform, dict(exposed_half_m=half, slide_m=slide, lift_m=lift, clear_intervals_m=clear,
                           open_placement='CLEAR VERTICES' if clear else 'OBSTRUCTED',
                           open_skin_shaft_clear_lift_m=minimum_clearance_lift(near, (parts[1],), [0, 1, 0],
                                                                            maximum=.1))


def measure(points, regions, world_equipment, parts, exposed_half):
    local = (points - world_equipment[:3, 3]) @ world_equipment[:3, :3]
    tri = regions.tri
    shape = regions.shape(points)
    shaft = parts[1]['triangles']
    polygon = shaft_polygon(shaft)
    pad_report = {}
    for name, ids in regions.pads.items():
        faces = local[tri[ids]]
        patch = connected_patch(tri, ids, regions.weld, points, local, polygon, exposed_half, CONTACT_BANDS[name])
        patch['closest_shaft'] = closest_surface(faces, shaft)
        patch['head_gaps_m'] = {part: float(surface_gap(faces, parts[i]['triangles']))
                               for i, part in ((0, PARTS[0]), (2, PARTS[2]))}
        pad_report[name] = patch
    bodies = local[tri]
    contact = {}
    for name, part in zip(PARTS, parts, strict=True):
        depth = penetration_depth(local, [part])
        vertex = int(depth.argmax())
        contact[name] = dict(vertex_penetration_m=float(depth[vertex]),
                             deepest_vertex=vertex if depth[vertex] > 0 else None,
                             vertices_inside=int((depth > 1e-6).sum()),
                             crossings=crossings(bodies, part['triangles']),
                             shaft_or_head_surface_gap_m=bounded_surface_gap(bodies, part['triangles']))
    hand_cross = self_crossings(points, regions.hand_faces, regions.weld)
    arm_cross = self_crossings(points, regions.arm_faces, regions.weld)
    checks = dict(all_required_patches=all(row['passed'] for row in pad_report.values()),
                  equipment_clear=all(row['vertex_penetration_m'] <= 1e-6 and
                                      row['crossings']['proper_triangle_crossing_pairs'] == 0
                                      for row in contact.values()),
                  deformation=all(row['passed'] for row in shape.values()),
                  hand_crossings=hand_cross['proper'] == 0, arm_crossings=arm_cross['margin'] == 0)
    return dict(checks=checks, pads=pad_report, equipment=contact, deformation=shape,
                hand_self_crossings=hand_cross, arm_self_crossings=arm_cross)


def bounded_surface_gap(body_triangles, part):
    # A gap to a subset is an upper bound. Discard only pairs whose AABBs are
    # farther apart than that bound before the existing exact triangle query.
    box_min, box_max = part.min(axis=(0, 1)), part.max(axis=(0, 1))
    offset = np.maximum(0., np.maximum(box_min - body_triangles.max(axis=1), body_triangles.min(axis=1) - box_max))
    lower = np.linalg.norm(offset, axis=1)
    upper = surface_gap(body_triangles[np.argsort(lower, kind='stable')[:32]], part)
    return float(surface_gap(body_triangles[lower <= upper + 1e-10], part))


def solver_targets(clip, data, parts):
    source = clip.world(SAMPLE_TIME)
    hands, targets, cases = {}, [], {}
    for side in ('R', 'L'):
        rig = HandRig.from_skin(clip, data, side)
        regions = SkinRegions(data, rig)
        hands[side] = regions.model()
        opened = opened_angles(rig)
        for label, preset in POSES.items():
            identifier = f'{side.lower()}-{label}'
            palm = [-1 if side == 'L' else 1, 0, 0] if GRIP_PRESETS[preset].palm_target == 'inward' else [0, 0, 1]
            origin = np.asarray(source[clip.by_name[rig.wrist]])[:3, 3]
            pole = np.asarray(source[clip.by_name[rig.arm[1]]])[:3, 3]
            # Give both 110 mm heads an off-thigh test station. This pose is
            # intentionally synthetic and used only for the static hand audit.
            wrist_target = origin + [.045 if side == 'L' else -.045, .023, 0.]
            solved = solve_wrist(clip, source, rig, wrist_target, palm, pole)
            if solved.status != 'REACHABLE':
                raise ValueError(f'{identifier} wrist: {solved.reason}')
            control = snapshot(clip, {**solved.rotations, **rig.rotations(opened)})
            actual = rigid_frame(Clip(control, clip.blob).world(0.)[clip.by_name[rig.wrist]])
            np.testing.assert_allclose(actual, solved.wrist_world, rtol=0, atol=1e-6)
            points = posed_vertices(data, Clip(control, clip.blob).world(0.))
            equipment, placement = place_implement(rig, actual, points, regions, parts)
            wrist_in_equipment = np.linalg.solve(equipment, actual)
            shaft = parts[1]['triangles'].reshape(-1, 3)
            # The verified shaft is a polygonal extrusion along X. This point
            # lies on its palmar-facing crown in the middle of the exposed span.
            crown = shaft[shaft[:, 1] <= shaft[:, 1].min() + 1e-8, 1:].mean(axis=0)
            targets.append(dict(id=identifier, side=side, equipment_from_wrist=wrist_in_equipment.tolist(),
                                grip_point=[0., *crown], grip_normal=[0., -1., 0.],
                                gravity=(equipment[:3, :3].T @ [0., -1., 0.]).tolist()))
            cases[identifier] = dict(rig=rig, regions=regions, opened=opened, wrist=solved, preset=preset,
                                     palm_target=palm, position_target=wrist_target.tolist(), control=control,
                                     equipment=equipment, placement=placement)
    return hands, targets, cases


def palm_faces(points, regions, matrix, polygon, half):
    local = (points - matrix[:3, 3]) @ matrix[:3, :3]
    return set(connected_patch(regions.tri, regions.pads['palm'], regions.weld, points, local,
                               polygon, half, CONTACT_BANDS['palm'])['patch_faces'])


def influencing_rotations(data, rig, face_ids, active):
    """Recover every active finger ancestor of the exact threatened vertices."""
    vertices = np.unique(data['tri'][sorted(face_ids)])
    attrs = data['attributes']
    slots = np.unique(attrs['JOINTS_0'][vertices][attrs['WEIGHTS_0'][vertices] > 0])
    names = set()
    for slot in slots:
        name = data['names'][slot]
        while name in rig.joints:
            if name in active:
                names.add(name)
            name = rig.joints[name]['parent']
    return sorted(names)


def select_candidate(clip, data, item, angles, shaft):
    """Screen one bounded solver direction and keep supported palm faces fixed."""
    rig, opened = item['rig'], item['opened']
    regions, matrix = item['regions'], item['equipment']
    half, polygon = item['placement']['exposed_half_m'], shaft_polygon(shaft)
    open_points = posed_vertices(data, Clip(item['control'], clip.blob).world(0.))
    original = palm_faces(open_points, regions, matrix, polygon, half)

    def evaluate(trial):
        local_rotations = rig.rotations(trial)
        document = snapshot(clip, {**item['wrist'].rotations, **local_rotations})
        points = posed_vertices(data, Clip(document, clip.blob).world(0.))
        return local_rotations, points, original - palm_faces(points, regions, matrix, polygon, half)

    rows, selected, rotations = [], 0., rig.rotations(opened)
    for amount in FRACTIONS:
        trial = {name: opened[name] + amount * (np.asarray(angles[name]) - opened[name]) for name in opened}
        trial_rotations, points, lost = evaluate(trial)
        threatened = sorted(lost)
        locked = influencing_rotations(data, rig, lost, trial) if lost else []
        if locked:
            trial_rotations, points, lost = evaluate({**trial, **{name: opened[name] for name in locked}})
        shape = regions.shape(points)
        intersections = self_crossings(points, regions.hand_faces, regions.weld)
        passed = all(shape[k]['passed'] for k in ('hand', 'thumb_web', 'wrist_boundary')) and intersections['proper'] == 0
        rows.append(dict(amount=amount, hand_shape_pass=passed, deformation=shape,
                         hand_crossings=intersections['proper'], threatened_palm_faces=threatened,
                         locked_joints=locked, lost_palm_faces=sorted(lost)))
        if not passed or lost:
            break
        selected, rotations = amount, trial_rotations
    return selected, rotations, rows


def solver_parity(clip, item, candidate, angles):
    rig = item['rig']
    if candidate['wrist'] != rig.wrist or set(candidate['joints']) != {rig.wrist, *angles}:
        raise ValueError('Solver returned the wrong rig joints')
    full = snapshot(clip, {**item['wrist'].rotations, **rig.rotations(angles)})
    world = Clip(full, clip.blob).world(0.)
    errors = []
    for name, row in candidate['joints'].items():
        bind = rig.joints[name]['wrist_from_joint']
        solved = np.asarray(row['equipment_from_posed_bind']).reshape(4, 4).T
        expected = item['equipment'] @ solved @ bind
        errors.append(float(np.max(abs(np.asarray(world[clip.by_name[name]]) - expected))))
    if not np.isfinite(errors).all() or max(errors) > 1e-6:
        raise ValueError('Handhold and MPFB forward kinematics disagree')
    return max(errors)


def camera_case(path, document, blob, item, points):
    w = Clip(document, blob).world(0.)
    rig, solved = item['rig'], item['wrist']
    wrist = solved.wrist_world
    frame = {label: wrist[:3, :3] @ rig.frame[key] for label, key in (
        ('longitudinal', 'up'), ('normal', 'normal'), ('across', 'across'))}
    position = wrist[:3, 3]
    focus = position + .09 * frame['longitudinal'] + .012 * frame['normal']
    points.astype('<f4').tofile(path.with_name(path.stem + '-surface.f32'))
    return dict(id=path.stem, name=path.stem.replace('-', ' ').capitalize(), glb=path.name,
                sha256=sha(path), hand_side=rig.side, preset=item['preset'], focus=focus.tolist(),
                handFrame={k: v.tolist() for k, v in frame.items()},
                fingerFocus=(focus + .032 * frame['longitudinal']).tolist(), wristFocus=position.tolist(),
                contextFocus=(position - .040 * frame['longitudinal']).tolist(), contextDistance=.85,
                expectedPositions={n['name']: list(w[i][j][3] for j in range(3)) for i, n in enumerate(document['nodes'])})


def calibration(cases, data):
    rigs = {item['rig'].side: item['rig'] for item in cases.values()}
    sides = {}
    for side, rig in rigs.items():
        roles = dict(zip(('upper_arm', 'elbow', 'forearm_twist', 'wrist'), rig.arm, strict=True))
        for name, chain in rig.chains.items():
            roles[name] = dict(zip(('CMC', 'MCP', 'IP') if name == 'thumb' else ('MCP', 'PIP', 'DIP'), chain, strict=True))
        sides[side] = dict(roles=roles, metacarpals=rig.metacarpals,
                           palm_frame={name: axis.tolist() for name, axis in rig.frame.items()},
                           joints={name: dict(node=row['node'], skin_slot=data['names'].index(name), parent=row['parent'],
                                              wrist_from_joint=row['wrist_from_joint'].tolist(),
                                              neutral_quaternion_xyzw=row['neutral'].as_quat().tolist())
                                   for name, row in rig.joints.items()})
    return dict(schema='fms-mpfb-grip-calibration/1', source=fingerprint(ATHLETE/'open-neutral.glb'), sides=sides)


def produce(run):
    inputs, notices = input_records()
    folder = run_path(run)
    g, b = load(ATHLETE/'open-neutral.glb')
    clip, data = Clip(g, b), body(g, b)
    eq, eb = load(EQUIPMENT)
    triangles = equipment_triangles(eq, eb)
    parts = sorted(convex_components(triangles), key=lambda part: part['center'][0])
    hands, targets, cases = solver_targets(clip, data, parts)
    folder.mkdir()
    for name, payload in notices.items():
        (folder/'licenses').mkdir(exist_ok=True)
        (folder/'licenses'/name).write_bytes(payload)
    (folder/'ATTRIBUTION.md').write_bytes((ATHLETE/'ATTRIBUTION.md').read_bytes() + (
        '\nThe unchanged Studio dumbbell is MIT-licensed OpenGym-derived procedural geometry. '
        'Candidates use Handhold (Copyright (c) 2026 Handhold contributors, MIT) as an offline solver. '
        'The poses are synthetic static diagnostics. Human appearance and movement review are pending.\n').encode())
    request = folder/'solver-input.json'
    positions, indices = np.unique(triangles.reshape(-1, 3).astype('<f4'), axis=0, return_inverse=True)
    write_json(request, dict(schema='fms-handhold-targets/1', hands=hands, targets=targets,
                            equipment=dict(positions=positions.ravel().tolist(), indices=indices.tolist(),
                                           id='dumbbell', asset=fingerprint(EQUIPMENT), scale=1.),
                            source=fingerprint(ATHLETE/'open-neutral.glb')))
    rig_path = folder/'rig-calibration.json'
    write_json(rig_path, calibration(cases, data))
    subprocess.run(['node', 'studio/handhold_grip.mjs', run], cwd=ROOT, check=True)
    result_file = folder/'solver-output.json'
    result = json.loads(result_file.read_bytes())
    if (result['revision'] != HANDHOLD or result['license_sha256'] != PINS[NOTICE] or
            result['input_sha256'] != sha(request) or [row['id'] for row in result['cases']] != list(cases)):
        raise ValueError('Solver response does not bind the expected request, license and cases')
    validation, manifest, poses = [], [], {}
    for candidate in result['cases']:
        identifier = candidate['id']
        item = cases[identifier]
        rig, regions = item['rig'], item['regions']
        if candidate['side'] != rig.side:
            raise ValueError('Solver response side changed')
        if candidate['status'] != 'CANDIDATE':
            raise ValueError('No bounded Handhold endpoint for ' + identifier)
        angles = {name: row['angles'] for name, row in candidate['joints'].items() if name != rig.wrist}
        parity = solver_parity(clip, item, candidate, angles)
        amount, rotations, screening = select_candidate(clip, data, item, angles, parts[1]['triangles'])
        poses[identifier] = dict(side=rig.side, preset=item['preset'], wrist=rig.wrist, arm=list(rig.arm),
                                 metacarpals=list(rig.metacarpals), wrist_target=item['wrist'].measurements,
                                 palm_target_world=item['palm_target'], wrist_position_target_m=item['position_target'],
                                 placement=item['placement'],
                                 world_from_equipment=item['equipment'].tolist(),
                                 solver_matrix_error=parity, candidate_fraction=amount,
                                 rotations_xyzw={n: q.tolist() for n, q in {**item['wrist'].rotations, **rotations}.items()},
                                 proxy=candidate['proxy'], articulation_screen=screening)
        print(identifier, 'closure', amount, 'joint matrix error', parity, flush=True)
        original_palm = set()
        for label, document in (('open', item['control']), ('candidate', snapshot(clip, {**item['wrist'].rotations, **rotations}))):
            binary = append_dumbbell(document, b, eq, eb, item['equipment'])
            path = folder/f'{identifier}-{label}.glb'
            save(path, document, binary)
            exported, exported_bin = load(path)
            loaded_skin = body(exported, exported_bin)
            preservation(loaded_skin, data)
            np.testing.assert_array_equal(equipment_triangles(exported, exported_bin), triangles)
            loaded = Clip(exported, exported_bin)
            world = loaded.world(0.)
            eq_world = np.asarray(world[loaded.by_name['Dumbbell']])
            decoded_wrist = np.asarray(world[loaded.by_name[rig.wrist]])
            np.testing.assert_allclose(eq_world, item['equipment'], rtol=0, atol=1e-7)
            np.testing.assert_allclose(decoded_wrist, item['wrist'].wrist_world, rtol=0, atol=1e-6)
            np.testing.assert_array_equal(loaded.local(loaded.by_name[rig.wrist], 0.)[1], rig.wrist_rest.as_quat())
            wrist_roll_error = np.rad2deg(abs(axial_angle(decoded_wrist[:3, :3] @ rig.frame['normal'],
                                                         item['palm_target'], item['wrist'].measurements['terminal_axis_world'])))
            points = posed_vertices(loaded_skin, world)
            metrics = measure(points, regions, eq_world, parts, item['placement']['exposed_half_m'])
            palm_faces = set(metrics['pads']['palm']['patch_faces'])
            if label == 'open':
                original_palm = palm_faces
            else:
                metrics['checks']['retained_control_palm'] = original_palm.issubset(palm_faces)
                metrics['lost_control_palm_faces'] = sorted(original_palm - palm_faces)
            row = camera_case(path, exported, exported_bin, item, points)
            row.update(notes='Fixed one-hand engineering target. Inspect real shaft patches, head clearance and deformation in validation.json.')
            manifest.append(row)
            technical = label == 'candidate' and amount > 0 and all(metrics['checks'].values())
            validation.append(dict(id=path.stem, glb_sha256=row['sha256'],
                                   technical_pass=technical, status='PASS' if technical else 'BLOCKED',
                                   projected_palm_error_deg=float(wrist_roll_error), **metrics))
    for row in inputs:
        verify_file(row, ROOT)
    pose_path = folder/'poses.json'
    write_json(pose_path, poses)
    evidence = {p.relative_to(folder).as_posix(): sha(p) for p in (
        request, result_file, rig_path, pose_path, folder/'ATTRIBUTION.md', *(folder/'licenses'/name for name in notices))}
    manifest_path = folder/'manifest.json'
    write_json(manifest_path, dict(schema='hand-capabilities/1', cases=manifest, cameraDistance=.53,
                                   contactDistance=.33, bilateral_allowed=False,
                                   source_sample_time_s=SAMPLE_TIME, scope='static engineering candidates',
                                   inputs=inputs, review_profile=REVIEW_PROFILE, grip_evidence=evidence,
                                   handhold_revision=HANDHOLD, human_approval='PENDING'))
    validation_path = folder/'validation.json'
    write_json(validation_path, dict(schema='hand-capabilities-validation/1', status='PARTIAL',
                                     manifest_sha256=sha(manifest_path), cases=validation,
                                     motion='NOT VERIFIED', human_review='PENDING', public_ready=False))
    write_json(folder/'grip-review-receipt.json', dict(schema=REVIEW_PROFILE, manifest_sha256=sha(manifest_path),
                                                     validation_sha256=sha(validation_path)))
    return folder


def verify(run):
    folder = run_path(run)
    try:
        manifest_file = folder/'manifest.json'
        manifest = json.loads(manifest_file.read_bytes())
        validation_file = folder/'validation.json'
        validation = json.loads(validation_file.read_bytes())
        receipt = json.loads((folder/'grip-review-receipt.json').read_bytes())
        if (manifest['review_profile'] != REVIEW_PROFILE or validation['status'] != 'PARTIAL' or
                validation['manifest_sha256'] != sha(manifest_file) or
                receipt != dict(schema=REVIEW_PROFILE, manifest_sha256=sha(manifest_file),
                                validation_sha256=sha(validation_file))):
            raise ValueError('Stale manifest, validation or receipt')
        for item in manifest['inputs']:
            verify_file(item, ROOT)
        for name, digest in manifest['grip_evidence'].items():
            verify_file(dict(path=name, sha256=digest), folder)
        rows = {case['id']: case for case in validation['cases']}
        for case in manifest['cases']:
            name = case['glb']
            if name != case['id'] + '.glb' or sha(folder/name) != case['sha256'] or rows[case['id']]['glb_sha256'] != case['sha256']:
                raise ValueError('Changed case ' + name)
        return dict(status=validation['status'], scope=manifest['scope'], cases=len(manifest['cases']))
    except (OSError, ValueError, TypeError, KeyError) as error:
        return dict(status='NOT VERIFIED', reason=str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if not args.verify:
        print(produce(args.run))
    status = verify(args.run)
    print(json.dumps(status))
    raise SystemExit({'PARTIAL': 2, 'NOT VERIFIED': 1}[status['status']])


if __name__ == '__main__':
    main()
