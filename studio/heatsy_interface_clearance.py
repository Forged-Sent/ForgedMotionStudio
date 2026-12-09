"""Measure a shared tendon contact and export its best bounded two-sided separation."""

import argparse
from fractions import Fraction
from math import isqrt
from pathlib import Path
import shutil

import numpy as np

from hand_lab_export import add
from heatsy_gltf import accessor, load, save
from heatsy_sartorius import CONTROL, CONTROL_SHA, run_folder
from heatsy_shared_collision import record
from heatsy_thigh_verify import read
from heatsy_validate import sha


SHARED = run_folder('dec9-shared-complete')
SHARED_SHA = '7790944920b6fc54d5dc289c9c55b0efc6c5d056a158d9b0669facfe474d6d69'
FACES = (115446, 140089)
SARTORIUS = [62943, 62973, 62959]
TFL = [75129, 75132, 75138]
CAP_TRAVEL_MM = Fraction(1, 100)
# Leave room for float32 POSITION rounding below the strict 10 µm bind gate.
EXPORT_TRAVEL_M = 9.9e-6


def millimetres(points):
    return np.array([[Fraction(float(x)) * 1000 for x in p] for p in points], dtype=object)


def support_plane(differences, axes):
    """Nearest supporting plane to an interior origin, using squared rational distances."""
    best = None
    for normal in axes:
        norm2 = normal @ normal
        if not norm2:
            continue
        signed = differences @ normal
        if not min(signed) < 0 < max(signed):
            raise ValueError('Expected a strict intersection at the identified attachment')
        for support, outward in ((max(signed), normal), (-min(signed), -normal)):
            distance2 = support**2 / norm2
            if best is None or distance2 < best[0]:
                best = distance2, outward
    if best is None:
        raise ValueError('Degenerate contact geometry')
    return best


def root_floor(value):
    """Downward rounded rational square root, to one nanometre in millimetre units."""
    return Fraction(isqrt(int(value * 10**12)), 10**6)


def edge_certificate(sartorius, tfl_edge):
    """Arbitrary independent motion of the five corners, in the posed source frame."""
    tri = millimetres(sartorius)
    edge = millimetres(tfl_edge)
    sides = np.roll(tri, -1, axis=0) - tri
    direction = edge[1] - edge[0]
    normal = np.cross(sides[0], -sides[2])
    # The segment minus triangle is a prism. Its base normal and three side
    # normals enumerate all facets. Each support can decrease by at most 2d
    # when every corner of either primitive moves inside its own radius-d ball.
    differences = (edge[:, None] - tri).reshape(6, 3)
    radius2, _ = support_plane(differences, [normal, *np.cross(direction, sides)])
    residual = root_floor(radius2) - 2 * CAP_TRAVEL_MM
    if residual <= 0:
        raise ValueError('Contact could leave the interior under the tested travel')
    longest = max(root_floor(side @ side) for side in sides) + Fraction(1, 10**6)
    edge_length = root_floor(direction @ direction) + Fraction(1, 10**6)
    diameter = longest + edge_length + 4 * CAP_TRAVEL_MM
    # t, 1-t and the three triangle coordinates are affine on the prism.
    # Each varies from 0 to 1 across at most its diameter. Plane distance at
    # the origin is >= residual. Also bound the determinant used by crosses().
    barycentric_floor = residual / diameter
    area_floor = root_floor(normal @ normal) - 4 * CAP_TRAVEL_MM * longest - (2 * CAP_TRAVEL_MM)**2
    determinant_floor = area_floor * 2 * residual / 10**9
    if barycentric_floor <= Fraction(1, 10**6) or determinant_floor <= Fraction(1, 10**12):
        raise ValueError('Intersection could fall outside the existing strict detector')
    return dict(radius_squared_mm2=str(radius2), radius_mm=float(radius2)**.5,
                residual_radius_mm=float(residual), determinant_floor_m3=float(determinant_floor),
                minimum_parameter=float(barycentric_floor))


def separation_direction(points):
    """Minimum joint translation to the boundary of the two full triangles' difference."""
    first, second = (millimetres(points[ids]) for ids in (SARTORIUS, TFL))
    a, b = (np.roll(tri, -1, axis=0) - tri for tri in (first, second))
    axes = [np.cross(a[0], a[1]), np.cross(b[0], b[1])]
    axes.extend(np.cross(x, y) for x in a for y in b)
    differences = (second[:, None] - first).reshape(9, 3)
    radius2, outward = support_plane(differences, axes)
    unit = np.asarray(outward, dtype=float)
    # TFL - sartorius must move opposite the nearest outward normal.
    return unit / np.linalg.norm(unit), radius2


def tendon_bisector(points, faces):
    """Separate the opposite edge at two adjacent, differently oriented tendon sheets."""
    triangles = points[faces[[115436, 115442]]].astype(float)
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    motion = normals[0] - normals[1]
    return motion / np.linalg.norm(motion)


def build(name):
    parent = SHARED / 'heatsy-squat.glb'
    if sha(parent) != SHARED_SHA or sha(CONTROL/'heatsy-squat.glb') != CONTROL_SHA:
        raise ValueError('Expected the shared attachment and its pinned thigh control')
    doc, original = load(parent)
    primitive, = doc['meshes'][0]['primitives']
    attrs = primitive['attributes']
    faces = accessor(doc, original, primitive['indices']).reshape(-1, 3)
    np.testing.assert_array_equal(faces[list(FACES)], [SARTORIUS, TFL])
    points = accessor(doc, original, attrs['POSITION'])
    normal, radius2 = separation_direction(points)
    bisector = tendon_bisector(points, faces)
    positions = points.copy()
    parts = accessor(doc, original, attrs['_PART_ID']).ravel()
    moved = []
    shifts = [(95, SARTORIUS, normal), (103, TFL, -normal),
              (95, [62971], bisector), (95, [62978], -bisector)]
    for part, vertices, direction in shifts:
        for vertex in vertices:
            # Keep any co-located corners of this muscle together.
            matches = np.flatnonzero((parts == part) & (points == points[vertex]).all(axis=1))
            positions[matches] = points[matches] + direction * EXPORT_TRAVEL_M
            moved.extend(matches.tolist())
    changed = np.flatnonzero(np.any(positions != points, axis=1))
    travel = np.linalg.norm(positions.astype(float) - points, axis=1)
    if set(changed) != set(moved) or not travel.max() < float(CAP_TRAVEL_MM) / 1000:
        raise ValueError('Packed source displacement exceeds the bounded family')
    out = run_folder(name)
    out.mkdir(parents=True, exist_ok=False)
    binary = bytearray(original)
    attrs['POSITION'] = add(doc, binary, positions, 'VEC3')
    path = out/'heatsy-squat.glb'
    save(path, doc, binary)
    digest = sha(path)
    recipe = dict(shared_control_sha256=SHARED_SHA, faces=FACES, changed_position_rows=changed.tolist(),
                  scope='Isolated rest-position diagnostic on the shared attachment; rigid skin weights retained.',
                  target_mm=EXPORT_TRAVEL_M * 1000, reference_cap_travel_limit_mm=float(CAP_TRAVEL_MM),
                  signed_sartorius_direction=normal.tolist(), rest_penetration_squared_mm2=str(radius2),
                  tendon_sheet_faces=[115436, 115442], tendon_vertices=[62971, 62978],
                  opposite_tendon_direction=bisector.tolist(),
                  maximum_decoded_rest_travel_mm=float(travel.max() * 1000))
    for name in ('NOTICE.md', 'LICENSE', 'IMPORTER-NOTICE.md', 'MOTION-CODE-MIT.txt', 'sample-indices.json'):
        shutil.copyfile(SHARED/name, out/name)
    for name in ('provenance.json', 'retarget.json'):
        metadata = read(SHARED/name)
        if metadata['glb_sha256'] != SHARED_SHA:
            raise ValueError('Unexpected source metadata')
        metadata.update(glb_sha256=digest, interface_adjustment=recipe, interface_code_sha256=sha(Path(__file__)),
                        geometry_and_anatomy_unchanged=False, anatomy_approved=False,
                        movement_approved=False, public_ready=False)
        record(out/name, metadata)
    print('Exported', path, digest, recipe, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
