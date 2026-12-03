"""Annotate measured rigid frames on the hash-verified browser captures."""

import argparse
from html import escape
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities import ROOT, digest, output_path, unit


def project(points, camera, size):
    origin = np.asarray(camera['camera'])
    back = unit(origin - np.asarray(camera['target']))
    right = unit(np.cross(camera['up'], back))
    up = np.cross(back, right)
    relative = np.asarray(points) - origin
    depth = -(relative @ back)
    if np.any(depth <= 0):
        raise ValueError('Overlay witness is behind the capture camera')
    focal = .5 * size / np.tan(np.deg2rad(camera['fov']) / 2)
    return .5 * size + focal * (relative @ np.stack((right, -up)).T) / depth[:, None]


def annotate(source, target, size, camera, wrist, original, placement, exposed_half, record):
    with Image.open(source) as original_frame:
        image = original_frame.convert('RGB')
    if image.size != (size, size):
        raise ValueError('Unexpected screenshot size')
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=max(11, round(size * .015)))
    pixels = max(1, round(size / 450))

    def axis(start, end, color, dashed=False):
        a, b = project([start, end], camera, size)
        length = np.linalg.norm(b - a)
        if length < 1:
            return
        direction = (b - a) / length
        if dashed:
            for offset in np.arange(0., length, 6. * pixels):
                lo = a + offset * direction
                hi = a + min(length, offset + 3. * pixels) * direction
                draw.line((tuple(lo), tuple(hi)), fill=color, width=pixels)
        else:
            draw.line((tuple(a), tuple(b)), fill=color, width=pixels+1)
        normal = np.array([-direction[1], direction[0]])
        tail = b - (4 + pixels) * direction
        draw.polygon([tuple(b), tuple(tail + 2.5 * normal), tuple(tail - 2.5 * normal)], fill=color)

    colors = ('#ff8585', '#91e4a2', '#94c5ff')
    local_origin = np.asarray(wrist['origin_world_m'])
    axes = np.asarray(wrist['axes_world'])
    for i, color in enumerate(colors):
        axis(local_origin, local_origin + .040 * axes[:, i], color)
    origin = original[:3, 3]
    for i, color in enumerate(colors):
        axis(origin, origin + .032 * np.eye(3)[i], color, dashed=True)
    center, along = placement[:3, 3], placement[:3, 0]
    axis(center - exposed_half * along, center + exposed_half * along, '#ffe1a0')
    displacement = np.linalg.norm(center - origin)
    notes = [('Wrist solid · world dashed', '#e8edf5'), ('Shaft +X', '#ffe1a0')]
    if displacement > .001:
        axis(origin, center, '#fcc2fa')
        notes.append((f'Center shift {displacement*1000:.1f} mm', '#fcc2fa'))
    depth = record['component_depth']['shaft']
    if depth['fixed_vertex'] is not None:
        point = project([depth['fixed_vertex_world_m']], camera, size)[0]
        x, y = point
        draw.ellipse((x-4, y-4, x+4, y+4), outline='#ff7474', width=2)
        notes.append((f"Frozen skin depth {depth['max_depth_on_vertices_unaffected_by_index_m']*1000:.2f} mm", '#ff9797'))
    step = font.size + 4
    width = max(draw.textlength(message, font=font) for message, _ in notes) + 16
    height = step * (len(notes) + 1) + 10
    x = size - width - 8
    y = 10 if size >= 640 else size - height - 24
    draw.rectangle((x, y, x + width, y + height), fill='#0c121b')
    for i, color in enumerate(colors):
        draw.text((x + 8 + 16 * i, y + 4), 'XYZ'[i], fill=color, font=font)
    for i, (message, color) in enumerate(notes, start=1):
        draw.text((x + 8, y + 4 + step * i), message, fill=color, font=font)
    with target.open('xb') as handle:
        image.save(handle, format='PNG')


def gallery(run):
    folder = output_path(run)
    validation = json.loads((folder / 'validation.json').read_bytes())
    report = json.loads((folder / 'placement-feasibility.json').read_bytes())
    profiles = {}
    for label in ('contact', 'context'):
        capture = json.loads((folder / 'capture' / label / 'report.json').read_bytes())
        if capture['status'] != 'PASS' or capture['run'] != run:
            raise ValueError('Expected a passing capture of the reviewed run')
        if capture['file_sha256'][f'outputs/hand-capabilities/{run}/manifest.json'] != digest(folder/'manifest.json'):
            raise ValueError('Capture refers to another manifest')
        profiles[label] = {case['id']: case for case in capture['cases']}
        for image in capture['screenshots']:
            if digest(ROOT / image['path']) != image['sha256']:
                raise ValueError('Picture changed after browser capture')
    original = np.asarray(report['reviewed'][0]['matrix_world'])
    sections = []
    for row, metrics in zip(report['reviewed'], validation['cases']):
        name = row['id']
        if name != metrics['id']:
            raise ValueError('Case order changed')
        frames = {v['pixels']: v for v in profiles['contact'][name]['diagnostics'] if v['view'] == 'three'}
        for size in (320, 960):
            shot = frames[size]
            annotate(ROOT / shot['path'], folder / f'{name}-frames-{size}.png', size, shot['state'],
                     report['wrist_frame'], original, np.asarray(row['matrix_world']),
                     report['exposed_shaft_length_m'] / 2, metrics)
        views = [('Rigid axes and measured witnesses', f'{name}-frames'),
                 ('Entire arm and implement', f'capture/context/{name}-context'),
                 ('Palm and both heads', f'capture/context/{name}-palm'),
                 ('Side view', f'capture/context/{name}-side'),
                 ('Three-quarter view', f'capture/context/{name}-three'),
                 ('Palm and thumb witnesses', f'capture/contact/{name}-palm-diagnostic'),
                 ('Index pad and shaft normals', f'capture/contact/{name}-fingers-diagnostic'),
                 ('Wrist and proximal contact', f'capture/contact/{name}-wrist-diagnostic')]
        figures = ''.join(f'<figure><a href="{stem}-960.png"><img width="320" height="320" '
                          f'loading="lazy" alt="{title}" src="{stem}-320.png"></a><figcaption>{title}</figcaption></figure>'
                          for title, stem in views)
        peak = 1000 * metrics['max_body_penetration_m']
        crossings = metrics['body_equipment_crossings']['with_0_1mm_margin']
        sections.append(f'<section><h2>{escape(name)} · {metrics["status"]}</h2><p>Maximum penetration {peak:.3f} mm. '
                        f'{crossings} proper crossing pairs at 0.1 mm margin. <a href="{name}.glb">Static GLB</a></p>'
                        f'<div class="grid">{figures}</div></section>')
    content = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MPFB rigid shaft placement</title>
<style>body{margin:0;background:#0c1118;color:#e8edf5;font:16px/1.55 system-ui}main{max-width:1150px;margin:auto;padding:22px}
section{border-top:1px solid #374352;margin:22px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,265px),1fr));gap:14px}
figure{margin:0}img{display:block;width:100%;height:auto;border:1px solid #374352}a{color:#ffc88e}figcaption{font-size:14px}</style>
<main><h1>MPFB rigid shaft placement</h1><p>Static contact feasibility study. Human review pending.</p>
<p>Choose an image to open its 960-pixel source. The wrist axes follow the frozen hand frame. World axes sit at the
original equipment center. Gold shows the shaft axis and pink shows equipment translation.</p>
<p><a href="placement-feasibility.json">Exact frames and reach bounds</a> · <a href="validation.json">Contact and collision metrics</a></p>'''
    content += f'<p><a href="../../../studio/hand-capabilities.html?run={run}">Rotatable comparison via local HTTP</a></p>'
    with (folder / 'review.html').open('x', encoding='utf-8') as handle:
        handle.write(content + ''.join(sections) + '</main></html>')
    return folder / 'review.html'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    print(gallery(parser.parse_args().run))
