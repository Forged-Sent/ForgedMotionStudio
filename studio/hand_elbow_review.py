"""Make and seal matched visual evidence for the elbow recovery comparison."""

import argparse
from html import escape
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities import ROOT, digest, output_path
from hand_contact_alignment import case_data
from hand_elbow_diagnostics import vertex_influences
from hand_index_feasibility import write_json
from hand_rigid_placement_review import project


def read(path):
    return json.loads(path.read_bytes())


def make_panel(shot, case, row, label):
    path = ROOT/'outputs'/'hand-capabilities'/shot['file']
    if digest(path) != shot['sha256']:
        raise ValueError(f'Screenshot changed: {path.name}')
    pixels = shot['pixels']
    with Image.open(path) as source:
        image = source.convert('RGBA')
    if image.size != (pixels, pixels):
        raise ValueError('Wrong comparison resolution')
    overlay = Image.new('RGBA', image.size)
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default(size=max(12, pixels//45))
    width = max(1, pixels//370)
    metrics = row['geometry']
    if shot['view']!='fingers':
        points, tri = case['posed'], case['data']['tri']
        failures = metrics['arm_deformation_witnesses']['elbow']
        face_ids = sorted({i for pair in metrics['arm_self_crossings']['all_face_pairs'] for i in pair})
        for face in tri[face_ids]:
            xy = project(points[face], shot['state'], pixels)
            draw.polygon(list(map(tuple,xy)), fill=(253,86,107,55), outline=(255,111,131,220), width=width)
        for face in failures['collapsed']:
            xy = project(points[face], shot['state'], pixels)
            draw.polygon(list(map(tuple,xy)), fill='#aa80ed', outline='#f1c8ff', width=width)
        for edge in failures['compressed']:
            xy = project(points[edge], shot['state'], pixels)
            draw.line(list(map(tuple,xy)), fill='#ffd785', width=width+1)
    image = Image.alpha_composite(image, overlay).convert('RGB')
    draw = ImageDraw.Draw(image)
    result = row['result']
    if shot['view']=='fingers':
        lines = [(label, '#eef4ff'), (f'Six-region grip {"PASS" if result["grip"] else "FAIL"}', '#8ee4be')]
    else:
        lines = [(label, '#eef4ff'), (f'{result["arm_pairs"]} crossing pairs', '#ff9fa7'),
                 (f'{result["elbow_compressed"]} compressed edges', '#ffd785'),
                 (f'{result["elbow_collapsed"]} collapsed faces', '#e6baff')]
    x, y = 9, 8
    step = font.size + 4
    text_width = int(max(draw.textlength(line,font=font) for line,_ in lines)) + 16
    draw.rectangle((x,y,x+text_width,y+step*len(lines)+8), fill='#101923')
    for i, (line, color) in enumerate(lines):
        draw.text((x+8,y+5+i*step), line, fill=color, font=font)
    return image


def render(folder):
    gate_file = folder/'gate-a.json'
    gate = read(gate_file)
    browser = read(folder/'capture/browser.json')
    manifest = read(folder/'manifest.json')
    if browser['status']!='PASS' or browser['manifest_sha256']!=digest(folder/'manifest.json'):
        raise ValueError('Stale capture')
    entries = manifest['cases']
    cases = {r['id']:case_data(folder/r['glb']) for r in entries}
    captured = {r['id']:{(shot['view'],shot['pixels']):shot for shot in browser['screenshots'] if shot['id']==r['id']}
                for r in entries}
    results = []
    for view in ('side','three','fingers'):
        for pixels in (320,960):
            image = Image.new('RGB', (len(entries)*pixels,pixels))
            reference = captured['control'][view,pixels]['state']
            for i, entry in enumerate(entries):
                ident = entry['id']
                shot = dict(captured[ident][view,pixels])
                if any(shot['state'][key]!=reference[key] for key in ('camera','target','up','fov')):
                    raise ValueError('Visual evidence changed the comparison camera')
                shot['file'] = f'{folder.name}/capture/'+shot['file']
                image.paste(make_panel(shot,cases[ident],gate['cases'][ident],entry['name']), (i*pixels,0))
            filename = f'held-{view}-{pixels}.png'
            with (folder/filename).open('xb') as handle:
                image.save(handle, format='PNG')
            results.append(dict(view=view,pixels_per_case=pixels,file=filename,sha256=digest(folder/filename)))
    witness_cases = {}
    for ident, case in cases.items():
        metrics = gate['cases'][ident]['geometry']
        tri = case['data']['tri']
        base_pairs = metrics['arm_self_crossings']['all_face_pairs']
        extra = metrics['extra_coordinated_face_pairs']
        deformation = metrics['arm_deformation_witnesses']
        face_ids = sorted({f for pair in base_pairs+extra for f in pair})
        vertex_ids = sorted(set(tri[face_ids].ravel().tolist()) | {
            idx for r in deformation.values() for kind in ('compressed','stretched','collapsed') for ids in r[kind] for idx in ids})
        witness_cases[ident] = dict(glb_sha256=gate['cases'][ident]['glb_sha256'],
                      faces={str(i):tri[i].tolist() for i in face_ids}, original_scope_pairs=base_pairs, supplemental_pairs=extra,
                      arm_deformation=deformation, vertices={str(i):dict(influences=vertex_influences(case['data'],i),
                      world_m=case['posed'][i].tolist()) for i in vertex_ids})
    write_json(folder/'comparison-witnesses.json',dict(gate_a_sha256=digest(gate_file),cases=witness_cases))
    write_json(folder/'render-evidence.json',dict(gate_a_sha256=digest(gate_file),matched_views=results))


def seal(folder, preservation, notes):
    manifest, gate = read(folder/'manifest.json'), read(folder/'gate-a.json')
    browser, native = read(folder/'capture/browser.json'), read(folder/'blender-parity.json')
    m = digest(folder/'manifest.json')
    expected = {r['id']:r['sha256'] for r in manifest['cases']}
    for consumer in (browser, native):
        if (consumer['manifest_sha256']!=m or consumer['status']!='PASS' or consumer['tolerance_m']!=1e-5 or
            {r['id']:r['glb_sha256'] for r in consumer['cases']}!=expected or not all(r['passed'] for r in consumer['cases'])):
            raise ValueError('Consumer result does not match the geometry')
    protection = read(preservation)
    if protection['status']!='PASS' or any(r['changed'] for r in protection['inventories']):
        raise ValueError('Protected file mismatch')
    derived = read(folder/'render-evidence.json')
    if any(digest(folder/r['file'])!=r['sha256'] for r in derived['matched_views']):
        raise ValueError('Visual evidence changed')
    rows = []
    for item in manifest['cases']:
        ident = item['id']
        path = folder/item['glb']
        checked = read(path.with_suffix('.glb.gltf.json'))
        raw = gate['cases'][ident]
        if checked['issues']['numErrors'] or checked['glb_sha256']!=digest(path) or raw['glb_sha256']!=expected[ident]:
            raise ValueError('Invalid or different export')
        rows.append(dict(id=ident,glb_sha256=expected[ident],technical_pass=raw['result']['gate_a'],
                         status='PASS' if raw['result']['gate_a'] else 'ARM BLOCKED',grip_pass=raw['result']['grip']))
    built = folder/'validation.json'
    write_json(built,dict(schema='hand-capabilities-validation/1',manifest_sha256=m,cases=rows,
        gate_a=gate['gate_a'],movement=gate['gate_b'],human_approved=False))
    write_json(folder/'visual-review.json',dict(schema='hand-capabilities-visual-review/1',manifest_sha256=m,
        validation_sha256=digest(built),cases={r['id']:dict(visual='FAIL — visible elbow deformation',
        notes=notes) for r in rows}))
    write_json(folder/'preservation.json',protection)
    title = 'MPFB held elbow recovery'
    sections = []
    for view, label in (('side','Lateral elbow'), ('three','Oblique elbow'), ('fingers','Wrist, hand and dumbbell')):
        sections.append(f'<figure><a href="held-{view}-960.png"><img src="held-{view}-320.png" alt="{label}, matched cases"></a>'
                        f'<figcaption>{label}. Select the image for 960 pixels per case.</figcaption></figure>')
    viewer = f'../../../studio/hand-capabilities.html?run={folder.name}'
    html = (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{title}</title><style>body{{margin:24px auto;padding:0 16px;max-width:960px;background:#121b26;color:#eef4ff;'
            'font:16px/1.5 system-ui}a{color:#a6d4ff}figure{margin:24px 0}img{max-width:100%;display:block}</style>'
            f'<h1>{title}</h1><p>Six-region contact passes. Arm Gate A {gate["gate_a"].lower()}. Human approval pending.</p>'
            '<p>Red marks projected crossing faces in the original arm gate. Gold marks compressed edges. Violet marks collapsed faces.</p>'
            f'<p><a href="{viewer}">Inspect the held GLBs</a> · <a href="gate-a.json">Measurements</a> · '
            '<a href="diagnosis.json">Exact baseline classification</a></p>' + ''.join(sections) +
            f'<p>{escape(notes)}</p></html>')
    with (folder/'review.html').open('x',encoding='utf-8') as handle:
        handle.write(html)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('render','seal'))
    parser.add_argument('--run',default='mpfb-elbow-recovery-reviewed')
    parser.add_argument('--preservation',type=Path,default=ROOT/'work/mpfb-elbow-recovery-preservation.json')
    parser.add_argument('--visual-notes')
    args = parser.parse_args()
    out = output_path(args.run)
    if args.action=='render':
        render(out)
    else:
        if not args.visual_notes:
            parser.error('Seal requires observations from the matched captures')
        seal(out,args.preservation,args.visual_notes)
