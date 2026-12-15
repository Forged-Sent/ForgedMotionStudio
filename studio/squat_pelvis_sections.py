"""Draw homologous sections through the two measured MPFB control intersections."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities_validate import sha


def clipped_segments(points, origin, normal):
    distance = (points - origin) @ normal
    signs = distance >= 0
    sides = signs != np.roll(signs, -1, axis=1)
    selected = np.flatnonzero(sides.sum(axis=1) == 2)
    i, j = np.nonzero(sides[selected])
    source = selected[i]
    other = (j + 1) % 3
    alpha = distance[source, j] / (distance[source, j] - distance[source, other])
    ends = points[source, j] + alpha[:, None] * (points[source, other] - points[source, j])
    return selected, ends.reshape(-1, 2, 3)


def normalized(vector):
    length = np.linalg.norm(vector)
    if not np.isfinite(length) or length < 1e-12:
        raise ValueError('Degenerate control witness plane')
    return vector / length


def slice_view(pair):
    a, b = pair
    na, nb = [normalized(np.cross(p[1] - p[0], p[2] - p[0])) for p in pair]
    axis = normalized(np.cross(na, nb))
    # Both triangles yield intervals on their common plane-intersection line.
    # Cut perpendicular to that line, midway inside their *overlap*.
    _, ab = clipped_segments(pair[:1], b[0], nb)
    _, ba = clipped_segments(pair[1:], a[0], na)
    ab, ba = ab.reshape(2, 3), ba.reshape(2, 3)
    limits = [np.sort(span @ axis) for span in (ab, ba)]
    low, high = max(interval[0] for interval in limits), min(interval[1] for interval in limits)
    if not high > low:
        raise ValueError('Named control triangles have no proper intersection segment')
    origin = ab[0] + ((low + high) / 2 - ab[0] @ axis) * axis
    ref = [0, 1, 0] if abs(axis[1]) < .95 else [0, 0, 1]
    right = normalized(np.cross(ref, axis))
    up = normalized(np.cross(axis, right))
    return dict(origin=origin.tolist(), normal=axis.tolist(), right=right.tolist(), up=up.tolist(),
                control_intersection_length_mm=float((high-low)*1000))


def figure(out, name, view, data, panels, titles=('Counterbalance control', 'Pelvis candidate'),
           parts=('Trunk', 'Thigh')):
    origin = np.asarray(view['origin'])
    normal = np.asarray(view['normal'])
    basis = np.array([view['right'], view['up']]).T
    width = .035 if name == 'medial-onset' or 'knee' in name else .085
    colors = ['#ffbe69', '#65daff']
    images = []
    for size in (320, 960):
        font = ImageFont.load_default(size=round(size * .037))
        small = ImageFont.load_default(size=round(size * .03))
        page = Image.new('RGB', (size * 2, size), '#131c25')
        for i, points in enumerate(panels.values()):
            im = Image.new('RGB', (size, size), '#131c25')
            draw = ImageDraw.Draw(im)
            ids, xyz = clipped_segments(points[data['tri']], origin, normal)
            xy = ((xyz - origin) @ basis) * [size / width, -size / width] + size / 2
            visible = np.all((xy.min(axis=1) <= size) & (xy.max(axis=1) >= 0), axis=1)
            for segment in xy[visible]:
                draw.line(segment.ravel().tolist(), fill='#8995a3', width=max(1, round(size*.0025)))
            for j, face in enumerate(view['faces']):
                for segment in xy[ids == face]:
                    draw.line(segment.ravel().tolist(), fill=colors[j], width=round(size*.0065))
            draw.rectangle((0, 0, size, size * .18), fill='#131c25')
            draw.text((size*.035, size*.02), titles[i], font=font, fill='white')
            draw.text((size*.035, size*.078), f"{name.replace('-', ' ')}   {view['seconds']:.3f} s",
                      font=small, fill='#c4cfdb')
            x = size*.035
            for j, (part, face) in enumerate(zip(parts, view['faces'])):
                text = f'{part} {face}'
                draw.text((x, size*.121), text, font=small, fill=colors[j])
                x += draw.textlength(text, font=small) + size*.045
            length = .005 if width < .05 else .01
            x, y = size*.045, size*.92
            draw.line([x, y, x+length*size/width, y], fill='white', width=max(1, round(size*.004)))
            draw.text((x, y+size*.009), f'{length*1000:.0f} mm', font=small, fill='white')
            page.paste(im, (size * i, 0))
        path = out / f'{name}-section-{size}.png'
        page.save(path)
        images.append(dict(file=path.name, sha256=sha(path), pixels_per_panel=size, field_width_m=width))
    return images


def edge_projection(out, data, panels, edges, titles):
    """Project one welded triangle ring into the same local plane for both skins."""
    rest = data['attributes']['POSITION']
    _, first, weld = np.unique(rest, axis=0, return_index=True, return_inverse=True)
    triangles = weld[data['tri']]
    selected = np.flatnonzero(np.isin(triangles, weld[edges]).any(axis=1))
    ring = triangles[selected]
    lines = np.unique(np.sort(np.concatenate([ring[:, [i, (i+1)%3]] for i in range(3)]), axis=1), axis=0)
    lines = first[lines]
    control = panels['control'][edges]
    center = control.mean(axis=(0, 1))
    up = normalized(control[2, 1] - control[2, 0])
    right = control[-1].mean(axis=0) - control[0].mean(axis=0)
    right = normalized(right - (right @ up)*up)
    basis = np.stack((right, up), axis=1)
    width = .018
    lengths = np.linalg.norm(rest[edges[:, 1]].astype(float) - rest[edges[:, 0]], axis=1)
    ratios = {key: np.linalg.norm(p[edges[:, 1]] - p[edges[:, 0]], axis=1)/lengths for key,p in panels.items()}
    if not (ratios['control'] < .5).all():
        raise ValueError('Expected the five original short edges at bottom')
    images = []
    for size in (320, 960):
        image = Image.new('RGB', (2*size, size), '#131c25')
        font = ImageFont.load_default(size=round(size*.039))
        small = ImageFont.load_default(size=round(size*.032))
        for i, (key, points) in enumerate(panels.items()):
            panel = Image.new('RGB', (size, size), '#131c25')
            draw = ImageDraw.Draw(panel)
            xy = (points-center) @ basis * [size/width, -size/width] + size/2
            for segment in xy[lines]:
                draw.line(segment.ravel().tolist(), fill='#77828c', width=max(1, round(size*.003)))
            for segment in xy[edges]:
                draw.line(segment.ravel().tolist(), fill='#ffbe69', width=max(2, round(size*.010)))
            draw.rectangle((0,0,size,size*.17), fill='#131c25')
            draw.text((size*.035,size*.02), titles[i], fill='white', font=font)
            low, high = ratios[key].min(), ratios[key].max()
            draw.text((size*.035,size*.085), f'3D length / bind    {low:.3f} to {high:.3f}', fill='#ffbe69', font=small)
            y = size*.915
            draw.line([size*.045,y,size*(.045+.002/width),y], fill='white', width=max(1, round(size*.004)))
            draw.text((size*.045,y+size*.009), '2 mm', fill='white', font=small)
            image.paste(panel, (i*size,0))
        path = out / f'abdominal-edge-projection-{size}.png'
        image.save(path)
        images.append(dict(file=path.name, sha256=sha(path), pixels_per_panel=size))
    return dict(vertices=edges.tolist(), bind_lengths_mm=(lengths*1000).tolist(),
                posed_over_bind={k:v.tolist() for k,v in ratios.items()}, incident_faces=selected.tolist(),
                projection=dict(origin=center.tolist(), right=right.tolist(), up=up.tolist(), field_width_m=width),
                images=images)
