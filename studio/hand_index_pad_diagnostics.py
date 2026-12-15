"""Face-level inspection of the existing distal index target on the fixed shaft."""

import csv

import numpy as np

from hand_contact_geometry import _point_triangle
from hand_coupled_grip_ik import connected_triplets
from hand_rigid_placement import connected_contact_faces, patch_samples, triangle_normals
from hand_transverse_grip import CONTACT_BANDS, shaft_faces
from head_support_validate import surface_gap


def samples(triangles):
    return np.concatenate((triangles, triangles.mean(axis=1, keepdims=True)), axis=1)


def face_margins(triangles, polygon, half, band):
    """Signed gate margins in metres, with normal slack scaled by 10 mm."""
    normals, _ = triangle_normals(triangles)
    gap, opposition, exposed = patch_samples(triangles, normals, polygon, half)
    axial = half - np.abs(triangles[:, :, 0]).max(axis=1)
    margins = np.minimum.reduce((band - gap.max(axis=1), (-.5 - opposition.max(axis=1)) * .010, axial))
    qualifying = ((gap <= band) & (opposition <= -.5) & exposed).all(axis=1)
    return margins, qualifying, gap, opposition, exposed


def enters_solid(triangle, normals, offsets):
    """Clip the entire triangle to a convex solid and distinguish interior from touch."""
    polygon = np.asarray(triangle, dtype=float)
    distances = polygon @ normals.T - offsets
    if (distances > 0).all(axis=0).any():
        return False
    for normal, offset in zip(normals, offsets):
        signed = polygon @ normal - offset
        inside = signed <= 0
        if inside.all():
            continue
        if not inside.any():
            return False
        result = []
        for i in range(len(polygon)):
            j = (i + 1) % len(polygon)
            if inside[i]:
                result.append(polygon[i])
            if inside[i] != inside[j]:
                t = signed[i] / (signed[i] - signed[j])
                result.append(polygon[i] + t * (polygon[j] - polygon[i]))
        polygon = np.asarray(result)
    # A convex combination is strictly inside if the clipped polygon has any
    # strictly interior point. This bias only distinguishes numerical touch.
    return bool(np.max(polygon.mean(axis=0) @ normals.T - offsets) < -1e-9)


def diagnose_pad(case, grip):
    scene = grip.scene
    ids = scene.face_ids['index']
    faces = case['data']['tri'][ids]
    weld = scene.thumb_rig.weld
    eq = grip.equipment
    posed = (case['posed'][faces] - eq[:3, 3]) @ eq[:3, :3]
    rest = case['data']['attributes']['POSITION'][faces]
    points = samples(posed)
    margins, qualifies, gaps, dots, exposed = face_margins(posed, scene.polygon, scene.half, CONTACT_BANDS['index'])
    normals, area = triangle_normals(posed)
    _, area0 = triangle_normals(rest)
    posed_lengths = np.linalg.norm(posed - np.roll(posed, -1, axis=1), axis=2)
    edge_ratio = posed_lengths / np.linalg.norm(rest - np.roll(rest, -1, axis=1), axis=2)
    quality = 4 * np.sqrt(3) * area / (posed_lengths**2).sum(axis=1)
    groups = connected_contact_faces(faces, weld, qualifies)
    group_ids = {i: number for number, group in enumerate(groups, 1) for i in group}
    shaft = scene.parts[1]
    shaft_triangles = shaft['triangles'][shaft_faces(shaft['triangles'])]
    rows = []
    for i, face_id in enumerate(ids):
        distance_fail = gaps[i].max() > CONTACT_BANDS['index']
        normal_fail = dots[i].max() > -.5
        neighbors = np.flatnonzero(np.isin(weld[faces], weld[faces[i]]).sum(axis=1) == 2)
        depth = -np.max(points[i] @ shaft['normals'].T - shaft['offsets'], axis=1)
        reasons = [label for label, failed in (('distance', distance_fail), ('normals', normal_fail),
                                               ('exposed span', not exposed[i].all())) if failed]
        rows.append(dict(face_id=int(face_id), vertices=faces[i].tolist(), tissue_normal_shaft_frame=normals[i].tolist(),
                         corner_gap_mm=(gaps[i, :3] * 1000).tolist(), centroid_gap_mm=float(gaps[i, 3] * 1000),
                         normal_dots=dots[i].tolist(), exposed=exposed[i].tolist(),
                         welded_neighbors=ids[neighbors].tolist(), qualifying_neighbors=ids[neighbors[qualifies[neighbors]]].tolist(),
                         qualifying_component=group_ids.get(i), component_size=len(groups[group_ids[i]-1]) if i in group_ids else 0,
                         face_qualifies=bool(qualifies[i]), failure_reasons=reasons, margin_mm=float(margins[i] * 1000),
                         triangular_shaft_penetration=enters_solid(posed[i], shaft['normals'], shaft['offsets']),
                         sample_depth_mm=(np.maximum(depth, 0) * 1000).tolist(),
                         negative_head_gap_mm=1000 * surface_gap(posed[i:i+1], scene.parts[0]['triangles']),
                         positive_head_gap_mm=1000 * surface_gap(posed[i:i+1], scene.parts[-1]['triangles']),
                         edge_ratios=edge_ratio[i].tolist(), area_ratio=float(area[i] / area0[i]),
                         triangle_quality=float(quality[i])))
    triplets = connected_triplets(faces, weld)
    oriented = ((dots <= -.5) & exposed).all(axis=1)
    oriented_triplets = triplets[oriented[triplets].all(axis=1)]
    if not len(oriented_triplets):
        return dict(faces=rows, best_oriented_triplet=None)
    best = oriented_triplets[np.argmin(gaps.max(axis=1)[oriented_triplets].max(axis=1))]
    fi, si = np.unravel_index(gaps[best].argmax(), (3, 4))
    sample = points[best[fi], si]
    target = _point_triangle(np.broadcast_to(sample, (len(shaft_triangles), 3)), shaft_triangles)
    closest = target[np.argmin(np.linalg.norm(target - sample, axis=1))]
    return dict(faces=rows, best_oriented_triplet=dict(face_ids=ids[best].tolist(),
                worst_sample_face=int(ids[best[fi]]), worst_sample_index=int(si),
                maximum_sample_gap_mm=float(gaps[best].max() * 1000), maximum_normal_dot=float(dots[best].max()),
                hand_point_world_m=(eq[:3, :3] @ sample + eq[:3, 3]).tolist(),
                shaft_point_world_m=(eq[:3, :3] @ closest + eq[:3, 3]).tolist()))


def write_face_table(path, rows):
    with path.open('x', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Face', 'Corner A mm', 'Corner B mm', 'Corner C mm', 'Centroid mm',
                         'Normal dot A', 'Normal dot B', 'Normal dot C', 'Normal dot centroid',
                         'Exposed A', 'Exposed B', 'Exposed C', 'Exposed centroid', 'Face qualifies',
                         'Qualifying component faces', 'Welded neighbors', 'Qualifying neighbors', 'Failures',
                         'Enters shaft solid', 'Deepest sample mm', 'Negative head gap mm', 'Positive head gap mm',
                         'Edge AB ratio', 'Edge BC ratio', 'Edge CA ratio', 'Area ratio', 'Triangle quality (0 to 1)'])
        for row in rows:
            writer.writerow([row['face_id'], *row['corner_gap_mm'], row['centroid_gap_mm'], *row['normal_dots'],
                             *row['exposed'], row['face_qualifies'], row['component_size'],
                             ' '.join(map(str, row['welded_neighbors'])), ' '.join(map(str, row['qualifying_neighbors'])),
                             ' / '.join(row['failure_reasons']), row['triangular_shaft_penetration'], max(row['sample_depth_mm']),
                             row['negative_head_gap_mm'], row['positive_head_gap_mm'], *row['edge_ratios'], row['area_ratio'],
                             row['triangle_quality']])
