"""Lay out the two private shirt prints and check the saved glTF base colour."""
from io import BytesIO

import numpy as np
from PIL import Image

from athlete_graphite import image_bytes
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import accessor


SIZE = (2048, 1024)
FABRIC = (36, 37, 39)
MARGIN = 8
# Atlas centre, rectangle (including transparent pixels), standing XY in
# metres, texels/metre. Camera right is +X in front and -X at the back.
PRINTS = {
    'chest': ((628, 351), (128, 80), (.090, 1.339), 1280),
    'back': ((1536, 435), (384, 374), (0., 1.269), 1380),
}


def panels(standing, faces, corners):
    """Project once after lowering the arms. Never reproject while animating."""
    a, b, c = standing[faces].transpose(1, 0, 2)
    x, y, z = ((a+b+c)/3).T
    normal = np.cross(b-a, c-a)
    facing = normal[:, 2] / np.linalg.norm(normal, axis=1)
    masks = {
        'chest': (z > .075) & (facing > .05) & (x > .01) & (x < .16) & (abs(y-1.33) < .062),
        'back': (z < .028) & (facing < -.05) & (abs(x) < .16) & (abs(y-1.266) < .165),
    }
    # Reserve the unprinted left strip for the cut MPFB UVs and neck binding.
    pixels = corners * [450, 1024]
    for name, mask in masks.items():
        center, _, origin, scale = PRINTS[name]
        xy = standing[faces[mask], :2] - origin
        pixels[mask] = center + xy * [scale if name == 'chest' else -scale, -scale]
    return pixels / SIZE


def texel_faces(triangles, center, size, margin=MARGIN):
    """Rasterize texel centres once, using a half-open rule on shared edges."""
    width, height = np.array(size) + 2*margin
    local = triangles - (np.array(center) - [width//2, height//2]) - .5
    lo = np.ceil(local.min(1)).astype(int).clip(0, [width, height])
    hi = (np.floor(local.max(1)).astype(int)+1).clip(0, [width, height])
    spans = hi-lo
    counts = spans.prod(1)
    face = np.repeat(np.arange(len(counts)), counts)
    offset = np.arange(len(face)) - np.repeat(np.cumsum(counts)-counts, counts)
    x = lo[face, 0] + offset % spans[face, 0]
    y = lo[face, 1] + offset // spans[face, 0]
    a = local[face]
    dx, dy = (np.roll(a, -1, axis=1)-a).transpose(2, 0, 1)
    edge = (x[:, None]-a[:, :, 0])*dy - (y[:, None]-a[:, :, 1])*dx
    include = (dy > 0) | ((dy == 0) & (dx < 0))
    inside = ((edge > 0) | ((edge == 0) & include)).all(axis=1)
    flat = (y*width+x)[inside]
    if not np.all(np.bincount(flat, minlength=width*height) == 1):
        raise ValueError('Missing or duplicated print texel')
    owners = np.empty((height, width), dtype=int)
    owners.ravel()[flat] = face[inside]
    return owners[margin:margin+size[1], margin:margin+size[0]]


def albedo(rgb):
    # Report sRGB codes separately from linear-light relative luminance.
    s = rgb/255.
    linear = np.where(s <= .04045, s/12.92, ((s+.055)/1.055)**2.4)
    return dict(texels=len(rgb), median_srgb=np.median(rgb, axis=0).tolist(),
                median_linear_y=float(np.median(linear @ [.2126, .7152, .0722])))


def verify_prints(doc, blob, expected_png):
    """Follow the exported material, vertex multipliers, UVs and skin back to the ink."""
    tee, = doc['meshes'][1]['primitives']
    material = doc['materials'][tee['material']]
    pbr = material['pbrMetallicRoughness']
    texture = pbr['baseColorTexture']
    png = image_bytes(doc, blob, texture['index'])
    if (png != expected_png or texture != {'index': 3} or
            pbr.get('baseColorFactor', [1]*4) != [1]*4 or material.get('alphaMode', 'OPAQUE') != 'OPAQUE'):
        raise ValueError('Changed print albedo or texture binding')
    atlas = np.asarray(Image.open(BytesIO(png)), dtype=int)
    nodes = [n if n.get('mesh', 1) == 1 else {} for n in doc['nodes']]
    part = body({**doc, 'nodes': nodes}, blob)
    attrs, faces = part['attributes'], part['tri']
    uv = attrs['TEXCOORD_0'][faces] * SIZE
    if not (np.all((uv >= 0) & (uv <= SIZE)) and np.all(np.linalg.det(uv[:, 1:]-uv[:, :1]) < 0)):
        raise ValueError('Reversed or collapsed tee UV')
    # The print is laid out at animation time zero. A GLB opened without
    # an active action can have a different cut and different mesh weights.
    animation, = doc['animations']
    channel, = [c for c in animation['channels'] if c['target']['path']=='weights'
                and doc['nodes'][c['target']['node']].get('mesh')==1]
    sampler = animation['samplers'][channel['sampler']]
    times = accessor(doc,blob,sampler['input']).ravel()
    if times[0] != 0 or sampler['interpolation'] != 'LINEAR':
        raise ValueError('Unexpected print placement clock')
    first = accessor(doc,blob,sampler['output']).reshape(len(times),len(tee['targets']))[0]
    position = attrs['POSITION'].astype(float)
    for weight, target in zip(first,tee['targets'],strict=True):
        if weight:
            position += weight * accessor(doc,blob,target['POSITION'])
    standing = posed_vertices({**part,'attributes':{**attrs,'POSITION':position}}, Clip(doc, blob).world(0))
    report = {}
    for name, (center, size, origin, scale) in PRINTS.items():
        owners = texel_faces(uv, center, size)
        ids = np.unique(owners)
        sign = 1 if name == 'chest' else -1
        xy = standing[faces[ids], :2]
        projected = origin + (uv[ids]-center) * [sign/scale, -1/scale]
        error = float(np.max(abs(xy-projected)))
        if error > 1e-6 or not np.all(sign*(standing[faces[ids], 2]-.035) > 0):
            raise ValueError('Wrong standing print position or orientation')
        if not np.all(attrs['COLOR_0'][faces[ids]] == 1):
            raise ValueError('Vertex colour tints the print')
        x, y = np.array(center)-np.array(size)//2
        rgb = atlas[y:y+size[1], x:x+size[0]].reshape(-1, 3)
        r, g, b = rgb.T
        inks = {'orange': (r >= 120) & (r-g > 75)}
        if name == 'back':
            inks['cream'] = (r > 180) & (g > 145) & (b > 110)
        if not all(mask.any() for mask in inks.values()):
            raise ValueError('Missing ink')
        report[name] = dict(rectangle_texels=owners.size, changed_texels=int((rgb != FABRIC).any(1).sum()),
                            triangles=len(ids), standing_center_m=list(origin), max_xy_error_m=error,
                            size_mm=(np.array(size)*1000/scale).tolist(),
                            inks={key: albedo(rgb[mask]) for key, mask in inks.items()})
    return dict(fabric=albedo(atlas[:, :450].reshape(-1, 3)), margin_texels=MARGIN, panels=report)
