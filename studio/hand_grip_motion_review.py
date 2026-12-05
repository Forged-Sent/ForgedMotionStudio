"""Assemble matched visual evidence and seal this run's experimental statuses."""

import argparse
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities import ROOT, digest, output_path
from hand_capabilities_validate import body
from hand_final_index_review import crop_boxes, matching_cases
from hand_index_feasibility import write_json
from hand_rigid_placement_review import project
from heatsy_gltf import load


def read(path):
    return json.loads(path.read_bytes())


def checked_image(path, expected):
    if digest(path) != expected:
        raise ValueError(f'Changed screenshot {path.name}')
    with Image.open(path) as source:
        return source.convert('RGBA')


def save_overlay(image, path):
    encoded = BytesIO()
    image.save(encoded, format='PNG')
    data = encoded.getvalue()
    try:
        with path.open('xb') as handle:
            handle.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise


def overlays(folder):
    report = read(folder/'capture/browser.json')
    samples = read(folder/'parity-samples.json')
    if report['status'] != 'PASS' or report['manifest_sha256'] != digest(folder/'manifest.json'):
        raise ValueError('Browser capture did not pass this manifest')
    tri = body(*load(folder/'control.glb'))['tri']
    baseline = read(folder/'static-control.json')['metrics']
    sensitivity = {(r['axis'], r['offset'], r['weight']):r for r in read(folder/'sensitivity.json')['poses']}
    records = {'control':baseline, 'pip-extension':sensitivity['pip', -.25, 1.], 'pip-crossing':sensitivity['pip', .25, 1.],
               'radial-toward':sensitivity['radial', -.1, 1.], 'radial-away':sensitivity['radial', .1, 1.],
               'corrective-off':sensitivity['activation', 0., 0.]}
    if (folder/'path.json').exists():
        records['index-motion'] = next(r for r in read(folder/'path.json')['samples'] if r['time']==1.)
    products = []
    for shot in report['screenshots']:
        case, view, pixels = (shot[k] for k in ('id', 'view', 'pixels'))
        if case not in records or shot['time'] != (1. if case=='index-motion' else 0.):
            continue
        if view not in ('three', 'palm', 'side', 'fingers'):
            continue
        sample = next(r for r in next(c for c in samples['cases'] if c['id']==case)['samples'] if r['time']==shot['time'])
        buf = (folder/sample['surface']).read_bytes()
        if sha256(buf).hexdigest() != sample['sha256']:
            raise ValueError('The overlay surface changed')
        points = np.frombuffer(buf, dtype='<f4').reshape(sample['vertices'], 3)
        img = checked_image(folder/'capture'/shot['file'], shot['sha256'])
        layer = Image.new('RGBA', img.size)
        draw = ImageDraw.Draw(layer)
        metrics = records[case]
        patches = ('index', 'middle') if view=='fingers' else ('palm', 'thumb', 'index', 'little')
        colors = dict(palm=(60, 216, 188), thumb=(247, 195, 104), index=(144, 202, 255),
                      middle=(127, 232, 168), little=(238, 175, 243))

        def paint(ids, color):
            for face in tri[ids]:
                xy = project(points[face], shot['state'], pixels)
                draw.polygon(list(map(tuple, xy)), fill=(*color, 70), outline=(*color, 222), width=max(1, pixels//450))

        for region in patches:
            paint(metrics['contacts'][region]['patch_faces'], colors[region])
        failed = metrics['failures']
        rejected = {event['body_face'] for event in failed['proper_crossing_pairs']}
        rejected.update(item['face'] for faces in failed['lost_patch_faces'].values() for item in faces)
        paint(sorted(rejected), (255, 100, 100))
        if view=='fingers':
            x, y = project(points[[65931]], shot['state'], pixels)[0]
            radius = max(2, pixels//200)
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill='#fff1ba', outline='#121b26')
        img = Image.alpha_composite(img, layer).convert('RGB')
        label = 'Peak index extension' if case=='index-motion' else case.replace('-', ' ').title()
        draw = ImageDraw.Draw(img)
        font = ImageFont.load_default(size=max(12, pixels//49))
        details = (f'{metrics["equipment_crossings"]} shaft crossing pairs' if metrics['equipment_crossings'] else
                   f'{1000 * metrics["head_gaps_m"]["negative"]:.3f} / {1000 * metrics["head_gaps_m"]["positive"]:.3f} mm head clearance')
        lines = [label, details, 'Projected patch faces · red marks failed faces' if rejected else 'Projected patch faces']
        line_height = font.size + 4
        width = max(draw.textlength(line, font=font) for line in lines) + 16
        draw.rectangle((6, 6, width+6, 13+len(lines)*line_height), fill='#0c141d')
        for i, line in enumerate(lines):
            draw.text((14, 10+i*line_height), line, fill='#edf5ff', font=font)
        name = f'{case}-{view}-{pixels}-patches.png'
        save_overlay(img, folder/name)
        products.append(dict(id=case, view=view, pixels=pixels, file=name, sha256=digest(folder/name)))

    palm_shots = {shot['id']:shot for shot in report['screenshots'] if shot['view']=='palm' and shot['pixels']==960
                  and (shot['id'], shot['time']) in [('control', 0.), ('index-motion', 1.)]}
    palm = palm_shots['control']['state']
    # Match the same on-screen section of the little finger and adjacent head.
    sample = samples['cases'][0]['samples'][0]
    data = (folder/sample['surface']).read_bytes()
    if sha256(data).hexdigest() != sample['sha256']:
        raise ValueError('The little-finger surface changed')
    points = np.frombuffer(data, dtype='<f4').reshape(sample['vertices'], 3)
    little = points[tri[baseline['contacts']['little']['patch_faces']].ravel()]
    box = crop_boxes(np.vstack((little, sample['joints']['finger5-3.L'])), palm, 155)
    for case, shot in palm_shots.items():
        if any(shot['state'][key]!=palm[key] for key in ('camera', 'target', 'up', 'fov')):
            raise ValueError('Little-finger detail must use matched cameras')
        raw = checked_image(folder/'capture'/shot['file'], shot['sha256'])
        for size in (320, 960):
            img = raw.crop(box).convert('RGB').resize((size, size), Image.Resampling.LANCZOS)
            draw = ImageDraw.Draw(img)
            font = ImageFont.load_default(size=max(13, size//45))
            label = f'Little-finger head clearance {1000*records[case]["head_gaps_m"]["negative"]:.3f} mm'
            draw.rectangle((6, 6, 20+draw.textlength(label, font=font), 14+font.size), fill='#0c141d')
            draw.text((12, 8), label, fill='#edf5ff', font=font)
            name = f'{case}-little-head-{size}.png'
            save_overlay(img, folder/name)
            products.append(dict(id=case, view='little-head', pixels=size, file=name, sha256=digest(folder/name)))

    if report.get('video'):
        frames = report['video']['frames_sha256']
        tile = 152
        sheet = Image.new('RGB', (10*tile, 6*tile), '#121b26')
        font = ImageFont.load_default(size=11)
        for i, sha in enumerate(frames):
            img = checked_image(folder/'capture/frames'/f'{i:04d}.png', sha)
            thumb = img.crop((105, 85, 215, 195)).resize((tile, tile), Image.Resampling.LANCZOS).convert('RGB')
            draw = ImageDraw.Draw(thumb)
            draw.text((5, tile-17), f'{i/30:.3f} s', fill='#fff1ba', font=font, stroke_width=2, stroke_fill='#121b26')
            sheet.paste(thumb, (tile*(i%10), tile*(i//10)))
        save_overlay(sheet, folder/'trajectory-frames.png')
    write_json(folder/'overlays.json', products)


def seal(folder, visual_notes, preservation):
    mh, eh = (digest(folder/name) for name in ('manifest.json', 'parity-samples.json'))
    manifest = read(folder/'manifest.json')
    cases = {item['id']:item['sha256'] for item in manifest['cases']}
    browser = read(folder/'capture/browser.json')
    blender = read(folder/'blender-parity.json')
    for consumer in (browser, blender):
        matching_cases(consumer['cases'], cases)
        if consumer['status']!='PASS' or consumer['manifest_sha256']!=mh or consumer['samples_sha256']!=eh or consumer['tolerance_m']!=1e-5:
            raise ValueError('Missing trusted consumer parity for this export')
    for consumer, fields in ((browser, ('surface_m', 'joint_m', 'equipment_m', 'equipment_matrix_error')),
                             (blender, ('surface_m', 'joint_m', 'equipment_m', 'equipment_center_m'))):
        for row in consumer['cases']:
            if not row['samples'] or any(not sample['passed'] or any(not 0 <= sample[k] < 1e-5 for k in fields)
                                         for sample in row['samples']):
                raise ValueError('Consumer correspondence is outside the existing tolerance')
    protection = read(preservation)
    if protection['status'] != 'PASS' or any(row['changed'] for row in protection['inventories']):
        raise ValueError('Protected input changed')
    path = read(folder/'path.json') if (folder/'path.json').exists() else None
    sensitivity = read(folder/'sensitivity.json')['poses']
    from hand_grip_motion import DIAGNOSTICS, SAMPLE_TIMES
    if 'index-motion' in cases and not (path and path['status']=='PASS' and path['exact_same_endpoints'] and
            [row['time'] for row in path['samples']]==SAMPLE_TIMES and
            all(row['passed'] and all(row['checks'].values()) for row in path['samples'])):
        raise ValueError('Missing accepted exported trajectory samples')
    geometry = {DIAGNOSTICS[key][0]:r['passed'] for r in sensitivity
                if (key := (r['axis'], r['offset'], r['weight'])) in DIAGNOSTICS}
    geometry.update(control=read(folder/'static-control.json')['metrics']['passed'],
                    **{'rigid-control':read(folder/'rigid-control.json')['status']=='PASS',
                       'index-motion':bool(path and path['status']=='PASS')})
    rows = []
    for item in manifest['cases']:
        case, asset = item['id'], folder/item['glb']
        gltf = read(asset.with_suffix('.glb.gltf.json'))
        sha = digest(asset)
        consumer_pass = all(any(row['id']==case and row['passed'] and row['glb_sha256']==sha for row in c['cases'])
                            for c in (browser, blender))
        if not consumer_pass or sha!=item['sha256'] or gltf['glb_sha256']!=sha or gltf['issues']['numErrors']:
            raise ValueError('An export failed sealed parity or glTF validation')
        status = 'PASS' if geometry[case] else 'FAIL'
        rows.append(dict(id=case, glb_sha256=sha, technical_pass=geometry[case], status=status))

    motion = next((row for row in rows if row['id']=='index-motion'), None)
    movement = 'PARTIAL' if motion and motion['technical_pass'] else 'BLOCKED'
    names = {o['file']:o for o in read(folder/'overlays.json')}
    if any(digest(folder/name)!=item['sha256'] for name,item in names.items()):
        raise ValueError('Projected evidence changed before sealing')
    video = ''
    if motion:
        if not browser.get('video') or digest(folder/'quick-peek.mp4')!=browser['video']['sha256']:
            raise ValueError('Missing 320-pixel playback evidence')
        video = ('<h2>Quick Peek</h2><video width="320" height="320" controls muted loop playsinline '
                 'preload="metadata" src="quick-peek.mp4"></video><p><a href="trajectory-frames.png">'
                 'View the complete frame strip</a></p>')
    if any((folder/name).exists() for name in ('preservation.json', 'validation.json', 'visual-review.json', 'review.html')):
        raise FileExistsError('Refusing to overwrite sealed evidence')
    proof_paths = ['static-control.json', 'sensitivity.json', 'rigid-control.json', 'corridor-preflight.json',
                   'blender-parity.json', 'capture/browser.json', 'parity-samples.json']
    if path:
        proof_paths.append('path.json')
    proof_paths.extend(item['glb']+'.gltf.json' for item in manifest['cases'])
    proof = {name:digest(folder/name) for name in proof_paths}
    write_json(folder/'preservation.json', protection)
    validation = folder/'validation.json'
    write_json(validation, dict(schema='hand-capabilities-validation/1', status='PASS', manifest_sha256=mh,
        cases=rows, movement_feasibility=movement, robustness='PARTIAL', human_approved=False, exercise_approved=False,
        handhold='BLOCKED', bilateral='BLOCKED', evidence_sha256=proof))
    notes = {'control':'Plausible static underhand hold at this scale. Human approval pending.',
             'index-motion':visual_notes,
             'rigid-control':'Rigid translation preserves the relative shape and grip frame.'}
    write_json(folder/'visual-review.json', dict(schema='hand-capabilities-visual-review/1', manifest_sha256=mh,
        validation_sha256=digest(validation), cases={row['id']:dict(visual='PARTIAL' if row['id'] in notes else 'Diagnostic',
        notes=notes.get(row['id'], 'Single-axis comparison with numerical contact evidence.')) for row in rows}))
    studio = f'../../../studio/hand-capabilities.html?run={folder.name}'
    comparison = []
    for label, case, view in (('Static reference', 'control', 'three'), ('Peak extension', 'index-motion', 'three'),
                              ('Shaft crossing', 'pip-crossing', 'fingers'), ('Shaft shifted toward pad', 'radial-toward', 'palm'),
                              ('Shaft shifted away', 'radial-away', 'palm'), ('Corrective disabled', 'corrective-off', 'fingers')):
        stem = f'{case}-{view}'
        if f'{stem}-320-patches.png' in names:
            comparison.append(f'<figure><a href="{stem}-960-patches.png"><img width="320" height="320" loading="lazy" '
                f'alt="{label}" src="{stem}-320-patches.png"></a><figcaption>{label}</figcaption></figure>')
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MPFB fixed-shaft grip study</title><style>body{{max-width:1000px;margin:auto;padding:20px;font:16px/1.5 system-ui;background:#101821;color:#eaf3fb}}
a{{color:#a9d5ff}}figure{{margin:0}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}
img,video{{max-width:100%;height:auto}}</style>
<h1>MPFB fixed-shaft grip study</h1><p>Experimental. Movement feasibility {movement}. Human and exercise approval pending.</p>
<p><a href="{studio}&amp;case={'index-motion' if motion else 'control'}">Open interactive hand viewer</a>
 · <a href="sensitivity.csv">Contact sensitivity</a> · <a href="validation.json">Technical status</a></p>
{video}<h2>Matched comparison</h2><p>Face outlines project the measured geometry and may appear over occluded surfaces.</p>
<section>{''.join(comparison)}</section><p>{escape(visual_notes)}</p></html>'''
    with (folder/'review.html').open('x', encoding='utf8') as handle:
        handle.write(html)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('overlays', 'seal'))
    parser.add_argument('--run', default='grip-motion-reviewed')
    parser.add_argument('--visual-notes')
    parser.add_argument('--preservation', type=Path, default=ROOT/'work/grip-motion-preservation.json')
    args = parser.parse_args()
    folder = output_path(args.run)
    if args.action=='overlays':
        overlays(folder)
    else:
        if not args.visual_notes:
            parser.error('Seal requires observations from the visual review')
        seal(folder, args.visual_notes, args.preservation)
