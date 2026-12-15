"""One static MPFB palm-up grip at a reference-defined transverse station."""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import json
import shutil

import numpy as np
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import masks, posed_vertices, preservation, trs
from hand_contact_alignment import SOURCE, SOURCE_HASH, case_data, frame, quaternion
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_index_feasibility import pad_witness, write_json
from hand_lab_validate import LabClip, self_crossings
from hand_rigid_placement import (connected_contact_faces, extrusion, feasible_shifts,
                                  patch_samples, shaft_polygon, triangle_normals)
from hand_thumb_opposition import ThumbRig
from head_support_validate import (convex_components, crossings, equipment_triangles,
                                   penetration_depth, surface_gap)
from heatsy_gltf import save


BARE = output_path('deform-opposition-refinement-01') / 'cycle-native.glb'
BARE_SHA = '7571364327e8d53d9b1a29e6d6c357256f588637c22c0b61f4228eef9f084b55'
THUMB_CLEARANCE_TIME = 1.6
FINGERS = ('index', 'middle', 'ring', 'little')
CONTACT_BANDS = dict(palm=.005, thumb=.005, **dict.fromkeys(FINGERS, .002))
POSE_LIMITS = (.5, 2., .1)


def shaft_faces(triangles):
    return np.flatnonzero((abs(triangles[:, :, 0]).max(axis=1) < .076) &
                           (np.ptp(triangles[:, :, 0], axis=1) > .01))


def connected_patch(triangles, face_ids, weld, posed, local, polygon, half, band):
    faces = triangles[face_ids]
    normals, areas = triangle_normals(local[faces])
    distances, opposition, exposed = patch_samples(local[faces], normals, polygon, half)
    qualifies = ((distances <= band) & (opposition <= -.5) & exposed).all(axis=1)
    groups = connected_contact_faces(faces, weld, qualifies)
    largest = groups[0] if groups else []
    return dict(band_m=band, sample_median_m=float(np.median(distances)),
                patch_faces=face_ids[largest].tolist(), patch_area_m2=float(areas[largest].sum()),
                patch_maximum_m=float(distances[largest].max()) if largest else None,
                patch_normal_dot_median=float(np.median(opposition[largest])) if largest else None,
                mean_patch_position_world_m=posed[faces[largest]].mean(axis=(0, 1)).tolist() if largest else None,
                passed=len(largest) >= 3)


@dataclass
class GripScene:
    clip: LabClip
    thumb_rig: ThumbRig
    equipment: dict
    world: dict
    posed: np.ndarray
    frame: dict
    axes: np.ndarray
    center: np.ndarray
    parts: list
    polygon: np.ndarray
    half: float
    face_ids: dict
    edges: tuple
    setup: dict

    @property
    def matrix(self):
        transform = np.eye(4)
        transform[:3, :3], transform[:3, 3] = self.axes, self.center
        return transform


def assemble():
    if digest(BARE) != BARE_SHA or digest(SOURCE) != SOURCE_HASH:
        raise ValueError('The pinned MPFB or dumbbell input changed')
    source = LabClip(BARE)
    source_manifest = json.loads(BARE.with_name('manifest.json').read_bytes())
    row = next(case for case in source_manifest['cases'] if case['glb'] == BARE.name)
    thumb = ThumbRig(source, row)
    diagnostic = thumb.diagnostic
    world = {i: np.asarray(matrix) for i, matrix in source.clip.world(0).items()}
    neutral = posed_vertices(source.data, world)
    hand_frame = frame(dict(clip=source.clip, world=world))
    origin = np.array(hand_frame['origin'])
    joints = np.array([[hand_frame['joint_positions'][f'finger{digit}-{bone}.L'] for bone in (1, 2, 3)]
                       for digit in range(2, 6)])
    # Near the finger roots and horizontal in the supported palm-up reference.
    # The .55 radius setback and 1 mm palm clearance are engineering choices.
    axis = unit((joints[0, 0] - joints[-1, 0]) * [1, 0, 1])
    forward = np.asarray(hand_frame['longitudinal'])
    forward = unit(forward - axis * (forward @ axis))
    volar = np.cross(forward, axis)
    axes = np.column_stack((axis, volar, forward))
    equipment = case_data(SOURCE)
    solids = sorted(convex_components(equipment_triangles(equipment['g'], equipment['b'])),
                    key=lambda part: part['center'][0])
    extrusions = [extrusion(part) for part in solids]
    barrel, head = extrusions[1:]
    half = min(-extrusions[0]['right'], head['left'])
    roots = (joints[:, 0] - origin) @ axes
    station = float(np.median(roots[:, 2]) - .55 * barrel['radius'])
    tri = source.data['tri']
    palm = (neutral[np.unique(tri[diagnostic.palm_faces])] - origin) @ axes
    offset = palm[:, 2] - station
    beneath = abs(offset) < barrel['radius']
    height = float((palm[beneath, 1] + np.sqrt(barrel['radius']**2 - offset[beneath]**2)).max() + .001)
    centered = float((roots[:, 0].max() + roots[:, 0].min()) / 2)
    window = (float(roots[:, 0].max()-half+.003), float(roots[:, 0].min()+half-.003))
    if window[0] >= window[1]:
        raise ValueError('The finger-root row exceeds the exposed barrel')

    # Open MPFB spreads the thumb into the cap. A previously sampled early
    # thumb shape clears the entry without borrowing the bare fist's fingers.
    for i in thumb.nodes:
        world[i] = world[source.clip.parent[i]] @ trs(*source.clip.local(i, THUMB_CLEARANCE_TIME))
    posed = posed_vertices(source.data, world)
    offset = origin + axes @ [0., height, station]
    heads = (extrusions[0], extrusions[-1])
    open_intervals = feasible_shifts((neutral - offset) @ axes, heads, window, clearance=.0003)
    points = (posed - offset) @ axes
    intervals = feasible_shifts(points, heads, window, clearance=.0003)
    slide = float(np.mean(max(intervals, key=lambda pair: pair[1] - pair[0]))) if intervals else centered
    center = offset + slide * axis
    face_ids = dict(palm=diagnostic.palm_faces)
    for name, samples in zip(('thumb', *FINGERS), (thumb.pad, *diagnostic.pads.values())):
        selection = np.isin(diagnostic.weld, diagnostic.weld[samples])
        face_ids[name] = np.flatnonzero(selection[tri].all(axis=1))
        if len(face_ids[name]) < 3:
            raise ValueError('Too few fixed distal tissue faces for ' + name)
    forearm = np.array([hand_frame['joint_positions'][name] for name in ('lowerarm01.L', 'lowerarm02.L', 'wrist.L')])
    projected_heads = np.linalg.norm(points[:, 1:], axis=1) <= head['radius']
    arm = thumb.regions['hand'] | thumb.regions['forearm'] | thumb.regions['wrist_boundary']
    setup = dict(reference_id='ref.fff8fe1c93a7', source_sha256=BARE_SHA, equipment_sha256=SOURCE_HASH,
                 shaft_radius_m=barrel['radius'], exposed_shaft_length_m=2*half,
                 head_radius_m=head['radius'], head_thickness_m=head['right']-head['left'],
                 head_center_distance_m=head['left']+head['right'], mcp_row_projected_width_m=float(np.ptp(roots[:, 0])),
                 palm_patch_projected_width_m=float(np.ptp(palm[:, 0])),
                 preshaped_head_slab_width_m=float(np.ptp(points[projected_heads & arm, 0])),
                 eligible_axial_window_m=window, open_head_clear_intervals_m=open_intervals,
                 preshaped_head_clear_intervals_m=intervals, transverse_slide_m=slide,
                 shaft_station_m=station, shaft_center_height_m=height,
                 thumb_clearance_sample_s=THUMB_CLEARANCE_TIME, wrist_world_m=origin.tolist(),
                 axes_world=axes.tolist(), wrist_frame=hand_frame, forearm_joint_world_m=forearm.tolist(),
                 fingers=dict(zip(FINGERS, [dict(joints_world_m=r.tolist(),
                              segment_lengths_m=np.linalg.norm(np.diff(r, axis=0), axis=1).tolist()) for r in joints])),
                 thumb_opposition_direction_world=(-axis).tolist())
    return GripScene(source, thumb, equipment, world, posed, hand_frame, axes, center, solids,
                     shaft_polygon(solids[1]['triangles']), half, face_ids, diagnostic.prepared, setup)


def rotation_delta(clip, node, phase):
    start = Rotation.from_quat(clip.local(node, 0)[1])
    sampled = Rotation.from_quat(clip.local(node, phase)[1])
    return (start.inv() * sampled).as_rotvec(degrees=True)


def chain_controls(scene, name):
    clip = scene.clip.clip
    digit = 1 if name == 'thumb' else FINGERS.index(name) + 2
    nodes = [clip.by_name[f'finger{digit}-{segment}.L'] for segment in (1, 2, 3)]
    reach = [rotation_delta(clip, node, 3.) for node in nodes]
    if name == 'thumb':
        root, mcp, ip = scene.thumb_rig.axes
        driver = np.zeros((3, 3, 5))
        driver[0, :, :3], driver[1, :, 3], driver[2, :, 4] = root, mcp, ip
        def thumb_coordinates(vectors):
            return np.r_[np.linalg.solve(root, vectors[0]), vectors[1] @ mcp, vectors[2] @ ip]
        initial = thumb_coordinates([rotation_delta(clip, node, THUMB_CLEARANCE_TIME) for node in nodes])
        upper = np.maximum(abs(thumb_coordinates(reach)), abs(initial))
        lower = np.r_[-upper[:3], np.minimum(initial[3:], 0)]
    else:
        driver = np.zeros((3, 3, 3))
        for i, direction in enumerate(reach):
            driver[i, :, i] = unit(direction)
        initial = lower = np.zeros(3)
        upper = np.linalg.norm(reach, axis=1)
    return nodes, driver, initial, list(zip(lower, upper))


class ChainFit:
    """Evaluate the unchanged linear skin for one chain and its mixed boundary."""

    def __init__(self, scene, world, name):
        self.scene = scene
        self.nodes, self.driver, self.initial, self.bounds = chain_controls(scene, name)
        clip = scene.clip.clip
        self.locals = [clip.local(node, 0.) for node in self.nodes]
        self.parent = world[clip.parent[self.nodes[0]]]
        data = scene.clip.data
        attrs = data['attributes']
        slots = [data['joints'].index(node) for node in self.nodes]
        self.binds = data['ibm'][slots]
        mass = np.array([(attrs['WEIGHTS_0'] * (attrs['JOINTS_0'] == slot)).sum(axis=1) for slot in slots]).T
        moved = (mass > 0).any(axis=1)
        edge, length, face, area = scene.edges
        changed_edge = moved[edge].any(axis=1)
        changed_face = moved[face].any(axis=1) & (area > 1e-12)
        edge, self.length = edge[changed_edge], length[changed_edge]
        face, self.area = face[changed_face], area[changed_face]
        patch = data['tri'][scene.face_ids[name]]
        ids = np.unique(np.concatenate((np.flatnonzero(moved), edge.ravel(), face.ravel(), patch.ravel())))
        self.ids = ids
        self.edge, self.faces, self.patch = (np.searchsorted(ids, values) for values in (edge, face, patch))
        self.moved = moved[ids]
        self.mass = mass[ids]
        self.rest = np.c_[attrs['POSITION'][ids], np.ones(len(ids))]
        self.fixed = posed_vertices(data, world)[ids] - self.skin(np.array([world[node] for node in self.nodes]))
        self.parts = [(part['normals'], part['offsets']) for part in scene.parts]
        shaft_normals, shaft_offsets = self.parts[1]
        radial = abs(shaft_normals[:, 0]) < 1e-5
        self.radial_normals, self.radial_offsets = shaft_normals[radial], shaft_offsets[radial]
        self._cached = None

    def skin(self, matrices):
        return np.einsum('vj,jik,vk->vi', self.mass, (matrices @ self.binds)[:, :3], self.rest, optimize=True)

    def transforms(self, angles):
        increments = Rotation.from_rotvec(np.deg2rad(self.driver @ angles))
        parent = self.parent
        matrices, rotations = [], []
        for (translation, initial, scale), increment in zip(self.locals, increments):
            rotation = (Rotation.from_quat(initial) * increment).as_quat()
            rotations.append(rotation)
            parent = parent @ trs(translation, rotation, scale)
            matrices.append(parent)
        return np.array(matrices), rotations

    def fitness(self, angles):
        if self._cached is not None and np.array_equal(self._cached[0], angles):
            return self._cached[1:]
        world, _ = self.transforms(angles)
        points = (self.fixed + self.skin(world) - self.scene.center) @ self.scene.axes
        cost, constraints = self.score(points)
        self._cached = (angles.copy(), cost, constraints)
        return cost, constraints

    def score(self, points):
        pad_faces = points[self.patch]
        pad_normal, _ = triangle_normals(pad_faces)
        center = pad_faces.mean(axis=1)
        planes = center @ self.radial_normals.T - self.radial_offsets
        side = planes.argmax(axis=1)
        signed = planes[np.arange(len(side)), side] * 1000
        alignment = np.sum(pad_normal * self.radial_normals[side], axis=1)
        axial = np.maximum(abs(center[:, 0]) - self.scene.half, 0) * 1000
        cost = float(np.mean((signed - 1.)**2 + (8 * np.maximum(alignment + .5, 0))**2 + axial**2))
        length = np.linalg.norm(points[self.edge[:, 1]] - points[self.edge[:, 0]], axis=1) / self.length
        triangles = points[self.faces]
        area = np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]), axis=1) / (2 * self.area)
        # Small solver margins steer away from tangency, while the existing
        # export gates decide acceptance independently on the full meshes.
        skin = points[self.moved]
        clear = [float((skin @ normal.T - offset).max(axis=1).min()) for normal, offset in self.parts]
        minimum, maximum, min_area = POSE_LIMITS
        constraints = np.array([length.min() - minimum - 2e-5, maximum - length.max() - 2e-5,
                                area.min() - min_area - 2e-5, *[(gap-.0002)*100 for gap in clear]])
        return cost, constraints

    def solve(self):
        chosen, record = solve_bounded(self.fitness, self.initial, self.bounds, 55)
        matrices, rotations = self.transforms(chosen)
        record.update(joints=[self.scene.clip.clip.nodes[node]['name'] for node in self.nodes],
                      axes_local=self.driver.tolist())
        return dict(zip(self.nodes, matrices)), dict(zip(self.nodes, rotations)), record


def solve_bounded(score, initial, bounds, maxiter):
    """Keep the closest admissible iterate from one deterministic start."""
    best = None

    def keep(angles):
        nonlocal best
        cost, constraints = score(angles)
        violation = float(np.maximum(-constraints, 0).max())
        key = (0 if violation < 1e-7 else violation, cost)
        if np.isfinite(cost) and np.isfinite(violation) and (best is None or key < best[0]):
            best = (key, angles.copy(), constraints.copy())

    keep(initial)
    result = minimize(lambda angles: score(angles)[0], initial, method='SLSQP', bounds=bounds,
                      constraints=({'type': 'ineq', 'fun': lambda angles: score(angles)[1]},),
                      callback=keep, options={'maxiter': maxiter, 'ftol': 1e-7, 'eps': 1e-4})
    keep(result.x)
    if best is None:
        raise ValueError('No finite candidate in the bounded grip fit')
    _, chosen, constraints = best
    return chosen, dict(initial_degrees=initial.tolist(), bounds_degrees=np.asarray(bounds).tolist(),
                        selected_degrees=chosen.tolist(), selected_optimizer_constraints=constraints.tolist(),
                        function_evaluations=int(result.nfev), iterations=int(result.nit),
                        solver_success=bool(result.success), termination=str(result.message))


def fit_grip(scene):
    world = dict(scene.world)
    tracks = {}
    records = {}
    for name in (*FINGERS, 'thumb'):
        changed, rotations, records[name] = ChainFit(scene, world, name).solve()
        world.update(changed)
        tracks.update(rotations)
    return world, tracks, records


def refine_fingers(scene, world, tracks, records):
    """Allow one bounded redistribution across mixed adjacent finger skin."""
    chains = [ChainFit(scene, world, name) for name in FINGERS]
    vertices = np.unique(np.concatenate([chain.ids for chain in chains]))
    slots = [np.searchsorted(vertices, chain.ids) for chain in chains]
    baseline = posed_vertices(scene.clip.data, world)[vertices]
    prior_skin = [chain.skin(np.array([world[node] for node in chain.nodes])) for chain in chains]
    initial = np.array([records[name]['selected_degrees'] for name in FINGERS]).ravel()
    bounds = [(max(limits[0], value-15.), min(limits[1], value+15.))
              for limits, value in zip((b for chain in chains for b in chain.bounds), initial)]
    cached = None

    def score(angles):
        nonlocal cached
        if cached is not None and np.array_equal(cached[0], angles):
            return cached[1:]
        positions = baseline.copy()
        for chain, indices, before, setting in zip(chains, slots, prior_skin, angles.reshape(-1, 3)):
            matrices, _ = chain.transforms(setting)
            positions[indices] += chain.skin(matrices) - before
        positions = (positions - scene.center) @ scene.axes
        component_scores = [chain.score(positions[indices]) for chain, indices in zip(chains, slots)]
        cost = float(np.mean([cost for cost, _ in component_scores]))
        constraints = np.concatenate([margin for _, margin in component_scores])
        cached = (angles.copy(), cost, constraints)
        return cost, constraints

    optimum, record = solve_bounded(score, initial, bounds, 65)
    refined_world, refined_tracks = dict(world), dict(tracks)
    for chain, angles in zip(chains, optimum.reshape(-1, 3)):
        matrices, rotations = chain.transforms(angles)
        refined_world.update(zip(chain.nodes, matrices))
        refined_tracks.update(zip(chain.nodes, rotations))
    record['fingers_in_order'] = FINGERS
    return refined_world, refined_tracks, record


def export_static(scene, path, tracks):
    """Freeze TRS and copy live mesh/skin accessors without rebaking geometry."""
    body_doc, body_bin = scene.clip.g, scene.clip.b
    equipment_doc, equipment_bin = scene.equipment['g'], scene.equipment['b']
    document = deepcopy(body_doc)
    document.pop('animations', None)
    document['bufferViews'], document['accessors'] = [], []
    binary = bytearray()

    def copier(source, blob):
        views, accessors = {}, {}

        def copy_view(index):
            if index not in views:
                view = deepcopy(source['bufferViews'][index])
                offset, length = view.get('byteOffset', 0), view['byteLength']
                if view.get('buffer', 0) != 0 or offset + length > len(blob):
                    raise ValueError('Unexpected buffer bounds')
                binary.extend(b'\0' * (-len(binary) % 4))
                view.update(buffer=0, byteOffset=len(binary))
                views[index] = len(document['bufferViews'])
                document['bufferViews'].append(view)
                binary.extend(blob[offset:offset+length])
            return views[index]

        def copy_accessor(index):
            if index not in accessors:
                accessor = deepcopy(source['accessors'][index])
                if 'bufferView' in accessor:
                    accessor['bufferView'] = copy_view(accessor['bufferView'])
                if 'sparse' in accessor:
                    for name in ('indices', 'values'):
                        entry = accessor['sparse'][name]
                        entry['bufferView'] = copy_view(entry['bufferView'])
                accessors[index] = len(document['accessors'])
                document['accessors'].append(accessor)
            return accessors[index]

        return copy_view, copy_accessor

    def copy_primitive(primitive, accessor):
        if 'extensions' in primitive:
            raise ValueError('Expected raw MPFB and equipment mesh primitives')
        primitive.pop('targets', None)
        primitive['indices'] = accessor(primitive['indices'])
        primitive['attributes'] = {name: accessor(index) for name, index in primitive['attributes'].items()}

    view, accessor = copier(body_doc, body_bin)
    for mesh in document['meshes']:
        mesh.pop('weights', None)
        mesh.get('extras', {}).pop('targetNames', None)
        for primitive in mesh['primitives']:
            copy_primitive(primitive, accessor)
    for skin in document['skins']:
        skin['inverseBindMatrices'] = accessor(skin['inverseBindMatrices'])
    for image in document.get('images', []):
        if 'bufferView' in image:
            image['bufferView'] = view(image['bufferView'])

    clip = scene.clip.clip
    for i, node in enumerate(document['nodes']):
        if 'matrix' in node:
            raise ValueError('Expected TRS nodes in the pinned MPFB document')
        phase = THUMB_CLEARANCE_TIME if i in scene.thumb_rig.nodes else 0.
        translation, rotation, scale = clip.local(i, phase)
        rotation = tracks.get(i, rotation)
        node.update(translation=list(translation), rotation=list(rotation), scale=list(scale))
        node.pop('weights', None)

    _, accessory = copier(equipment_doc, equipment_bin)
    node = deepcopy(equipment_doc['nodes'][scene.equipment['clip'].by_name['Dumbbell']])
    mesh = deepcopy(equipment_doc['meshes'][node['mesh']])
    for primitive in mesh['primitives']:
        copy_primitive(primitive, accessory)
        material = deepcopy(equipment_doc['materials'][primitive['material']])
        if any('Texture' in key for key in (*material, *material.get('pbrMetallicRoughness', {}))):
            raise ValueError('Expected untextured procedural equipment materials')
        primitive['material'] = len(document['materials'])
        document['materials'].append(material)
    node.update(mesh=len(document['meshes']), rotation=quaternion(scene.axes).tolist(), translation=scene.center.tolist())
    document['meshes'].append(mesh)
    document['scenes'][document.get('scene', 0)]['nodes'].append(len(document['nodes']))
    document['nodes'].append(node)
    if path.exists():
        raise FileExistsError(path)
    save(path, document, binary)


def measure_case(path, scene, expected_world=None):
    case = case_data(path)
    data, posed = case['data'], case['posed']
    tri = data['tri']
    reg = masks(data, 'L')
    mesh = equipment_triangles(case['g'], case['b'])
    original = equipment_triangles(scene.equipment['g'], scene.equipment['b'])
    np.testing.assert_array_equal(mesh, original)
    eq = case['world'][case['clip'].by_name['Dumbbell']]
    local = (posed - eq[:3, 3]) @ eq[:3, :3]
    equip = mesh @ eq[:3, :3].T + eq[:3, 3]
    shaft = shaft_faces(mesh)
    contacts = {}
    overlay = []
    for name, ids in scene.face_ids.items():
        witness = pad_witness(posed, tri, ids, equip[shaft], shaft)
        patch = connected_patch(tri, ids, scene.thumb_rig.weld, posed, local, scene.polygon, scene.half, CONTACT_BANDS[name])
        contacts[name] = dict(witness=witness, **patch)
        overlay.append(dict(region=name.capitalize() + ' to shaft', handPoint=witness['hand_point'],
                            equipmentPoint=witness['equipment_point'], handNormal=witness['hand_normal'],
                            equipmentNormal=witness['equipment_normal'], gapMm=witness['gap_m'] * 1000))
    deformation = {name: measure_deformation(posed, prepare_deformation(data['attributes']['POSITION'], tri, reg[name]))
                   for name in ('hand', 'wrist_boundary', 'thumb_web', 'forearm')}
    arm_mask = reg['hand'] | reg['forearm'] | reg['wrist_boundary']
    head_metrics = {}
    depth = penetration_depth(local, scene.parts)
    for label, part in zip(('negative', 'positive'), (scene.parts[0], scene.parts[-1])):
        head = part['triangles'] @ eq[:3, :3].T + eq[:3, 3]
        head_metrics[label] = dict(arm_gap_m=surface_gap(posed[tri[arm_mask[tri].any(axis=1)]], head),
                                   wrist_gap_m=surface_gap(posed[tri[reg['wrist_boundary'][tri].any(axis=1)]], head),
                                   forearm_gap_m=surface_gap(posed[tri[reg['forearm'][tri].any(axis=1)]], head),
                                   body_crossings=crossings(posed[tri], head))
    proper = crossings(posed[tri], equip)
    hand_cross = self_crossings(posed, tri[reg['hand'][tri].all(axis=1)], scene.thumb_rig.weld)
    thumb_index = pad_witness(posed, tri, scene.face_ids['thumb'], posed[tri[scene.face_ids['index']]], scene.face_ids['index'])
    checks = dict(patch_contacts=all(row['passed'] for row in contacts.values()),
                  depth=float(depth.max()) < .003,
                  equipment_crossings=proper['with_0_1mm_margin'] == 0,
                  hand_self_crossings=hand_cross['margin'] == 0,
                  head_clearance=all(row['arm_gap_m'] > 0 and row['body_crossings']['with_0_1mm_margin'] == 0 for row in head_metrics.values()),
                  hand_deformation=all(deformation[name]['passed'] for name in ('hand', 'wrist_boundary', 'thumb_web')))
    if expected_world is not None:
        preservation(data, scene.clip.data)
        if not np.allclose(eq, scene.matrix, atol=1e-9, rtol=0):
            raise ValueError('Exported handle frame changed')
        max_node_error = max(float(abs(case['world'][i] - matrix).max()) for i, matrix in expected_world.items())
        expected = posed_vertices(scene.clip.data, expected_world)
        skin_error = float(np.linalg.norm(expected - posed, axis=1).max())
        frozen = ('wrist.L', 'lowerarm01.L', 'lowerarm02.L', 'upperarm01.L')
        frame_error = max(float(abs(case['world'][case['clip'].by_name[name]] - scene.world[case['clip'].by_name[name]]).max())
                          for name in frozen)
        checks.update(held_pose_parity=max_node_error < 1e-5 and skin_error < 1e-5, arm_continuity=frame_error == 0)
    else:
        max_node_error = skin_error = frame_error = None
    return dict(technical_pass=all(checks.values()), checks=checks, contact=contacts,
                max_body_depth_m=float(depth.max()), deepest_vertex=int(depth.argmax()),
                heads=head_metrics, equipment_crossings=proper, hand_intersections=hand_cross,
                thumb_to_index=thumb_index, deformation=deformation,
                equipment_world=eq.tolist(), max_node_error_m=max_node_error, max_skin_error_m=skin_error,
                unchanged_arm_frame_error=frame_error, contactDiagnostics=overlay)


def build(run):
    folder = output_path(run)
    if folder.exists():
        raise FileExistsError(folder)
    scene = assemble()
    folder.mkdir()
    shutil.copyfile(SOURCE, folder / 'baseline.glb')
    shutil.copytree(SOURCE.parent / 'licenses', folder / 'licenses')
    shutil.copyfile(SOURCE.with_name('ATTRIBUTION.md'), folder / 'ATTRIBUTION.md')
    paths = {'baseline': folder / 'baseline.glb', 'palm-setup': folder / 'palm-setup.glb'}
    export_static(scene, paths['palm-setup'], {})
    baseline = measure_case(paths['baseline'], scene)
    placement = measure_case(paths['palm-setup'], scene, scene.world)
    evaluations = dict(baseline=baseline, **{'palm-setup': placement})
    palm_ready = (placement['checks']['head_clearance'] and placement['checks']['hand_deformation'] and
                  placement['contact']['palm']['witness']['gap_m'] < CONTACT_BANDS['palm'])
    records = {}
    if palm_ready:
        print('Palm setup clears both heads. Fitting fingers and thumb at the held frame.', flush=True)
        world, rotations, records = fit_grip(scene)
        paths['transverse-fit'] = folder / 'transverse-fit.glb'
        export_static(scene, paths['transverse-fit'], rotations)
        fitted = measure_case(paths['transverse-fit'], scene, world)
        evaluations['transverse-fit'] = fitted
        safe = all(value for key, value in fitted['checks'].items() if key != 'patch_contacts')
        if safe and not fitted['technical_pass'] and all(fitted['contact'][name]['passed'] for name in ('palm', 'thumb')):
            refined_world, refined_tracks, refinement = refine_fingers(scene, world, rotations, records)
            records['coupled_refinement'] = refinement
            if not np.allclose(refinement['initial_degrees'], refinement['selected_degrees'], atol=1e-6, rtol=0):
                paths['coupled-refinement'] = folder / 'coupled-refinement.glb'
                export_static(scene, paths['coupled-refinement'], refined_tracks)
                evaluations['coupled-refinement'] = measure_case(paths['coupled-refinement'], scene, refined_world)
    geometry_passed = any(row['technical_pass'] for key, row in evaluations.items() if key not in ('baseline', 'palm-setup'))
    outcome = 'STATIC_GEOMETRY_PASS' if geometry_passed else 'BLOCKED'
    source_manifest = json.loads(SOURCE.with_name('manifest.json').read_bytes())
    template = next(case for case in source_manifest['cases'] if case['id'] == 'one-hand-support')
    titles = {'baseline': 'Preserved palm-heel support', 'palm-setup': 'Transverse palm setup',
              'transverse-fit': 'Transverse finger and thumb fit', 'coupled-refinement': 'Coupled finger alignment refinement'}
    notes = {'baseline': 'Earlier palm/thumb support. Distal finger-pad contact remains incomplete.',
             'palm-setup': 'Independent shaft station and early thumb clearance pose. Compare the heads before the contact fit.',
             'transverse-fit': 'Bounded static finger and thumb fit with the original palm-up forearm pose.',
             'coupled-refinement': 'Bounded adjustment of the four finger chains. The thumb and equipment frame stay fixed.'}
    entries, checks = [], []
    focus = np.array(scene.frame['origin']) + scene.axes @ [.023, .023, .115]
    for key, path in paths.items():
        case = case_data(path)
        entry = deepcopy(template)
        metrics = evaluations[key]
        entry.update(id=key, name=titles[key], glb=path.name, sha256=digest(path), notes=notes[key],
                     focus=focus.tolist(), handFrame=scene.frame,
                     fingerFocus=(scene.center + scene.axes @ [0., .01, .035]).tolist(),
                     wristFocus=(np.asarray(scene.frame['origin']) + scene.axes @ [.024, .018, .055]).tolist(),
                     contactDistance=.50,
                     expectedPositions={name:case['world'][node][:3, 3].tolist() for name, node in
                                        zip(case['data']['names'], case['data']['joints'])} |
                                       {'Dumbbell': np.asarray(metrics['equipment_world'])[:3, 3].tolist()},
                     contactDiagnostics=metrics.pop('contactDiagnostics'))
        entry.pop('placement', None)
        entries.append(entry)
        passed = key == 'baseline' or metrics['technical_pass']
        checks.append(dict(id=key, glb_sha256=entry['sha256'], status='PASS' if passed else 'PARTIAL',
                           technical_pass=passed, scope='Preserved scoped support.' if key == 'baseline' else 'Transverse static geometry.',
                           **{k:v for k,v in metrics.items() if k != 'technical_pass'}))
    manifest_path = folder / 'manifest.json'
    write_json(manifest_path, dict(schema='hand-capabilities/1', side='L', bilateral_allowed=False,
                                  cameraDistance=.68, cases=entries))
    write_json(folder / 'validation.json', dict(schema='hand-capabilities-validation/1',
                   status=outcome, cases=checks, human_approved=False, manifest_sha256=digest(manifest_path)))
    write_json(folder / 'grip-frame.json', dict(outcome=outcome, setup=scene.setup, setup_eligible_for_fitting=palm_ready,
                  shaft_transform_world=scene.matrix.tolist(), solver=records, human_approval='PENDING',
                  fit_scope='One palm-root station, one bounded chain fit and one conditional coupled finger refinement. Static LBS only.'))
    if digest(SOURCE) != SOURCE_HASH or digest(BARE) != BARE_SHA:
        raise ValueError('An input changed during the build')
    return outcome


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    print(build(parser.parse_args().run), flush=True)
