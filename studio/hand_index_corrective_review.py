"""Matched geometry overlays for the single localized held-pose test."""

import argparse
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities import ROOT, output_path
from hand_contact_alignment import case_data
from hand_final_index_review import crop_boxes, review
from hand_rigid_placement_review import project


def case_shot(folder, name, capture):
    row = next(item for item in capture['cases'] if item['id']==name)
    shot = next(item for item in row['views'] if item['view']=='fingers' and item['pixels']==960)
    return case_data(folder/(name+'.glb')), shot


def project_field(case, shot, field, box, size, title):
    with Image.open(ROOT/shot['path']) as source:
        original = source.convert('RGBA')
    overlay = Image.new('RGBA', original.size)
    drawing = ImageDraw.Draw(overlay)
    affected = case['data']['tri'][field['affected_faces']]
    deltas = {row['id']:np.linalg.norm(row['world_delta_m']) for row in field['vertex_rows']}
    for face in affected:
        ratio = max(deltas.get(v, 0.) for v in face)/field['maximum_displacement_m']
        polygon = list(map(tuple, project(case['posed'][face], shot['state'], 960)))
        drawing.polygon(polygon, fill=(55, 200, 172, int(20+94*ratio)), outline=(112, 233, 207, 135), width=1)
    vertex = field['limiting_vertex']
    p = project([case['posed'][vertex]], shot['state'], 960)[0]
    drawing.ellipse((p[0]-4, p[1]-4, p[0]+4, p[1]+4), fill='#ffd58e', outline='#121b26', width=1)
    frame = Image.alpha_composite(original, overlay).crop(box).convert('RGB')
    frame = frame.resize((size,size), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(frame)
    font = ImageFont.load_default(size=max(14, round(size*.028)))
    pad = max(8, size//36)
    text = f'{title} · vertex {vertex}'
    draw.rectangle((pad, pad, 2*pad+draw.textlength(text,font=font), pad+font.size+11), fill='#0f1824')
    draw.text((pad+5,pad+4), text, font=font, fill='#e8eff7')
    return frame


def build_review(run):
    destination = review(run)
    folder = output_path(run)
    validation = json.loads((folder/'validation.json').read_bytes())
    if not any(row['id']=='index-candidate' for row in validation['cases']):
        return destination
    source = json.loads((folder/'feasibility.json').read_bytes())
    field = source['plan']
    capture = json.loads((folder/'capture/contact/report.json').read_bytes())
    before, before_shot = case_shot(folder, 'control', capture)
    after, after_shot = case_shot(folder, 'index-candidate', capture)
    for key in ('camera','target','up','fov'):
        if before_shot['state'][key] != after_shot['state'][key]:
            raise ValueError('Corrective comparison camera changed')
    middle_faces = next(r for r in validation['cases'] if r['id']=='control')['contact']['middle']['patch_faces']
    indices = before['data']['tri'][field['affected_faces']+middle_faces].ravel()
    closeup = crop_boxes(np.vstack((before['posed'][indices], after['posed'][indices])),before_shot['state'],180)
    for size in (320,960):
        first = project_field(before, before_shot, field, closeup, size, 'Before')
        second = project_field(after, after_shot, field, closeup, size, 'Corrective')
        paired = Image.new('RGB',(size*2,size))
        paired.paste(first,(0,0))
        paired.paste(second,(size,0))
        with (folder/f'localized-index-comparison-{size}.png').open('xb') as handle:
            paired.save(handle, format='PNG')
    section = ('<section><h2>Localized index correction</h2>'
               '<p>The overlay projects the exact affected triangles beside the middle finger. Greater opacity marks larger '
               'displacement. The projection can show tissue obscured by the handle.</p>'
               '<figure><a href="localized-index-comparison-960.png"><img src="localized-index-comparison-320.png" '
               'alt="Matched before and after index pad and middle finger with the modified surface highlighted"></a>'
               '<figcaption>Frozen two-face hold and localized correction at the same camera</figcaption></figure></section>')
    marker = '</main></html>'
    html = destination.read_text(encoding='utf-8')
    if not html.endswith(marker):
        raise ValueError('Unexpected matched review markup')
    destination.write_text(html.removesuffix(marker)+section+marker, encoding='utf-8')
    return destination


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    print(build_review(parser.parse_args().run))
