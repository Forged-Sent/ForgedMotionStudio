"""Audit --loop --prints against the private PNGs and actual Three.js surfaces."""
import argparse
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image

from athlete_apparel import ART, ARTWORK, atlas, gray
from athlete_frame_check import frames
from athlete_prints import FABRIC, PRINTS, SIZE, texel_faces, verify_prints
from hand_capabilities_validate import Clip
from heatsy_gltf import accessor, load


def project(points, shot, width):
    # Match Exercise Studio's square 35 degree perspective camera. No image
    # registration, scaling or search for a favourable crop.
    origin = np.array(shot['camera'], dtype=float)
    forward = shot['target'] - origin
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 1, 0])
    right /= np.linalg.norm(right)
    axes = np.stack([right, np.cross(forward, right)], axis=1)
    rays = points - origin
    depth = rays @ forward
    if not np.all((depth > .05) & (depth < 30)):
        raise ValueError('Print crosses a camera plane')
    return (1 + (rays @ axes) / depth[..., None] / np.tan(np.deg2rad(17.5))) * width/2


def samples(name, uv, tri, rgb):
    raw = (ART/(name+'.png')).read_bytes()
    if gray.digest(raw) != ARTWORK[name][0]:
        raise ValueError('Wrong source artwork')
    src = np.asarray(Image.open(BytesIO(raw)).convert('RGBA'), float)
    reference = ((src[:, :, :3]-FABRIC)*src[:, :, 3:]) @ [.2126, .7152, .0722]
    center, size, _, _ = PRINTS[name]
    # Pick the atlas texel nearest each original pixel centre and include
    # the exact texel targeted by the detail camera as the last point.
    ij = np.indices(reference.shape)[::-1].reshape(2, -1).T
    xy = ((ij+.5)*size/reference.shape[::-1]).astype(int)
    x, y = np.vstack([xy, np.array(size)//2]).T
    face = texel_faces(uv, center, size)[y, x]
    u, v = np.stack([x, y]) + (center-np.array(size)//2)[:, None]
    corners = uv[face]
    delta = np.stack([u, v], axis=1)+.5-corners[:, 0]
    ab = np.linalg.solve((corners[:, 1:]-corners[:, :1]).transpose(0, 2, 1), delta[:, :, None])[:, :, 0]
    weights = np.column_stack((1-ab.sum(1), ab))
    if not np.all(weights >= -1e-10):
        raise ValueError('Invalid panel triangle')
    # Measure colour inside ink strokes. Edges include mip filtering and
    # background. Keep them in the independent orientation comparison.
    neighbors = np.stack([rgb[v+j, u+i] for i in (-1,0,1) for j in (-1,0,1)])
    interior = np.ptp(neighbors, axis=0).max(1) <= 8
    r, g, b = rgb[v, u].T
    masks = {'orange':interior & (r >= 120) & (r-g > 75),
             'fabric':interior & (rgb[v, u] == FABRIC).all(1)}
    if name == 'back':
        masks['cream'] = interior & (r > 180) & (g > 145) & (b > 110)
    return reference, tri[face], weights, rgb[v, u], masks


def check_albedo(actual, colors, masks):
    # Allow interpolation and 8-bit rounding on the interior samples only.
    # Lit fabric can still correlate strongly with the art but is much darker.
    result = {}
    for name, mask in masks.items():
        if not mask.any():
            raise ValueError('No interior samples for ' + name)
        observed = actual[mask].astype(float)
        error = float(np.mean(abs(observed-colors[mask])))
        if not error <= 3:
            raise ValueError(f'Unlit {name} differs from the atlas by {error:.2f} sRGB levels')
        result[name] = dict(count=int(mask.sum()), median_srgb=np.median(observed, axis=0).tolist(),
                            mean_abs_error=error)
    return result


def measure(folder, shot, width, points, reference, colors, masks):
    if Path(shot['file']).name != shot['file'] or not shot['file'].endswith('.png'):
        raise ValueError('Expected a local PNG')
    raw = (folder/shot['file']).read_bytes()
    image = Image.open(BytesIO(raw))
    if image.size != (width, width) or gray.digest(raw) != shot['sha256']:
        raise ValueError('Changed Studio capture')
    screen = project(points, shot, width)
    margin = float(np.minimum(screen, width-screen).min())
    if not margin > 0:
        raise ValueError('Clipped print')
    x, y = screen.astype(int).T
    actual = np.asarray(image.convert('RGB'))[y, x].astype(int)
    observed = actual[:-1] @ [.2126, .7152, .0722]
    direct, mirror, flip = (float(np.corrcoef(ref.ravel(), observed)[0, 1])
                            for ref in (reference, reference[:, ::-1], reference[::-1]))
    if not np.isfinite([direct, mirror, flip]).all() or not direct > max(0, mirror, flip):
        raise ValueError('Unrecognizable or reversed print in ' + shot['file'])
    row = dict(file=shot['file'], upright=direct, mirrored=mirror, flipped=flip,
               margin_px=margin, width_px=float(np.ptp(screen[:, 0])))
    if shot.get('study') in ('detail', 'albedo'):
        row['anchor_error_m'] = float(np.linalg.norm(points[-1]-shot['target']))
        if not row['anchor_error_m'] < 1e-5:
            raise ValueError('Camera lost its skinned texel')
    if shot.get('study') == 'albedo':
        row['interior'] = check_albedo(actual, colors, masks)
    return row


def audit(folder, model=gray.LANE/'apparel-v11/apparel.glb'):
    sha = gray.digest(model.read_bytes())
    timeline = frames(folder, sha, gray.PARENT_SHA, 4)
    doc, binary = load(model)
    albedo = verify_prints(doc, binary, atlas())
    rgb = np.asarray(Image.open(BytesIO(gray.image_bytes(doc, binary, 3))), int)
    tee, = doc['meshes'][1]['primitives']
    tri = accessor(doc, binary, tee['indices']).reshape(-1,3)
    uv = accessor(doc, binary, tee['attributes']['TEXCOORD_0'])[tri]*SIZE
    data = {k:samples(k, uv, tri, rgb) for k in PRINTS}
    capture = (folder/'journey.json').read_bytes()
    shots = {}
    for view in json.loads(capture)['views']:
        for s in view['captures'] + view['prints']:
            if s['model'] == sha:
                shots[view['width'], s['time'], s['view'], s.get('study','normal')] = s
    clip = Clip(doc, binary)
    rows = []
    for t, frame in timeline.items():
        raw = (folder/f"surface-{frame['frame']}-1.f32").read_bytes()
        if gray.digest(raw) != frame['files'][1]['hash']:
            raise ValueError('Changed Studio tee positions')
        posed = np.frombuffer(raw, '<f4').reshape(-1,3)
        world = clip.world(t)
        left, right = [np.asarray(world[clip.by_name['shoulder01.'+side]])[:3,3] for side in 'LR']
        lateral = (left-right)/np.linalg.norm(left-right)
        for name, (reference, faces, weights, colors, masks) in data.items():
            points = np.einsum('ij,ijk->ik', weights, posed[faces])
            offset = (points-(left+right)/2) @ lateral
            front = name == 'chest'
            if not (offset.min() > 0 if front else offset.min() < 0 < offset.max()):
                raise ValueError('Wrong anatomical side')
            row = dict(time=t, panel=name, left_mm=[1000*offset.min(), 1000*offset.max()], views=[])
            close, far = ('chest','front') if front else ('back-print','rear')
            for width in (960,320):
                for view, mode in [(far,'normal'), (close,'normal'), (close,'detail'), (close,'albedo')]:
                    shot = shots[width,t,view,mode]
                    result = measure(folder, shot, width, points, reference, colors, masks)
                    if view == 'back-print' and mode == 'normal':
                        shirt = project(posed, shot, width)
                        result['shirt_margin_px'] = float(np.minimum(shirt,width-shirt).min())
                        if not result['shirt_margin_px'] > 0:
                            raise ValueError('Incomplete full-back framing')
                    row['views'].append(dict(width=width, camera=view, mode=mode, **result))
            rows.append(row)
    return dict(model=sha, journey=gray.digest(capture), artwork={k:v[0] for k,v in ARTWORK.items()},
                albedo=albedo, samples=rows, art_quality='PARTIAL', **gray.PENDING)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('report', type=Path)
    parser.add_argument('--model', type=Path, default=gray.LANE/'apparel-v11/apparel.glb',
                        help='Local GLB to match against every captured frame')
    args = parser.parse_args()
    result = audit(args.capture, args.model)
    with args.report.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
