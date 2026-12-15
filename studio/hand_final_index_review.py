"""Bind static index evidence to consumer checks and make matched detail views."""

import argparse
from html import escape
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from hand_capabilities import ROOT, digest, output_path
from hand_contact_alignment import case_data
from hand_index_feasibility import write_json
from hand_rigid_placement_review import project
from hand_transverse_grip import CONTACT_BANDS
from hand_transverse_grip_review import gallery


TOLERANCE_M = 1e-5
REQUIRED_GEOMETRY_GATES = frozenset(('patch_contacts', 'depth', 'equipment_crossings', 'hand_self_crossings',
                                   'head_clearance', 'hand_deformation', 'held_patch_faces', 'adjacent_clearance',
                                   'little_head_clearance_retained', 'frozen_frame_and_original_skin',
                                   'exported_surface_parity'))


def read(path):
    return json.loads(path.read_bytes())


def matching_cases(rows, expected):
    actual = {row['id']: row['glb_sha256'] for row in rows}
    if len(actual) != len(rows) or actual != expected:
        raise ValueError('Consumer evidence does not describe these exact case GLBs')


def confirmed_geometry(row):
    checks = row['checks']
    contacts = row['contact']
    if REQUIRED_GEOMETRY_GATES - checks.keys() or any(type(value) is not bool for value in checks.values()):
        raise ValueError('Missing or invalid geometry gate')
    if contacts.keys() != CONTACT_BANDS.keys() or any(type(item.get('passed')) is not bool for item in contacts.values()):
        raise ValueError('Incomplete six-region contact evidence')
    if checks['patch_contacts'] is not all(item['passed'] for item in contacts.values()):
        raise ValueError('Contact gate disagrees with the six regions')
    passed = all(checks.values())
    if row['geometry_pass'] is not passed:
        raise ValueError('Geometry decision contradicts the measured gates')
    return passed


def seal(run):
    folder = output_path(run)
    manifest = folder/'manifest.json'
    manifest_sha = digest(manifest)
    cases = read(manifest)['cases']
    expected = {row['id']: row['sha256'] for row in cases}
    geometry = folder/'geometry-validation.json'
    measured = read(geometry)
    if measured['manifest_sha256'] != manifest_sha:
        raise ValueError('Geometry evidence is stale')
    matching_cases(measured['cases'], expected)
    proof = [geometry]
    for row in cases:
        path = folder/row['glb']
        result_path = folder/(row['glb']+'.gltf.json')
        result = read(result_path)
        if digest(path) != row['sha256'] or result['glb_sha256'] != row['sha256'] or result['issues']['numErrors'] != 0 or result['status'] != 'PASS':
            raise ValueError('Invalid glTF schema evidence for ' + row['id'])
        proof.append(result_path)

    blender = folder/'blender-parity.json'
    result = read(blender)
    matching_cases(result['cases'], expected)
    if result['status'] != 'PASS' or result['manifest_sha256'] != manifest_sha or result['tolerance_m'] != TOLERANCE_M:
        raise ValueError('Blender correspondence is unavailable or stale')
    native_errors = ('maximum_joint_error_m', 'symmetric_nearest_surface_vertex_error_m',
                     'equipment_center_error_m', 'equipment_world_vertex_error_m')
    if any(not row['passed'] or not all(0 <= row[key] < TOLERANCE_M for key in native_errors)
           for row in result['cases']):
        raise ValueError('Blender correspondence failed a case')
    proof.append(blender)

    relative_manifest = manifest.relative_to(ROOT).as_posix()
    for profile in ('contact','context'):
        browser = folder/'capture'/profile/'report.json'
        result = read(browser)
        matching_cases(result['cases'], expected)
        if (result['status'] != 'PASS' or result['run'] != run or
                result['file_sha256'].get(relative_manifest) != manifest_sha):
            raise ValueError('Chromium capture is unavailable or stale for ' + profile)
        for row in result['cases']:
            node = row['parity']
            if node['status'] != 'PASS' or not 0 <= node['max_error_m'] <= TOLERANCE_M:
                raise ValueError('Chromium node correspondence failed')
            if profile == 'contact':
                surface = row['surface_parity']
                if (surface['status'] != 'PASS' or surface['threshold_m'] != TOLERANCE_M or
                        not 0 <= surface['max_error_m'] < TOLERANCE_M or surface['vertices'] != 70959):
                    raise ValueError('Chromium skinned-surface correspondence failed')
        proof.append(browser)

    sealed = []
    for row in measured['cases']:
        passed = confirmed_geometry(row)
        sealed.append({**row, 'technical_pass':passed, 'correspondence_pass':True,
                       'status':'PASS' if passed else 'PARTIAL'})
    status = 'STATIC_TECHNICAL_PASS' if any(row['technical_pass'] for row in sealed) else 'PARTIAL'
    path = folder/'validation.json'
    write_json(path, dict(schema='hand-capabilities-validation/1', status=status, manifest_sha256=manifest_sha,
               cases=sealed, human_approved=False, movement='NOT EVALUATED', handhold='BLOCKED', bilateral='BLOCKED',
               correspondence_evidence={p.relative_to(folder).as_posix():digest(p) for p in proof}))
    return path


def crop_boxes(points, camera, padding):
    px = project(points, camera, 960)
    size = min(960, int(np.ceil(np.ptp(px, axis=0).max() + padding)))
    center = (px.min(axis=0) + px.max(axis=0)) / 2
    x, y = np.clip(np.rint(center - size/2).astype(int), 0, 960-size)
    return int(x), int(y), int(x+size), int(y+size)


def detail_images(folder):
    """Crop matched renders using projected, unchanged camera metadata."""
    record = read(folder/'validation.json')
    capture = read(folder/'capture/contact/report.json')
    cases = {row['id']:case_data(folder/(row['id']+'.glb')) for row in record['cases']}
    shots = {row['id']: {s['view']:s for s in row['views'] if s['pixels']==960}
             for row in capture['cases']}
    reports = {name:read(folder/(('index-control' if name=='control' else name)+'-faces.json')) for name in cases}
    first = next(iter(cases))
    jaw_points, index_points, web_points = [], [], []
    for measured in record['cases']:
        name = measured['id']
        case = cases[name]
        by_name = case['clip'].by_name
        scoped = ('finger1-1.L', 'finger1-2.L', 'finger1-3.L', 'finger2-1.L', 'wrist.L')
        skin = case['posed']
        face_ids = measured['contact']['index']['patch_faces'] or reports[name]['best_oriented_triplet']['face_ids']
        index_points.extend(skin[case['data']['tri'][face_ids]].reshape(-1,3))
        web_points.extend(case['world'][by_name[joint]][:3, 3] for joint in scoped)
        witness = measured['contact']['little']['witness']
        jaw_points.extend((witness['equipment_point'], witness['hand_point'], case['world'][by_name['finger5-3.L']][:3, 3]))
    regions = (
        ('index-pad', 'Index pad projection', 'fingers', index_points, 195),
        ('index-web', 'Thumb and index web', 'palm', web_points, 120),
        ('little-head', 'Little finger and adjacent head', 'palm', jaw_points, 170),
    )
    parts = ['<section><h2>Matched contact details</h2><p>Green marks the measured qualifying index faces. Amber outlines the best oriented triplet. The overlay projects onto the image, including tissue hidden by the shaft.</p><div class="grid">']
    for kind, title, view, points, padding in regions:
        camera = shots[first][view]['state']
        box = crop_boxes(points, camera, padding)
        for measured in record['cases']:
            name = measured['id']
            shot = shots[name][view]
            if any(shot['state'][key] != camera[key] for key in ('camera','target','up','fov')):
                raise ValueError('Detail camera differs between cases')
            with Image.open(ROOT/shot['path']) as source:
                rgb = source.convert('RGBA')
            if kind == 'index-pad':
                posed = cases[name]['posed']
                tri = cases[name]['data']['tri']
                contact = measured['contact']['index']['patch_faces']
                next_triplet = reports[name]['best_oriented_triplet']['face_ids']
                overlay = Image.new('RGBA', rgb.size)
                draw = ImageDraw.Draw(overlay)
                for face in next_triplet:
                    polygon = list(map(tuple, project(posed[tri[face]], camera, 960)))
                    draw.line(polygon + [polygon[0]], fill='#ffbb72', width=3)
                for face in contact:
                    polygon = list(map(tuple, project(posed[tri[face]], camera, 960)))
                    draw.polygon(polygon, fill=(61, 202, 147, 125), outline='#b2f4d6', width=2)
                rgb = Image.alpha_composite(rgb, overlay)
            for size in (320, 960):
                image = rgb.crop(box).convert('RGB').resize((size, size), Image.Resampling.LANCZOS)
                if kind == 'little-head':
                    draw = ImageDraw.Draw(image)
                    font = ImageFont.load_default(size=max(13, round(size*.027)))
                    gap = measured['heads']['negative']['arm_gap_m'] * 1000
                    label = f'Adjacent head gap {gap:.3f} mm'
                    draw.rectangle((6, 6, 18+draw.textlength(label,font=font), 13+font.size), fill='#121b26')
                    draw.text((12, 8), label, fill='#e6edf5', font=font)
                with (folder/f'{name}-{kind}-{size}.png').open('xb') as handle:
                    image.save(handle, format='PNG')
            parts.append(f'<figure><a href="{name}-{kind}-960.png"><img width="320" height="320" loading="lazy" '
                         f'src="{name}-{kind}-320.png" alt="{escape(title)} for {name}"></a>'
                         f'<figcaption>{escape(title)} · {name}</figcaption></figure>')
    return ''.join(parts)+'</div></section>'


def review(run):
    path = gallery(run)
    html = path.read_text(encoding='utf-8')
    details = detail_images(path.parent)
    marker = '</main></html>'
    if not html.endswith(marker):
        raise ValueError('Unexpected base gallery markup')
    path.write_text(html.removesuffix(marker) + details + marker, encoding='utf-8')
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    print(seal(args.run) if args.seal else review(args.run))
