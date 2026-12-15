"""Matched stills and measured frame annotations for the transverse grip study."""

import argparse
from html import escape
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities import ROOT, digest, output_path, unit
from hand_contact_alignment import case_data
from hand_rigid_placement_review import project


REFERENCE = '../../../work/reference-media/previews/70bd75b920dffdfa5b83ef1d9aa9a74344838d893b8d40dbd8ebfd526a6685ef.png'


def annotated_frame(source, destination, camera, case, frame, metrics):
    with Image.open(source) as original:
        image = original.convert('RGB')
    size = image.width
    layer = Image.new('RGBA', image.size)
    draw = ImageDraw.Draw(layer)
    width = max(2, size // 300)

    def line(points, color):
        draw.line([tuple(p) for p in project(points, camera, size)], fill=color, width=width)

    def arrow(origin, end, color):
        a, b = project([origin, end], camera, size)
        delta = b - a
        if np.linalg.norm(delta) < 1:
            return
        direction = unit(delta)
        perpendicular = np.array([-direction[1], direction[0]])
        tail = b - direction * (4+width)
        draw.line([tuple(a), tuple(b)], fill=color, width=width)
        draw.polygon([tuple(b), tuple(tail+2*perpendicular), tuple(tail-2*perpendicular)], fill=color)

    setup = frame['setup']
    axes = np.asarray(setup['axes_world'])
    center = np.asarray(frame['shaft_transform_world'])[:3, 3]
    across, volar, forward = axes.T
    palm = center - (setup['shaft_radius_m'] + .001) * volar
    corners = [palm + x * across + z * forward for x,z in ((-.055,-.035),(.055,-.035),(.055,.018),(-.055,.018))]
    outline = [tuple(p) for p in project(corners, camera, size)]
    draw.polygon(outline, fill=(115, 166, 236, 22))
    draw.line(outline + [outline[0]], fill='#86adf0', width=width)
    transform = np.asarray(metrics['equipment_world'])
    center, shaft = transform[:3, 3], transform[:3, 0]
    half = setup['exposed_shaft_length_m'] / 2
    arrow(center - shaft * half, center + shaft * half, '#ffdf8d')
    for name in ('index', 'middle', 'ring', 'little'):
        solver = frame['solver'].get(name)
        if solver is None:
            continue
        root, pip, *_ = [case['world'][case['clip'].by_name[joint]] for joint in solver['joints']]
        hinge = root[:3, :3] @ np.asarray(solver['axes_local'])[0, :, 0]
        direction = unit(np.cross(hinge, pip[:3, 3]-root[:3, 3]))
        arrow(root[:3, 3], root[:3, 3]+.019*direction, '#87e0b2')
    thumb = case['world'][case['clip'].by_name['finger1-2.L']][:3, 3]
    arrow(thumb, thumb + .028 * np.asarray(setup['thumb_opposition_direction_world']), '#f4b0e5')
    for pair in metrics['equipment_crossings']['sample_crossing_triangles']:
        triangle = pair['left_triangle_world']
        line([*triangle, triangle[0]], '#ff7777')
    notes = [('Palm plane', '#86adf0'), ('Shaft +X', '#ffdf8d'), ('Finger flexion', '#87e0b2'),
             ('Thumb opposition aim', '#f4b0e5')]
    if metrics['equipment_crossings']['with_0_1mm_margin']:
        notes.append(('Crossing skin triangles', '#ff7777'))
    font = ImageFont.load_default(size=max(11, round(size*.015)))
    line_height = font.size + 4
    panel_width = max(draw.textlength(label, font=font) for label, _ in notes) + 14
    x = size - panel_width - 8
    y = 10 if size > 640 else size - len(notes) * line_height - 30
    draw.rectangle((x, y, size-8, y+len(notes)*line_height+6), fill='#0c121b')
    for i, (label, color) in enumerate(notes):
        draw.text((x+7,y+4+line_height*i), label, fill=color, font=font)
    with destination.open('xb') as handle:
        Image.alpha_composite(image.convert('RGBA'), layer).convert('RGB').save(handle, format='PNG')


def gallery(run):
    folder = output_path(run)
    frame = json.loads((folder/'grip-frame.json').read_bytes())
    checks = json.loads((folder/'validation.json').read_bytes())
    manifest_hash = digest(folder/'manifest.json')
    profiles = {}
    for profile in ('contact', 'context'):
        capture = json.loads((folder/'capture'/profile/'report.json').read_bytes())
        if capture['status'] != 'PASS' or capture['run'] != run or capture['file_sha256'][f'outputs/hand-capabilities/{run}/manifest.json'] != manifest_hash:
            raise ValueError('Expected hash-bound matched captures')
        profiles[profile] = {item['id']:item for item in capture['cases']}
        for screenshot in capture['screenshots']:
            if digest(ROOT/screenshot['path']) != screenshot['sha256']:
                raise ValueError('A captured still changed')
    # Keep the same palm-view crop for all cases. Include the actual thumb pad
    # and barrel witnesses from every pose. Full views retain both ends.
    overview = profiles['contact'][checks['cases'][0]['id']]['diagnostics']
    camera = next(shot['state'] for shot in overview if shot['view'] == 'palm' and shot['pixels'] == 960)
    witnesses = [row['contact']['thumb']['witness'][key] for row in checks['cases']
                 for key in ('hand_point', 'equipment_point')]
    thumb_pixels = project(witnesses, camera, 960)
    extent = min(960, int(max(np.ptp(thumb_pixels, axis=0) + 160)))
    center = (thumb_pixels.max(axis=0) + thumb_pixels.min(axis=0)) / 2
    left, top = np.clip((center - extent/2).astype(int), 0, 960 - extent)
    crop = (left, top, left+extent, top+extent)
    sections = []
    for row in checks['cases']:
        name = row['id']
        case = case_data(folder/(name+'.glb'))
        frames = [shot for shot in profiles['contact'][name]['diagnostics'] if shot['view'] == 'three']
        for shot in frames:
            annotated_frame(ROOT/shot['path'], folder/f'{name}-frame-{shot["pixels"]}.png', shot['state'], case, frame, row)
        palm = next(shot for shot in profiles['contact'][name]['diagnostics'] if shot['view'] == 'palm' and shot['pixels'] == 960)
        with Image.open(ROOT/palm['path']) as source:
            thumb = source.crop(crop)
            for size in (320, 960):
                with (folder/f'{name}-thumb-{size}.png').open('xb') as handle:
                    thumb.resize((size, size), Image.Resampling.LANCZOS).save(handle, format='PNG')
        views = [('Frame, contact and collision overlay', f'{name}-frame'),
                 ('Palm and whole dumbbell', f'capture/context/{name}-palm'),
                 ('Dorsal hand', f'capture/context/{name}-dorsal'),
                 ('Side view', f'capture/context/{name}-side'),
                 ('Three-quarter view', f'capture/context/{name}-three'),
                 ('Index and finger pads', f'capture/contact/{name}-fingers-diagnostic'),
                 ('Matched thumb contact crop', f'{name}-thumb'),
                 ('Wrist detail', f'capture/contact/{name}-wrist-diagnostic'),
                 ('Arm context and both heads', f'capture/context/{name}-context')]
        figures = ''.join(f'<figure><a href="{stem}-960.png"><img width="320" height="320" loading="lazy" '
                          f'src="{stem}-320.png" alt="{title}"></a><figcaption>{title}</figcaption></figure>' for title,stem in views)
        gaps = ', '.join(f'{key} {patch["witness"]["gap_m"]*1000:.1f}' for key,patch in row['contact'].items())
        sections.append(f'<section><h2>{escape(name)}</h2><p>Actual shaft gaps in mm · {gaps}</p>'
                        f'<p><a href="{name}.glb">Static GLB</a></p><div class="grid">{figures}</div></section>')
    html = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MPFB transverse dumbbell grip</title>
<style>body{background:#0c1118;color:#e8edf5;margin:0;font:16px/1.5 system-ui}main{max-width:1140px;padding:22px;margin:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,265px),1fr));gap:14px}section{border-top:1px solid #394553;margin:24px 0}
figure{margin:0}img{display:block;width:100%;height:auto;border:1px solid #394553}a{color:#ffc88e}figcaption{font-size:14px}</style>
<main><h1>MPFB transverse dumbbell grip</h1><p>Experimental static hand study. Human review pending.</p>
<p>Choose any 320-pixel image for its 960-pixel source. The measured palm frame and wrap directions are engineering targets.
The photograph series shows a palm-up forearm and transverse barrel. Individual pad seating is partly occluded.</p>'''
    html += (f'<p><a href="{REFERENCE}">StrengthLog reference frames</a> · '
             f'<a href="../../../studio/hand-capabilities.html?run={run}">Rotatable comparison via local HTTP</a> · '
             '<a href="grip-frame.json">Exact frame and solver settings</a> · <a href="validation.json">Surface and clearance measurements</a></p>')
    destination = folder/'review.html'
    with destination.open('x', encoding='utf-8') as handle:
        handle.write(html+''.join(sections)+'</main></html>')
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    print(gallery(parser.parse_args().run))
