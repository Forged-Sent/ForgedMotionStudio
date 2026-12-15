"""Verify the isolated attachment GLB in the existing Heatsy consumers."""

import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from uuid import uuid4

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heatsy_gltf import accessor, load
from heatsy_squat import ROOT, sample
from heatsy_thigh_basis import SAMPLE_SHA
from heatsy_thigh_verify import browser, read, run_logged
from heatsy_validate import sha

PHASES = [0, .25, .5, .75, 1, .123, .337, .611]
LIMIT = 1e-5


def native(staged):
    import heatsy_squat_blender
    from heatsy_thigh_native import whole_surface

    if (staged.parent != ROOT/'work' or not staged.name.startswith('sartorius-consumer-')
            or sha(staged/'sample-indices.json') != SAMPLE_SHA
            or any((staged/f).exists() for f in ('blender-parity.json', 'native-whole-surface.json'))):
        raise ValueError('Expected fresh native evidence staging with the pinned landmark set')
    heatsy_squat_blender.OUT = staged
    heatsy_squat_blender.main()
    whole_surface(staged)


def surface_ids(g, binary, part=95):
    from heatsy_sartorius import PART, WITNESS

    primitive, = g['meshes'][0]['primitives']
    parts = accessor(g, binary, primitive['attributes']['_PART_ID']).ravel()
    expected_vertices, expected_faces = {PART: (569, 1142), 103: (281, 558)}[part]
    vertices = np.flatnonzero(parts == part)
    tri = accessor(g, binary, primitive['indices']).reshape(-1, 3)
    incident = tri[(parts[tri] == part).any(axis=1)]
    if (len(vertices) != expected_vertices or len(incident) != expected_faces or not (parts[incident] == part).all()
            or not (parts[WITNESS] == PART).all()):
        raise ValueError(f'Unexpected left proximal muscle topology for part {part}')
    return vertices, np.searchsorted(vertices, incident)


def part_poses(g, binary, vertices):
    # Preserve the exported basis, sampler and joint tree. Only the two
    # selected rotation tracks run in each isolated joint challenge.
    poses = {}
    for name, joint in [('isolated-hip', 'thigh'), ('isolated-knee', 'shin')]:
        animation, = g['animations']
        rotated = {joint + '.L', joint + '.R'}
        channels = [c for c in animation['channels'] if c['target']['path'] == 'rotation'
                    and g['nodes'][c['target']['node']]['name'] in rotated]
        if len(channels) != 2:
            raise ValueError('Missing bilateral diagnostic tracks')
        diag = dict(g, animations=[dict(animation, channels=channels)])
        poses[name] = sample(diag, binary, 1.5, indices=vertices)[0]
    for name, time in [('standing', 0), ('bottom', 1.5)]:
        poses[name] = sample(g, binary, time, indices=vertices)[0]
    return poses


def details(out, candidate):
    from PIL import Image, ImageDraw, ImageFont
    from heatsy_sartorius import CONTROL, WITNESS

    control, binary = load(CONTROL/'heatsy-squat.glb')
    vertices, triangles = surface_ids(control, binary)
    control_poses = part_poses(control, binary, vertices)
    model, blob = load(candidate)
    ids, faces = surface_ids(model, blob)
    np.testing.assert_array_equal(ids, vertices)
    np.testing.assert_array_equal(faces, triangles)
    trial = part_poses(model, blob, ids)
    witness = np.searchsorted(ids, WITNESS)
    # Face the proximal witness patch using the control's geometry in each
    # pose. Both panels share its exact center, orientation and 90 mm field.
    incident = triangles[np.isin(triangles, witness).any(axis=1)]
    views = {}
    for name, points in control_poses.items():
        origin = points[witness].mean(axis=0)
        local = points[incident] - origin
        direction = np.cross(local[:, 1]-local[:, 0], local[:, 2]-local[:, 0]).sum(axis=0)
        direction /= np.linalg.norm(direction)
        right = np.cross([0., 1., 0.], direction)
        right /= np.linalg.norm(right)
        up = np.cross(direction, right)
        basis = np.stack([right, -up, direction], axis=1)
        if not np.isfinite(basis).all():
            raise ValueError('Degenerate witness view')
        info = dict(origin_m=origin.tolist(), axes=basis.T.tolist(), field_width_m=.09,
                    witness_indices=WITNESS, panels={})
        for size in (960, 320):
            figure = Image.new('RGB', (size * 2, size), '#151c26')
            font = ImageFont.load_default(size=max(12, size // 40))
            for index, (label, world) in enumerate([('Control', points), ('Derivative', trial[name])]):
                panel = Image.new('RGB', (size, size), '#151c26')
                draw = ImageDraw.Draw(panel)
                projected = (world-origin) @ basis
                xy = projected[:, :2] * (size / .09) + size / 2
                polys = projected[triangles]
                # Screen Y is reflected, so reverse winding for lighting.
                normals = np.cross(polys[:, 2]-polys[:, 0], polys[:, 1]-polys[:, 0])
                normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-15)
                lighting = np.clip(.50 + .35*normals[:, 2] - .15*normals[:, 1], .2, 1.)
                for face in np.argsort(polys[:, :, 2].mean(axis=1), kind='stable'):
                    color = tuple((np.array([232, 162, 122])*lighting[face]).astype(int))
                    draw.polygon(xy[triangles[face]].ravel().tolist(), fill=color)
                # An always-visible annotation marks the measured edge; it
                # does not change the geometry or establish surface visibility.
                draw.line(xy[witness].ravel().tolist(), fill='#61efff', width=max(2, size//220))
                for x, y in xy[witness]:
                    r = max(2, size//180)
                    draw.ellipse((x-r, y-r, x+r, y+r), fill='#e3fdff')
                length = float(np.linalg.norm(world[witness[1]] - world[witness[0]]) * 1000)
                info['panels'][label] = dict(edge_mm=length)
                text = f'{label}  /  {name.replace("-", " ")}  /  {length:.2f} mm'
                draw.rectangle((0, 0, size, size*.08), fill='#151c26')
                draw.text((size*.025, size*.018), text, fill='#fafafa', font=font)
                figure.paste(panel, (index*size, 0))
            figure.save(out/f'{name}-{size}.png')
        views[name] = info
    return views


def difference(observed, expected):
    observed, expected = np.array(observed), np.array(expected)
    if observed.shape != expected.shape or not np.isfinite(observed-expected).all():
        raise ValueError('Invalid consumer sample')
    return float(np.max(abs(observed-expected)))


def verify(name, shared=False):
    from heatsy_sartorius import CONTROL, CONTROL_SHA, run_folder

    fixture = run_folder(name)
    path = fixture/'heatsy-squat.glb'
    digest = sha(path)
    timing = read(fixture/'retarget.json')
    provenance = read(fixture/'provenance.json')
    if (sha(CONTROL/'heatsy-squat.glb') != CONTROL_SHA or digest == CONTROL_SHA
            or any(r['glb_sha256'] != digest or r['attachment_parent_sha256'] != CONTROL_SHA
                   for r in (provenance, timing)) or sha(fixture/'sample-indices.json') != SAMPLE_SHA
            or (timing['duration'], timing['fps'], timing['source_frames']) != (3, 30, 91)):
        raise ValueError('Expected the pinned control, identified attachment GLB and 91-frame fixture')
    prior = read(CONTROL/'native-whole-surface.json')
    if (prior['glb_sha256'] != CONTROL_SHA or not prior['passed'] or prior['vertices'] != 79674
            or [r['phase'] for r in prior['samples']] != PHASES or not prior['maximum_component_m'] < LIMIT):
        raise ValueError('Stored full-surface control disagrees with the input')
    # Review evidence inherits the fixture's access permissions. Keep private
    # temporary-directory permissions for the transient Blender/browser stage.
    out = fixture / ('consumer-' + uuid4().hex)
    out.mkdir()
    print(f'Consumer evidence: {out}', flush=True)
    model, blob = load(path)
    ids, _ = surface_ids(model, blob)
    original = read(fixture/'sample-indices.json')
    extended = original + ids.tolist()
    muscle_start, muscle_end = len(original), len(extended)
    if shared:
        tfl_ids, _ = surface_ids(model, blob, 103)
        extended.extend(tfl_ids.tolist())
    blender = ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
    with tempfile.TemporaryDirectory(prefix='sartorius-consumer-', dir=ROOT/'work') as tmp:
        stage = Path(tmp)
        for f in ('heatsy-squat.glb', 'retarget.json', 'sample-indices.json'):
            shutil.copyfile(fixture/f, stage/f)
        run_logged(['node', 'studio/validate_gltf.mjs', str(stage/path.name)], out/'gltf.log')
        shutil.copyfile(stage/'heatsy-squat.glb.gltf.json', out/'gltf.json')
        run_logged([str(blender), '--background', '--factory-startup', '-t', '2', '--python-exit-code',
                    '1', '--python', str(Path(__file__).resolve()), '--', str(stage)], out/'blender.log')
        for f in ('blender-parity.json', 'native-whole-surface.json'):
            shutil.copyfile(stage/f, out/f)
        # Keep the historical prefix verbatim; each following block is a
        # complete target part even where it overlaps historical landmarks.
        (stage/'sample-indices.json').write_text(json.dumps(extended))
        shutil.copyfile(stage/'sample-indices.json', out/'browser-indices.json')
        browser(stage)
        shutil.move(stage/'poses', out/'poses')
        shutil.move(stage/'chromium.log', out/'chromium.log')
        web = read(stage/'poses-preview.json')
        web['screenshots'] = ['poses/'+Path(p).name for p in web['screenshots']]
        (out/'chromium.json').write_text(json.dumps(web, indent=2))
    sampled = read(out/'blender-parity.json')
    dense = read(out/'native-whole-surface.json')
    gltf = read(out/'gltf.json')
    if (any(r['glb_sha256'] != digest for r in (sampled, dense, web, gltf)) or
            any(r['status'] != 'PASS' for r in (sampled, web, gltf)) or gltf['issues']['numErrors'] or
            not dense['passed'] or dense['vertices'] != 79674 or not dense['maximum_component_m'] < LIMIT or
            len(original) != 1107 or sampled['vertices_per_pose'] != 1107 or
            any([r['phase'] for r in rows] != PHASES for rows in (dense['samples'], sampled['poses'], web['samples']))):
        raise ValueError('Consumer identity, pose scope or parity failure')
    rows = []
    for native_row, chromium in zip(sampled['poses'], web['samples']):
        phase = chromium['phase']
        positions, normals, world = sample(model, blob, phase*3, indices=extended, normals=True)
        joints = model['skins'][0]['joints']
        bones = [np.array(chromium['bones'][model['nodes'][j]['name'].replace('.', '')]).reshape(4,4).T for j in joints]
        rows.append(dict(phase=phase,
                         native_vs_browser_m=difference(native_row['positions'], chromium['positions'][:1107]),
                         historical_browser_vs_raw_m=difference(chromium['positions'][:1107], positions[:1107]),
                         sartorius_browser_vs_raw_m=difference(chromium['positions'][muscle_start:muscle_end],
                                                               positions[muscle_start:muscle_end]),
                         browser_normal=difference(chromium['normals'], normals),
                         browser_joints=difference(bones, world[joints])))
        if shared:
            rows[-1]['tfl_browser_vs_raw_m'] = difference(chromium['positions'][muscle_end:],
                                                          positions[muscle_end:])
    maxima = {k:max(r[k] for r in rows) for k in rows[0] if k != 'phase'}
    views = details(out, path)
    passed = max(maxima.values()) < LIMIT
    report = dict(consumer_pass=passed, geometry_approval='pending', public_ready=False,
                  control_sha256=CONTROL_SHA, glb_sha256=digest, limit=LIMIT,
                  control_native_component_m=prior['maximum_component_m'],
                  dense_native_component_m=dense['maximum_component_m'], samples=rows, maximum=maxima,
                  chromium=web['browser'], blender=sampled['blender'], validator=gltf['validatorVersion'],
                  gltf_errors=gltf['issues']['numErrors'], gltf_warnings=gltf['issues']['numWarnings'],
                  visual_method='Depth-sorted orthographic triangles of left sartorius 95, fixed control camera per pair; cyan overlay marks the measured edge.', views=views)
    if shared:
        from heatsy_interface_views import render_interface
        report['interface_views'] = render_interface(out, CONTROL/'heatsy-squat.glb', path)
        report['browser_vertices_by_part'] = {95: len(ids), 103: len(tfl_ids)}
    (out/'comparison.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ('samples', 'views')}, indent=2))
    return passed


if __name__ == '__main__':
    if '--background' in sys.argv and '--' in sys.argv:
        native(Path(sys.argv[sys.argv.index('--')+1]).resolve())
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--run', required=True)
        parser.add_argument('--shared', action='store_true', help='Also read back the full left TFL and render the interface')
        args = parser.parse_args()
        raise SystemExit(0 if verify(args.run, args.shared) else 2)
