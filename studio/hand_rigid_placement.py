"""Bounded static shaft-frame experiment with the exported MPFB hand frozen."""

import argparse
from copy import deepcopy
import itertools
import json
import shutil

import numpy as np
from scipy.spatial import ConvexHull

from hand_capabilities import ROOT, digest, output_path
from hand_capabilities_validate import masks
from hand_contact_alignment import SOURCE, SOURCE_HASH, case_data, frame, inspect, quaternion
from hand_contact_fit import shaft_rotation
from hand_contact_geometry import closest_surface
from hand_index_feasibility import CONTACT_BAND, mesh_target, pad_witness, write_json
from hand_pad_seating import repaired_state
from hand_palm_closure import PalmDiagnostics
from head_support_validate import (convex_components, crossings, equipment_triangles,
                                   nearest_surface, penetration_depth, surface_gap)
from heatsy_gltf import save


REGIONS = ('palm', 'thumb', 'index')
BANDS = np.array([.005, .005, CONTACT_BAND])
NORMAL_DOT = -.5
CLEARANCE = .0001
MAX_LINES_PER_PAIR = 12
EARLIER = output_path('alignment-fit') / 'placements.json'
INDEX_PROOF = output_path('single-index-proof') / 'reachability.json'
INDEX_PROOF_SHA = 'ffc2c57ed65782bcd1c140e799c9beaf78126a39c8ebe03283d1bbfe9b612903'


def triangle_normals(triangles):
    normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    length = np.linalg.norm(normal, axis=1)
    if np.any(length <= 1e-14):
        raise ValueError('Degenerate contact proxy face')
    return normal / length[:, None], length / 2


def hand_surface(case):
    """Select exposed tissue before fitting any object transform."""
    description = frame(case)
    origin = np.array(description['origin'])
    axes = np.array([description[k] for k in ('across', 'normal', 'longitudinal')]).T
    data = case['data']
    tri = data['tri']
    posed = (case['posed'] - origin) @ axes
    diagnostic = PalmDiagnostics(repaired_state()[0])
    np.testing.assert_array_equal(data['attributes']['POSITION'], diagnostic.rest)
    np.testing.assert_array_equal(tri, diagnostic.tri)
    regions = masks(data, 'L')
    all_thumb = np.flatnonzero(regions['thumb'][tri].all(axis=1))
    thumb_normals, _ = triangle_normals(posed[tri[all_thumb]])
    # Palmar or inward-facing thumb tissue, including the verified proximal support.
    thumb = all_thumb[(thumb_normals[:, 1] > .35) | (thumb_normals[:, 0] < -.35)]
    on_pad = np.isin(diagnostic.weld, diagnostic.weld[diagnostic.pads[2]])
    pad = np.flatnonzero(on_pad[tri].all(axis=1))
    contacts = dict(zip(REGIONS, (diagnostic.palm_faces, thumb, pad)))
    return dict(origin=origin, axes=axes, frame=description, posed=posed, masks=regions,
                faces=tri, weld=diagnostic.weld, contacts=contacts, all_thumb=all_thumb)


def projected_hull_gap(first, second, rotation):
    """Optimistic transverse separation of actual triangle regions.

    Hull filling can only shrink separation and includes every original face.
    Any two witnesses on the same lateral shaft must fit within its diameter
    plus both contact bands in this plane, regardless of translation or roll.
    """
    hulls = []
    for region in (first, second):
        vertices = np.unique(region.reshape(-1, 3) @ rotation[:, 1:], axis=0)
        polygon = vertices[ConvexHull(vertices).vertices]
        fan = np.column_stack((np.zeros(len(polygon)-2, dtype=int),
                               np.arange(1, len(polygon)-1), np.arange(2, len(polygon))))
        hulls.append(np.column_stack((np.zeros(len(polygon)), polygon))[fan])
    return closest_surface(*hulls)['gap_m']


def feasible_shifts(points, parts, travel, depth=0., clearance=0., roll_allowance=None):
    """Complement of the exact forbidden axial intervals for skin vertices.

    Each convex extrusion has two axial cap halfspaces and radial halfspaces.
    An axial shift keeps radial coordinates fixed. Each vertex inside the
    offset radial planes forbids one interval between the shifted caps.
    """
    low, high = travel
    starts, ends = [], []
    delta = clearance - depth
    for component in parts:
        if component['right'] - component['left'] + 2 * delta <= 0:
            continue
        normals = component['radial_normals']
        offsets = component['radial_offsets']
        near = ((points[:, 0] >= low + component['left'] - delta) &
                (points[:, 0] <= high + component['right'] + delta) &
                (np.linalg.norm(points[:, 1:], axis=1) <= component['radius'] + 2 * max(delta, 0)))
        radial = points[near, 1:]
        if roll_allowance is None:
            inside = np.all(radial @ normals.T <= offsets + delta, axis=1)
        else:
            # Every roll contains the inscribed cylinder. Transverse translation
            # by up to roll_allowance can increase each radial distance by at most that much.
            inside = np.linalg.norm(radial, axis=1) <= offsets.min() + delta - roll_allowance
        along = points[near, 0][inside]
        starts.extend((along - component['right'] - delta).tolist())
        ends.extend((along - component['left'] + delta).tolist())
    allowed = []
    cursor = low
    for start, stop in sorted(zip(starts, ends)):
        if stop < cursor:
            continue
        if start > cursor:
            allowed.append((cursor, min(high, start)))
        cursor = max(cursor, stop)
        if cursor >= high:
            break
    if cursor < high:
        allowed.append((cursor, high))
    return [interval for interval in allowed if interval[1] - interval[0] > 1e-8]


def extrusion(component):
    vertices = np.unique(component['triangles'].reshape(-1, 3), axis=0)
    radial = abs(component['normals'][:, 0]) < 1e-6
    if not np.all(radial | (abs(component['normals'][:, 0]) > 1 - 1e-6)):
        raise ValueError('Expected axial extrusion')
    # Coplanar triangle pairs share planes. Refit the actual radial hull in two
    # dimensions to remove duplicate planes and tiny axial float32 skew.
    polygon = ConvexHull(np.unique(vertices[:, 1:], axis=0)).equations
    return dict(left=float(vertices[:, 0].min()), right=float(vertices[:, 0].max()),
                radius=float(np.linalg.norm(vertices[:, 1:], axis=1).max()),
                radial_normals=polygon[:, :2], radial_offsets=-polygon[:, 2])


def line_seeds(hand, shaft_apothem, exposed_half, level_normal=None):
    """Contact-center lines through two actual face normals, ranked by the third."""
    faces = hand['faces']
    regions = [hand['posed'][faces[hand['contacts'][key]]] for key in REGIONS]
    centers = [triangles.mean(axis=1) for triangles in regions]
    normals = [triangle_normals(triangles)[0] for triangles in regions]
    offsets = [center + (shaft_apothem + band / 3) * normal for center, normal, band in
               zip(centers, normals, BANDS)]
    seeds = []
    pairs_to_fit = itertools.combinations(range(3), 2) if level_normal is None else [(1, 2)]
    for a, b in pairs_to_fit:
        third = 3 - a - b
        pairs = np.stack(np.meshgrid(np.arange(len(offsets[a])), np.arange(len(offsets[b])), indexing='ij'), axis=-1).reshape(-1, 2)
        options = []
        # Batch face-pair evaluation. The remaining normal-offset center gives
        # a geometric residual in the plane perpendicular to the line.
        for start in range(0, len(pairs), 384):
            index = pairs[start:start+384]
            first, second = offsets[a][index[:, 0]], offsets[b][index[:, 1]]
            root = first if level_normal is None else (first + second) / 2
            direction = second - first
            if level_normal is not None:
                direction -= (direction @ level_normal)[:, None] * level_normal
            length = np.linalg.norm(direction, axis=1)
            valid = (length > .005) & (length < 2 * exposed_half)
            index, root = index[valid], root[valid]
            direction = direction[valid] / length[valid, None]
            if not len(index):
                continue
            direction *= np.where(direction[:, :1] < 0, -1, 1)
            delta = offsets[third][None] - root[:, None, :]
            projected = np.einsum('bni,bi->bn', delta, direction)
            error = np.maximum(0., np.sum(delta**2, axis=2) - projected**2)
            nearest = error.argmin(axis=1)
            residual = error[np.arange(len(index)), nearest]
            if level_normal is not None:
                residual = np.maximum(residual, ((second[valid] - first[valid]) @ level_normal / 2)**2)
            for i in np.argsort(residual, kind='stable')[:3]:
                match = [None] * 3
                match[a], match[b], match[third] = int(index[i, 0]), int(index[i, 1]), int(nearest[i])
                witnesses = np.array([points[k] for points, k in zip(centers, match)])
                span = (witnesses - root[i]) @ direction[i]
                travel = (float(span.max() - exposed_half), float(span.min() + exposed_half))
                if travel[0] < travel[1]:
                    options.append((float(np.sqrt(residual[i])), root[i], direction[i], travel, match))
        selected = []
        for option in sorted(options, key=lambda candidate: candidate[0]):
            error, root, direction, travel, match = option
            center = root + np.mean(travel) * direction
            if any(np.dot(direction, current['axis']) > np.cos(np.deg2rad(6)) and
                   np.linalg.norm(center - current['midpoint']) < .012 for current in selected):
                continue
            selected.append(dict(pair=[REGIONS[a], REGIONS[b]], residual_m=error, origin=root,
                                 axis_family='witness' if level_normal is None else 'level',
                                 axis=direction, travel=travel, midpoint=center,
                                 anchor_faces=[int(hand['contacts'][name][k]) for name, k in zip(REGIONS, match)]))
            if len(selected) == MAX_LINES_PER_PAIR:
                break
        seeds.extend(selected)
    return seeds


def shift_on_line(line, hand, parts, crown):
    rotation = shaft_rotation(line['axis'], crown)
    points = (hand['posed'] - line['origin']) @ rotation
    travel = line['travel']
    # Only points in the circumscribing cylinder can participate in intervals.
    radius = max(part['radius'] for part in parts)
    left, right = parts[0]['left'], parts[-1]['right']
    points = points[(points[:, 0] >= travel[0] + left - CLEARANCE) &
                    (points[:, 0] <= travel[1] + right + CLEARANCE) &
                    (np.linalg.norm(points[:, 1:], axis=1) <= radius + 2 * CLEARANCE)]
    head_free = feasible_shifts(points, (parts[0], parts[-1]), travel, clearance=CLEARANCE)
    free = feasible_shifts(points, parts, travel, clearance=CLEARANCE)
    if free:
        depth = 0.
    else:
        # Bound the smallest maximum vertex penetration along this line.
        low, high = 0., radius + .001
        for _ in range(13):
            depth = (low + high) / 2
            if feasible_shifts(points, parts, travel, depth=depth):
                high = depth
            else:
                low = depth
        depth = high
        free = feasible_shifts(points, parts, travel, depth=depth)
    if not free:
        raise ValueError('Could not recover a witness shift on the tested line')
    # Maximize axial margin within the largest admissible interval.
    interval = max(free, key=lambda candidate: candidate[1] - candidate[0])
    shift = float(np.mean(interval))
    transform = np.eye(4)
    transform[:3, :3] = hand['axes'] @ rotation
    transform[:3, 3] = hand['origin'] + hand['axes'] @ (line['origin'] + shift * line['axis'])
    return dict(matrix=transform, shift_m=shift, upper_depth_on_line_m=depth, head_clear_intervals_m=head_free)


def shaft_polygon(shaft):
    vertices = np.unique(shaft.reshape(-1, 3)[:, 1:], axis=0)
    return vertices[ConvexHull(vertices).vertices]


def patch_samples(triangles, normals, polygon, exposed_half):
    """Four samples per real tissue triangle on the exposed polygonal extrusion."""
    samples = np.concatenate((triangles, triangles.mean(axis=1, keepdims=True)), axis=1)
    start = polygon
    edge = np.roll(polygon, -1, axis=0) - start
    n = np.column_stack((edge[:, 1], -edge[:, 0]))
    n /= np.linalg.norm(n, axis=1)[:, None]
    offset = samples[:, :, None, 1:] - start
    fraction = np.clip(np.sum(offset * edge, axis=3) / np.sum(edge**2, axis=1), 0, 1)
    radial = np.sum((offset - fraction[:, :, :, None] * edge)**2, axis=3)
    axial = np.maximum(np.abs(samples[:, :, 0]) - exposed_half, 0.)
    distance = np.sqrt(radial.min(axis=2) + axial**2)
    opposed = np.einsum('fki,fi->fk', n[radial.argmin(axis=2)], normals[:, 1:])
    return distance, opposed, np.abs(samples[:, :, 0]) < exposed_half


def connected_contact_faces(faces, weld, qualifying):
    """Components share welded triangle edges, so a near vertex cannot pass."""
    edges = {}
    connected = {int(i): set() for i in np.flatnonzero(qualifying)}
    for i in connected:
        a, b, c = weld[faces[i]]
        for left, right in ((a, b), (b, c), (c, a)):
            edge = tuple(sorted((int(left), int(right))))
            for neighbor in edges.get(edge, []):
                connected[i].add(neighbor)
                connected[neighbor].add(i)
            edges.setdefault(edge, []).append(i)
    groups = []
    unseen = set(connected)
    while unseen:
        first = min(unseen)
        group, pending = {first}, [first]
        while pending:
            neighbors = connected[pending.pop()] - group
            group.update(neighbors)
            pending.extend(sorted(neighbors))
        groups.append(sorted(group))
        unseen.difference_update(group)
    return sorted(groups, key=lambda group: (-len(group), group[0]))


def patch_metrics(hand, matrix, polygon, exposed_half):
    rotation = hand['axes'].T @ matrix[:3, :3]
    center = (matrix[:3, 3] - hand['origin']) @ hand['axes']
    local = (hand['posed'] - center) @ rotation
    output = {}
    for name, band in zip(REGIONS, BANDS):
        ids = hand['contacts'][name]
        faces = hand['faces'][ids]
        triangles = local[faces]
        normals, area = triangle_normals(triangles)
        distances, dots, exposed = patch_samples(triangles, normals, polygon, exposed_half)
        facing = (dots <= NORMAL_DOT).all(axis=1) & exposed.all(axis=1)
        # Palm support uses the side of the shaft over the volar palm.
        if name == 'palm':
            facing &= normals @ rotation[1] > .35
        qualifying = facing & (distances <= band).all(axis=1)
        groups = connected_contact_faces(faces, hand['weld'], qualifying)
        largest = groups[0] if groups else []
        best_facing = np.sort(distances[facing].max(axis=1))[:3]
        output[name] = dict(target_m=float(band), sample_median_m=float(np.median(distances)),
                            nearest_sample_m=float(distances.min()),
                            best_three_facing_maximum_m=float(best_facing[-1]) if len(best_facing) == 3 else None,
                            qualifying_faces=int(qualifying.sum()), qualifying_area_m2=float(area[qualifying].sum()),
                            largest_patch_face_ids=ids[largest].tolist(), largest_patch_area_m2=float(area[largest].sum()),
                            patch_median_m=float(np.median(distances[largest])) if largest else None,
                            patch_maximum_m=float(distances[largest].max()) if largest else None,
                            patch_normal_dot_median=float(np.median(dots[largest])) if largest else None,
                            coherent=len(largest) >= 3)
    return output


def forecast(line, hand, parts, crown, polygon, exposed_half):
    result = shift_on_line(line, hand, parts, crown)
    patches = patch_metrics(hand, result['matrix'], polygon, exposed_half)
    errors = [row['best_three_facing_maximum_m'] if row['best_three_facing_maximum_m'] is not None else .25
              for row in patches.values()]
    return dict(**result, line=line, forecast_patches=patches,
                coherence_shortfall_m=float(np.maximum(np.array(errors) - BANDS, 0).max()))


def necessary_contact_window(hand, line, parts, exposed_half, transverse):
    """Overestimate every axial shift that can keep all three surface regions near.

    Face centroid/radius bounds enclose the projected triangles. The band,
    radial facet variation and all transverse offsets up to transverse are
    included. Missing orientation/coherence restrictions enlarge the window.
    """
    axes = shaft_rotation(line['axis'], np.array([0., 1., 0.]))
    positions = (hand['posed'] - line['origin']) @ axes
    radius = parts[1]['radius']
    apothem = float(parts[1]['radial_offsets'].min())
    low, high = -np.inf, np.inf
    for name, band in zip(REGIONS, BANDS):
        triangles = positions[hand['faces'][hand['contacts'][name]]]
        radial = triangles[:, :, 1:]
        center = radial.mean(axis=1)
        center_r = np.linalg.norm(center, axis=1)
        enclosure = np.linalg.norm(radial - center[:, None], axis=2).max(axis=1)
        near = ((center_r - enclosure <= radius + band + transverse) &
                (center_r + enclosure >= apothem - band - transverse))
        if not near.any():
            return positions, None
        axial = triangles[near, :, 0]
        low = max(low, float(axial.min() - exposed_half - band))
        high = min(high, float(axial.max() + exposed_half + band))
    return positions, (low, high) if low < high else None


def axis_certificate(hand, line, parts, exposed_half):
    records = []
    for allowance in (0., .001):
        points, window = necessary_contact_window(hand, line, parts, exposed_half, allowance)
        # Let the proof approach the strict 3 mm gate from above. Removing
        # an interval therefore certifies a failure with numerical room.
        intervals = feasible_shifts(points, parts, window, depth=.0030001, roll_allowance=allowance) if window else []
        records.append(dict(transverse_allowance_m=allowance, axial_window_m=window,
                            axial_intervals_not_excluded_m=intervals, excluded_by_vertex_depth=not intervals))
    return records


def context():
    if digest(SOURCE) != SOURCE_HASH:
        raise ValueError('Unrecognized control GLB')
    base = case_data(SOURCE)
    hand = hand_surface(base)
    equipment = equipment_triangles(base['g'], base['b'])
    matrix = base['world'][base['clip'].by_name['Dumbbell']]
    joints = np.array([hand['frame']['joint_positions'][f'finger2-{i}.L'] for i in (1, 2, 3)])
    _, shaft_ids, _, dimensions = mesh_target(base, joints, hand['axes'][:, 2])
    local_shaft = equipment[shaft_ids]
    parts = sorted(convex_components(equipment), key=lambda part: part['center'][0])
    extrusions = [extrusion(part) for part in parts]
    left, right = extrusions[0]['right'], extrusions[-1]['left']
    if not np.isclose(-left, right, atol=1e-7, rtol=0):
        raise ValueError('Expected symmetric inner head faces')
    polygon = shaft_polygon(local_shaft)
    exposed_half = min(-left, right)
    return dict(base=base, hand=hand, equipment=equipment, original=matrix, shaft_ids=shaft_ids,
                parts=parts, extrusions=extrusions, polygon=polygon, exposed_half=exposed_half,
                dimensions=dimensions, joints=joints)


def search(scene):
    hand, parts = scene['hand'], scene['extrusions']
    polygon, half = scene['polygon'], scene['exposed_half']
    crown = hand['axes'].T @ scene['original'][:3, 1]
    apothem = float(parts[1]['radial_offsets'].min())
    seeds = line_seeds(hand, apothem, half)
    seeds.extend(line_seeds(hand, apothem, half, level_normal=hand['axes'][1]))
    return [dict(**forecast(seed, hand, parts, crown, polygon, half),
                 shaft_line_bound=axis_certificate(hand, seed, parts, half)) for seed in seeds]


def obstruction(scene, position, parts):
    data = scene['base']['data']
    attributes = data['attributes']
    weights = attributes['WEIGHTS_0']
    slots = attributes['JOINTS_0']
    index_bones = [i for i, name in enumerate(data['names']) if name.startswith('finger2-') and name.endswith('.L')]
    fixed = ~(np.isin(slots, index_bones) & (weights > 0)).any(axis=1)
    results = []
    for part in parts:
        depth = penetration_depth(position, [part])
        vertex = int(depth.argmax())
        fixed_vertex = int(np.argmax(np.where(fixed, depth, -1)))
        results.append(dict(max_depth_m=float(depth[vertex]), deepest_vertex=vertex,
                            max_depth_on_vertices_unaffected_by_index_m=float(depth[fixed_vertex]),
                            fixed_vertex=fixed_vertex if depth[fixed_vertex] > 0 else None,
                            fixed_vertex_world_m=scene['base']['posed'][fixed_vertex].tolist() if depth[fixed_vertex] > 0 else None,
                            fixed_vertex_influences={data['names'][j]: float(w) for j, w in
                                                     zip(slots[fixed_vertex], weights[fixed_vertex]) if w > 0 and depth[fixed_vertex] > 0}))
    return dict(zip(('minus_head', 'shaft', 'plus_head'), results))


def export_equipment_only(path, scene, matrix):
    if path.exists():
        raise FileExistsError(path)
    base = scene['base']
    document = deepcopy(base['g'])
    dumbbell = base['clip'].by_name['Dumbbell']
    if dumbbell in base['clip'].parent or any(channel['target']['node'] == dumbbell
                                              for animation in document['animations'] for channel in animation['channels']):
        raise ValueError('Expected one rigid held equipment root')
    node = document['nodes'][dumbbell]
    node['translation'] = matrix[:3, 3].tolist()
    node['rotation'] = quaternion(matrix[:3, :3]).tolist()
    save(path, document, base['b'])
    exported = case_data(path)
    if exported['b'] != base['b'] or exported['g'] != document:
        raise ValueError('Unexpected GLB export change')
    np.testing.assert_array_equal(exported['posed'], base['posed'])
    for i in base['world']:
        if i != dumbbell:
            np.testing.assert_array_equal(exported['world'][i], base['world'][i])
    np.testing.assert_allclose(exported['world'][dumbbell], matrix, atol=1e-9, rtol=0)


def review_case(path, scene, matrix):
    case = case_data(path)
    base, hand = scene['base'], scene['hand']
    triangles = case['data']['tri']
    posed = case['posed']
    world_equipment = scene['equipment'] @ matrix[:3, :3].T + matrix[:3, 3]
    shaft_ids = scene['shaft_ids']
    shaft = world_equipment[shaft_ids]
    geometry = inspect(case, base, base['world'], None, matrix)
    patches = patch_metrics(hand, matrix, scene['polygon'], scene['exposed_half'])
    for name, ids in hand['contacts'].items():
        patches[name]['true_shaft_witness'] = pad_witness(posed, triangles, ids, shaft, shaft_ids)
    depths = obstruction(scene, (posed - matrix[:3, 3]) @ matrix[:3, :3], scene['parts'])
    arm = {key: posed[triangles[hand['masks'][key][triangles].any(axis=1)]]
           for key in ('hand', 'wrist_boundary', 'forearm')}
    head_results = {}
    for key, i in (('minus_head', 0), ('plus_head', -1)):
        head = scene['parts'][i]['triangles'] @ matrix[:3, :3].T + matrix[:3, 3]
        head_results[key] = {name: dict(surface_gap_m=surface_gap(region, head),
                                       crossings=crossings(region, head)) for name, region in arm.items()}
    checks = dict(geometry['checks'])
    checks.update({f'{key}_coherent_patch': row['coherent'] for key, row in patches.items()})
    checks['head_clearance'] = all(region['surface_gap_m'] > 0 for head in head_results.values() for region in head.values())
    checks['body_and_arm_exact'] = bool(np.array_equal(posed, base['posed']))
    additions = dict(three_region_pass=all(checks.values()), patch_checks=checks,
                     contact_patches=patches, component_depth=depths, head_clearance=head_results,
                     shift_world_m=(matrix[:3, 3] - scene['original'][:3, 3]).tolist(),
                     shaft_axis_rotation_deg=float(np.rad2deg(np.arccos(np.clip(abs(matrix[:3, 0] @ scene['original'][:3, 0]), 0, 1)))),
                     equipment_frame_in_wrist=dict(origin_m=((matrix[:3, 3] - hand['origin']) @ hand['axes']).tolist(),
                                                   rotation=(hand['axes'].T @ matrix[:3, :3]).tolist()))
    return dict(**geometry, **additions)


def earlier_axis_bounds(scene):
    hand, equipment = scene['hand'], scene['dimensions']
    faces = hand['faces']
    pad = hand['posed'][faces[hand['contacts']['index']]]
    thumb = hand['posed'][faces[hand['all_thumb']]]
    maximum = 2 * equipment['radius_m'] + BANDS[1] + BANDS[2]
    records = []
    historical = json.loads(EARLIER.read_bytes())['candidates']
    for row in historical:
        axis = np.asarray(row['axis_world']) @ hand['axes']
        distance = projected_hull_gap(thumb, pad, shaft_rotation(axis, np.array([0., 1., 0.])))
        records.append(dict(id=row['id'], axis_wrist=axis.tolist(), projected_gap_lower_m=distance,
                            via_shaft_upper_m=float(maximum), excluded=bool(distance > maximum)))
    return records


def serial_forecast(row):
    result = {key: value for key, value in row.items() if key not in ('matrix', 'line')}
    result['matrix_world'] = row['matrix'].tolist()
    result['line'] = {key: value.tolist() if isinstance(value, np.ndarray) else value for key, value in row['line'].items()}
    return result


def diagnostic_rows(result):
    return [dict(region=name.capitalize() + ' to shaft', handPoint=witness['hand_point'],
                 equipmentPoint=witness['equipment_point'], handNormal=witness['hand_normal'],
                 equipmentNormal=witness['equipment_normal'], gapMm=witness['gap_m'] * 1000)
            for name in REGIONS for witness in (result['contact_patches'][name]['true_shaft_witness'],)]


def build(run):
    folder = output_path(run)
    if folder.exists():
        raise FileExistsError(folder)
    inputs = (SOURCE, SOURCE.with_name('manifest.json'), EARLIER, INDEX_PROOF)
    hashes = {path.relative_to(ROOT).as_posix(): digest(path) for path in inputs}
    previous = json.loads(INDEX_PROOF.read_bytes())
    if hashes[INDEX_PROOF.relative_to(ROOT).as_posix()] != INDEX_PROOF_SHA or previous['outcome'] != 'BLOCKED':
        raise ValueError('The fixed-shaft proof does not match the reviewed input')
    scene = context()
    rows = search(scene)
    if not rows:
        raise ValueError('No constructed shaft lines')
    # Review one minimum-depth three-patch witness and, if distinct, the
    # three-patch witness with the best available separate head clearance.
    complete = [row for row in rows if all(patch['coherent'] for patch in row['forecast_patches'].values())]
    ranked = sorted(complete or rows, key=lambda row: (row['upper_depth_on_line_m'], row['coherence_shortfall_m']))
    best = ranked[0]
    choices = [('three-patch-fit', best['matrix'], ranked[0])]
    head_candidate = next((row for row in ranked if row['head_clear_intervals_m']), None)
    if head_candidate is not None:
        interval = max(head_candidate['head_clear_intervals_m'], key=lambda bounds: bounds[1] - bounds[0])
        matrix = head_candidate['matrix'].copy()
        matrix[:3, 3] += (float(np.mean(interval)) - head_candidate['shift_m']) * matrix[:3, 0]
        if not np.array_equal(matrix, best['matrix']):
            choices.append(('axial-clearance-fit', matrix, head_candidate))
    folder.mkdir()
    shutil.copyfile(SOURCE, folder / 'baseline.glb')
    shutil.copytree(SOURCE.parent / 'licenses', folder / 'licenses')
    shutil.copyfile(SOURCE.with_name('ATTRIBUTION.md'), folder / 'ATTRIBUTION.md')
    cases = [('baseline', scene['original'], None), *choices]
    records = []
    manifest = json.loads(SOURCE.with_name('manifest.json').read_bytes())
    template = next(row for row in manifest['cases'] if row['id'] == 'one-hand-support')
    hand, base = scene['hand'], scene['base']
    # Fixed common framing for all GLBs, including the more longitudinal heads.
    captured = np.concatenate([scene['equipment'].reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
                               for _, matrix, _ in cases])
    captured = np.concatenate([captured, base['posed'][hand['masks']['hand']]])
    focus = (captured.min(axis=0) + captured.max(axis=0)) / 2
    names = dict(baseline='Preserved palm-heel support', three_patch_fit='Three-patch placement',
                 axial_clearance_fit='Axial head-clearance attempt')
    entries = []
    for name, matrix, hypothesis in cases:
        path = folder / (name + '.glb')
        if hypothesis is not None:
            export_equipment_only(path, scene, matrix)
        result = review_case(path, scene, matrix)
        passed = result['technical_pass'] if hypothesis is None else result['three_region_pass']
        diags = diagnostic_rows(result)
        result.pop('contactDiagnostics')
        records.append(dict(id=name, glb_sha256=digest(path), status='PASS' if passed else 'PARTIAL',
                            **{**result, 'technical_pass': passed}))
        entry = deepcopy(template)
        entry.update(id=name, name=names[name.replace('-', '_')], glb=path.name, sha256=digest(path),
                     focus=focus.tolist(), fingerFocus=(.65 * scene['joints'][-1] + .35 * focus).tolist(),
                     wristFocus=(.55 * hand['origin'] + .45 * focus).tolist(), contactDistance=.55,
                     expectedPositions={joint: base['world'][index][:3, 3].tolist()
                                        for joint, index in zip(base['data']['names'], base['data']['joints'])} |
                                       {'Dumbbell': matrix[:3, 3].tolist()},
                     contactDiagnostics=diags, contactAlignment=dict(arm=None, equipment_world_matrix=matrix.tolist()),
                     notes=('Preserved scoped support control.' if hypothesis is None else
                            'Experimental equipment-only endpoint. Three-region checks ' + ('PASS.' if passed else 'reject this placement.')))
        entries.append(entry)
        print(name, records[-1]['status'], flush=True)
    outcomes = [record['three_region_pass'] for record in records[1:]]
    improved = any(record['contact_patches']['index']['true_shaft_witness']['gap_m'] <
                   records[0]['contact_patches']['index']['true_shaft_witness']['gap_m'] for record in records[1:])
    outcome = 'PASS' if any(outcomes) else ('PARTIAL' if improved else 'BLOCKED')
    old_bounds = earlier_axis_bounds(scene)
    b_screen = {record['id']: dict(
        palm_thumb_coherent=all(record['contact_patches'][name]['coherent'] for name in ('palm', 'thumb')),
        retains_head_clearance=record['patch_checks']['head_clearance'],
        retains_body_clearance=record['patch_checks']['body_vertex_penetration'] and record['patch_checks']['body_equipment_crossings'],
        maximum_depth_on_nonindex_skin_m=max(row['max_depth_on_vertices_unaffected_by_index_m']
                                             for row in record['component_depth'].values())) for record in records[1:]}
    report = dict(outcome=outcome, source_glb_sha256=SOURCE_HASH, inputs=hashes,
                  contact_thresholds_m=dict(zip(REGIONS, BANDS.tolist())), maximum_penetration_m=.003,
                  minimum_edge_connected_faces=3, maximum_contact_normal_dot=NORMAL_DOT,
                  wrist_frame=dict(origin_world_m=hand['origin'].tolist(), axes_world=hand['axes'].tolist()),
                  index_joint_origins_world_m=scene['joints'].tolist(), shaft=scene['dimensions'],
                  components=[dict(left_m=part['left'], right_m=part['right'], radius_m=part['radius'],
                                   center_world_m=(scene['original'][:3, :3] @ np.array([(part['left']+part['right'])/2,0,0]) +
                                                   scene['original'][:3, 3]).tolist()) for part in scene['extrusions']],
                  exposed_shaft_length_m=2 * scene['exposed_half'], earlier_axes=old_bounds,
                  reviewed_fixed_frame_reach=dict(minimum_gap_m=previous['bounds']['minimum_gap_inside_validated_mcp_angle_m'],
                     necessary_mcp_turn_deg=previous['bounds']['minimum_mcp_turn_from_neutral_deg'],
                     index_joint_frames=previous['bounds']['index_joints']),
                  lines=[serial_forecast(row) for row in rows],
                  reviewed=[dict(id=name, matrix_world=matrix.tolist(),
                                 line=serial_forecast(hypothesis)['line'] if hypothesis else None)
                            for name, matrix, hypothesis in cases],
                  hypothesis_b=dict(executed=False, candidate_screen=b_screen,
                                    criterion='A collision-free endpoint with retained palm and thumb support.'),
                  scope='Analytic witness lines and axial clearance bounds. Other shaft directions remain outside the tested set. Static endpoint evidence only.',
                  human_approval='PENDING')
    if any(digest(ROOT / path) != value for path, value in hashes.items()):
        raise ValueError('Inputs changed during build')
    destination = folder / 'manifest.json'
    write_json(destination, dict(schema='hand-capabilities/1', side='L', bilateral_allowed=False,
                                 cameraDistance=.83, cases=entries))
    write_json(folder / 'validation.json', dict(schema='hand-capabilities-validation/1', status=outcome,
               manifest_sha256=digest(destination), cases=records, human_approved=False))
    write_json(folder / 'placement-feasibility.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    args = parser.parse_args()
    print(build(args.run)['outcome'], flush=True)
