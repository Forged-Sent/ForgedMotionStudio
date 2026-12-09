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


def figure(out, name, view, data, panels):
    origin = np.asarray(view['origin'])
    normal = np.asarray(view['normal'])
    basis = np.array([view['right'], view['up']]).T
    width = .035 if name == 'medial-onset' else .085
    colors = ['#ffbe69', '#65daff']
    images = []
    for size in (320, 960):
        font = ImageFont.load_default(size=round(size * .037))
        small = ImageFont.load_default(size=round(size * .03))
        page = Image.new('RGB', (size * 2, size), '#131c25')
        for i, (label, points) in enumerate(panels.items()):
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
            title = 'Counterbalance control' if label == 'control' else 'Pelvis candidate'
            draw.text((size*.035, size*.02), title, font=font, fill='white')
            draw.text((size*.035, size*.078), f"{name.replace('-', ' ')}   {view['seconds']:.3f} s",
                      font=small, fill='#c4cfdb')
            x = size*.035
            for j, (part, face) in enumerate(zip(('Trunk', 'Thigh'), view['faces'])):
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
