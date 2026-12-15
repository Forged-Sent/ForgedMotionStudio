"""Matched orthographic views of the exported left sartorius and TFL."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from heatsy_gltf import accessor, load
from heatsy_squat import sample


# Proper incoming pairs from the standing fixed-cap proof on the identified
# thigh-basis topology. Outlines identify the same faces in both panels.
CAP_PAIRS = np.array([
    (115426, 140088), (115427, 140088), (115436, 140069), (115436, 140088),
    (115438, 140087), (115439, 140087), (115440, 140069), (115442, 140069),
    (115442, 140088), (115446, 140085),
])


def render_interface(out, control_path, candidate_path):
    models = [load(path) for path in (control_path, candidate_path)]
    faces, parts = [], []
    for doc, blob in models:
        primitive, = doc['meshes'][0]['primitives']
        faces.append(accessor(doc, blob, primitive['indices']).reshape(-1, 3))
        parts.append(accessor(doc, blob, primitive['attributes']['_PART_ID']).ravel())
    np.testing.assert_array_equal(faces[0], faces[1])
    np.testing.assert_array_equal(parts[0], parts[1])
    tri, part = faces[0], parts[0]
    if not (part[tri[CAP_PAIRS[:, 0]]] == 95).all() or not (part[tri[CAP_PAIRS[:, 1]]] == 103).all():
        raise ValueError('Standing historical witness faces changed identity')
    vertices = np.flatnonzero(np.isin(part, [95, 103]))
    face_ids = np.flatnonzero(np.isin(part[tri[:, 0]], [95, 103]))
    local = np.searchsorted(vertices, tri[face_ids])
    highlighted = np.searchsorted(face_ids, np.unique(CAP_PAIRS))
    focus = np.unique(local[highlighted])
    colors = np.where(part[tri[face_ids, 0], None] == 95, [248, 159, 127], [113, 206, 222])
    measurements = {}
    for pose, seconds in [('standing', 0.), ('bottom', 1.5)]:
        positions = [sample(doc, blob, seconds, indices=vertices)[0] for doc, blob in models]
        if not np.isfinite(positions).all():
            raise ValueError('Nonfinite geometry in matched interface views')
        displacement = np.linalg.norm(positions[0] - positions[1], axis=1)
        measurements[pose] = {'seconds': seconds, 'maximum_displacement_mm': {
            str(code): float(displacement[part[vertices] == code].max() * 1000) for code in (95, 103)}}
        views = [('front', [0., 0., 1.]), ('oblique', [2.25, .175, 2.65])]
        if pose == 'standing':
            views.append(('cap', [2.25, .175, 2.65]))
        for view, direction in views:
            forward = np.asarray(direction) / np.linalg.norm(direction)
            right = np.cross([0, 1, 0], forward)
            right /= np.linalg.norm(right)
            basis = np.column_stack((right, -np.cross(forward, right), forward))
            camera = [points @ basis for points in positions]
            frame = np.concatenate([points[focus, :2] if view == 'cap' else points[:, :2] for points in camera])
            center = (frame.min(axis=0) + frame.max(axis=0)) / 2
            span = float(np.ptp(frame, axis=0).max() * 1.34)
            if span <= 0:
                raise ValueError('Empty projection')
            measurements[pose][view] = dict(axes=basis.T.tolist(), center_projected_m=center.tolist(),
                                              field_width_m=span)
            for size in (320, 960):
                figure = Image.new('RGB', (2 * size, size))
                font = ImageFont.load_default(size=max(12, size // 37))
                for i, (label, points) in enumerate(zip(('Thigh control', 'Shared attachment'), camera)):
                    panel = Image.new('RGB', (size, size), '#151c26')
                    draw = ImageDraw.Draw(panel)
                    xy = (points[:, :2] - center) * (size / span) + size / 2
                    polygons = points[local]
                    normals = np.cross(polygons[:, 2] - polygons[:, 0], polygons[:, 1] - polygons[:, 0])
                    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-15)
                    light = np.clip(.57 + .30 * normals[:, 2] - .14 * normals[:, 1], .25, 1.)
                    shades = (colors * light[:, None]).astype(int).tolist()
                    screen = xy[local].reshape(len(local), 6).tolist()
                    for j in np.argsort(polygons[:, :, 2].mean(axis=1), kind='stable'):
                        draw.polygon(screen[j], fill=tuple(shades[j]))
                    if view == 'cap':
                        for j in highlighted:
                            draw.polygon(screen[j], outline='#fff49a', width=max(1, size // 450))
                    draw.rectangle((0, 0, size, size * .09), fill='#151c26')
                    draw.text((size * .025, size * .015), f'{label}  /  {pose}  /  {view}', fill='white', font=font)
                    draw.rectangle((0, size * .92, size, size), fill='#151c26')
                    draw.text((size * .025, size * .935), 'Sartorius', fill='#f89f7f', font=font)
                    draw.text((size * .23, size * .935), 'TFL', fill='#71cede', font=font)
                    if view == 'cap':
                        draw.text((size * .37, size * .935), 'Prior witness faces', fill='#fff49a', font=font)
                    figure.paste(panel, (i * size, 0))
                figure.save(out / f'interface-{pose}-{view}-{size}.png')
    return dict(method='Depth-sorted exported triangles. Shared orthographic camera per pair. '
                       'Yellow outlines show historical face identities independently of current contact.',
                standing_one_sided_pairs=CAP_PAIRS.tolist(), poses=measurements)
