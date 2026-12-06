"""Create a matched, offline still-image review for held elbow calibration."""

import argparse
from html import escape
import json
from pathlib import Path

from PIL import Image, ImageDraw

from hand_capabilities import ROOT, digest, output_path
from hand_contact_alignment import case_data
from hand_elbow_review import make_panel, project


CASES = ('control', 'pivot', 'weights', 'projected', 'retained', 'combined')
VIEWS = {
    'side': 'Lateral elbow', 'three': 'Oblique elbow', 'dorsal': 'Dorsal / outer elbow',
    'palm': 'Palm / inner elbow', 'wrist': 'Wrist and forearm', 'fingers': 'Hand and dumbbell',
    'context': 'Full arm context',
}
SIZES = (320, 960)
CAMERA = ('camera', 'target', 'up', 'fov')
PATCHES = {'palm': '#56b4e9', 'thumb': '#e69f00', 'index': '#ee82bc',
           'middle': '#00c792', 'ring': '#eedb54', 'little': '#ab99ff'}


def read(path):
    return json.loads(path.read_bytes())


def child(folder, name):
    file = folder / name
    if not file.resolve().is_relative_to(folder.resolve()):
        raise ValueError(f'Evidence path escapes the run: {name}')
    return file


def capture_file(folder, shot):
    file = Path(shot['file'])
    # The grip capture tool records the basename inside its capture folder.
    if file.name != shot['file']:
        raise ValueError('Expected a capture basename')
    return child(folder / 'capture', file)


def verify(folder, selected):
    manifest_file = folder / 'manifest.json'
    manifest = read(manifest_file)
    gate = read(folder / 'gate-a.json')
    browser_file = folder / 'capture' / 'browser.json'
    browser = read(browser_file)
    manifest_hash = digest(manifest_file)
    if browser['status'] != 'PASS' or browser['manifest_sha256'] != manifest_hash:
        raise ValueError('Browser capture is failed or stale')
    arm_file = folder / 'capture' / 'arm-views.json'
    capture = read(arm_file) if arm_file.is_file() else browser
    if capture is not browser and (capture['source_browser_sha256'] != digest(browser_file)
            or capture['status'] != 'PASS' or capture['manifest_sha256'] != manifest_hash):
        raise ValueError('Supplemental arm views are failed or stale')
    entries = {row['id']: row for row in manifest['cases']}
    authorized = set(CASES)
    if (len(entries) != len(manifest['cases']) or not set(CASES[:4]) <= entries.keys()
            or entries.keys() - authorized or entries.keys() != gate['cases'].keys()
            or selected not in entries or selected == 'control'):
        raise ValueError('Unexpected held-pose case set or selected comparison')
    browser_cases = {row['id']: row for row in browser['cases']}
    if len(browser_cases) != len(browser['cases']) or entries.keys() != browser_cases.keys():
        raise ValueError('Browser parity case set differs from the manifest')
    for ident, entry in entries.items():
        expected = entry['sha256']
        observed = (gate['cases'][ident]['glb_sha256'], browser_cases[ident]['glb_sha256'],
                    digest(child(folder, entry['glb'])))
        if not browser_cases[ident]['passed'] or any(value != expected for value in observed):
            raise ValueError(f'Mismatched GLB or browser parity: {ident}')

    captures = {}
    for shot in capture['screenshots']:
        ident, view, size = shot['id'], shot['view'], shot['pixels']
        key = ident, view, size
        if ident not in entries or view not in VIEWS or size not in SIZES or shot['time'] != 0:
            continue
        if key in captures:
            raise ValueError(f'Duplicate capture: {key}')
        file = capture_file(folder, shot)
        if digest(file) != shot['sha256']:
            raise ValueError(f'Capture bytes changed: {file.name}')
        with Image.open(file) as image:
            if image.size != (size, size):
                raise ValueError(f'Incorrect capture dimensions: {file.name}')
            image.verify()
        captures[key] = shot
    for view in VIEWS:
        reference = captures['control', view, 960]['state']
        for ident in entries:
            for size in SIZES:
                shot = captures[ident, view, size]
                if any(shot['state'][key] != reference[key] for key in CAMERA):
                    raise ValueError(f'Capture camera differs: {ident}/{view}/{size}')
    return entries, gate, captures, capture is not browser


def contact_panel(image, shot, case, row):
    layer = Image.new('RGBA', image.size)
    draw = ImageDraw.Draw(layer)
    tri, posed = case['data']['tri'], case['posed']
    contacts = row['geometry']['grip']['contacts']
    for region, color in PATCHES.items():
        for face in contacts[region]['patch_faces']:
            points = project(posed[tri[face]], shot['state'], shot['pixels'])
            fill = tuple(bytes.fromhex(color[1:])) + (95,)
            draw.polygon(list(map(tuple, points)), fill=fill, outline=color)
    return Image.alpha_composite(image.convert('RGBA'), layer).convert('RGB')


def save(folder, name, image):
    with child(folder, name).open('xb') as handle:
        image.save(handle, format='PNG')


def annotated_name(ident, view, size):
    return f'annotated-{ident}-{view}-{size}.png'


def pair_name(selected, view, size):
    return f'control-vs-{selected}-{view}-{size}.png'


def matched_pngs(folder, entries, gate, captures, selected):
    derived = [annotated_name(ident, view, size)
               for ident in entries for view in VIEWS for size in SIZES]
    pair_views = ('side', 'three', 'fingers')
    derived.extend(pair_name(selected, view, size) for view in pair_views for size in SIZES)
    if any(child(folder, name).exists() for name in ['review.html', *derived]):
        raise FileExistsError('Refusing to overwrite existing gallery output')
    for ident, entry in entries.items():
        case = case_data(child(folder, entry['glb']))
        row = gate['cases'][ident]
        for view in VIEWS:
            for size in SIZES:
                raw = captures[ident, view, size]
                shot = {**raw, 'file': capture_file(folder, raw).relative_to(
                    ROOT / 'outputs' / 'hand-capabilities').as_posix()}
                panel = make_panel(shot, case, row, entry['name'])
                if view == 'fingers':
                    panel = contact_panel(panel, shot, case, row)
                save(folder, annotated_name(ident, view, size), panel)
    for view in pair_views:
        for size in SIZES:
            pair = Image.new('RGB', (2 * size, size))
            for column, ident in enumerate(('control', selected)):
                with Image.open(child(folder, annotated_name(ident, view, size))) as panel:
                    pair.paste(panel, (column * size, 0))
            save(folder, pair_name(selected, view, size), pair)


def image_link(small, large, label):
    return (f'<a href="{escape(large)}"><img loading="lazy" src="{escape(small)}" '
            f'alt="{escape(label)}"></a><figcaption>{escape(label)}</figcaption>')


def html(folder, entries, gate, captures, selected, supplemental):
    navigation = ' · '.join(f'<a href="#{ident}">{escape(entries[ident]["name"])}</a>'
                            for ident in CASES if ident in entries and ident != 'control')
    palette = ' '.join(f'<span style="--swatch:{color}">{region}</span>' for region, color in PATCHES.items())
    sections = []
    for ident in (selected, *(key for key in CASES[1:] if key in entries and key != selected)):
        row = gate['cases'][ident]['result']
        outcome = 'PASS' if row['gate_a'] else 'BLOCKED'
        figures = []
        for view, title in VIEWS.items():
            cells = []
            for style in ('Raw', 'Annotated'):
                for case in ('control', ident):
                    if style == 'Raw':
                        images = [capture_file(folder, captures[case, view, size]).relative_to(folder).as_posix()
                                  for size in SIZES]
                    else:
                        images = [annotated_name(case, view, size) for size in SIZES]
                    cells.append(f'<figure>{image_link(*images, f"{style} · {case}")}</figure>')
            figures.append(f'<h3>{title}</h3><div class="grid">{"".join(cells)}</div>')
        control_glb = escape(entries['control']['glb'])
        candidate_glb = escape(entries[ident]['glb'])
        sections.append(f'<section id="{ident}"><h2>{escape(entries[ident]["name"])}</h2>'
                        f'<p>Gate A {outcome}. Six-region grip {"PASS" if row["grip"] else "FAIL"}. '
                        f'{row["arm_pairs"]} proper arm crossing pairs and '
                        f'{row["elbow_compressed"]} compressed elbow edges.</p>'
                        f'<p><a href="{control_glb}">Control GLB</a> · '
                        f'<a href="{candidate_glb}">Candidate GLB</a></p>{"".join(figures)}</section>')
    links = ' · '.join(f'<a href="{pair_name(selected, view, size)}">{VIEWS[view]} {size} px per case</a>'
                       for view in ('side', 'three', 'fingers') for size in SIZES)
    primary = image_link(pair_name(selected, 'side', 320), pair_name(selected, 'side', 960),
                         f'Control on the left, {selected} on the right')
    arm_link = ' · <a href="capture/arm-views.json">Supplemental arm views</a>' if supplemental else ''
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MPFB elbow calibration · held poses</title>
<style>
body{{font:16px/1.5 system-ui;margin:24px auto;padding:0 16px;max-width:930px;background:#121b26;color:#eef4ff}}
a{{color:#a6d4ff}} img{{width:100%;display:block}} figure{{margin:0 0 16px}} figcaption{{color:#c2cddd}}
.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 16px}}
section{{margin:36px 0;border-top:1px solid #485466}} .legend span{{display:inline-block;margin-right:1em}}
.legend span::before{{content:'';display:inline-block;height:.8em;width:.8em;margin-right:.3em;background:var(--swatch)}}
</style>
<h1>MPFB elbow calibration</h1>
<p>Held-pose Gate A {escape(str(gate['gate_a']))}. Human review is pending.</p>
<p>{navigation} · <a href="gate-a.json">Measurements</a> · <a href="capture/browser.json">Capture and parity</a>{arm_link}</p>
<figure>{primary}</figure><p>{links}</p>
<p>Red outlines mark projected crossing faces in the original arm scope, gold marks compressed edges, and violet marks collapsed faces.
The colored hand outlines mark qualifying projected contact faces. These projections ignore occlusion, so a line can appear over tissue or equipment that hides its true position.</p>
<p class="legend">{palette}</p>
<p>Select any still for its 960-pixel version. Raw and annotated pairs use the same camera and crop.</p>
{"".join(sections)}
</html>'''


def build(run, selected):
    folder = output_path(run)
    entries, gate, captures, supplemental = verify(folder, selected)
    page = html(folder, entries, gate, captures, selected, supplemental)
    matched_pngs(folder, entries, gate, captures, selected)
    destination = folder / 'review.html'
    with destination.open('x', encoding='utf-8') as handle:
        handle.write(page)
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--selected', choices=CASES[1:], required=True)
    args = parser.parse_args()
    print(build(args.run, args.selected))
