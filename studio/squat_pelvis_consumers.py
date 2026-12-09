"""Compare the same indexed counterbalance skin in raw glTF, Blender and Chromium."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
from hand_capabilities_validate import Clip, body, load, posed_vertices, sha

CONTROL = ROOT / 'outputs/bodyweight-counterbalance/squat-technical.glb'
CONTROL_SHA = 'c7db900a67c026ce1574c9a6824d7282da7da3e77f3e9f616f8e1860cde4974c'
LIMIT = 1e-5
WITNESSES = {'medial-onset': (22, (84795, 85341)), 'abdominal-bottom': (46, (84439, 85287))}
PELVIS_CONTROL = ROOT / 'outputs/bodyweight-pelvis/crease/squat-technical.glb'
PELVIS_SHA = '94e86226d6aa26f339242e4ac6a42dd8c7dc694a03f422cd3d2afaddea9428a3'
ABDOMINAL_CONTROL = ROOT / 'outputs/bodyweight-residuals/abdominal-boundary/squat-technical.glb'
ABDOMINAL_SHA = '24abf1389335753906928507ccbd14063c9c23da99a1c87f3e4e5506222d615a'
KNEE_WITNESSES = {'right-knee-bottom': (46, (33529, 33728)), 'left-knee-bottom': (46, (86496, 86697))}
# Left-to-right order in the exported mesh, with the shortest ratio at center.
SHORT_EDGES = np.array([[6456, 49545], [60905, 49547], [22917, 6461], [29386, 67442], [38436, 17164]])


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def asset(path):
    doc, binary = load(path)
    mesh, = doc['meshes']
    primitive, = mesh['primitives']
    if (primitive.get('targets') or 'WEIGHTS_1' in primitive['attributes']
            or len(doc['animations']) != 1 or primitive.get('mode', 4) != 4):
        raise ValueError('Expected one four-weight skinned triangle primitive and a single clip')
    return body(doc, binary), Clip(doc, binary)


def native(job, stage):
    import bpy
    from qa_glb import WATCH

    def positions(obj):
        xyz = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
        obj.data.vertices.foreach_get('co', xyz.ravel())
        m = np.asarray(obj.matrix_world)
        world = xyz @ m[:3, :3].T + m[:3, 3]
        return world[:, (0, 2, 1)] * [1., 1., -1.]

    results = {}
    for label, case in job['cases'].items():
        path = ROOT / case['model']
        if sha(path) != case['sha256']:
            raise ValueError('Native received different GLB bytes')
        data, clip = asset(path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps = 30
        bpy.ops.import_scene.gltf(filepath=str(path), bone_heuristic='BLENDER', merge_vertices=False,
                                  disable_bone_shape=True)
        obj, = [o for o in scene.objects if o.type == 'MESH']
        rig, = [o for o in scene.objects if o.type == 'ARMATURE']
        native_tri = np.empty(len(obj.data.loops), dtype=np.int32)
        obj.data.loops.foreach_get('vertex_index', native_tri)
        np.testing.assert_array_equal(native_tri.reshape(-1, 3), data['tri'])
        rest = positions(obj)
        rest_error = maximum_distance(rest, data['attributes']['POSITION'])[0]
        if rest_error >= LIMIT:
            raise ValueError('Unposed mesh changed or native index correspondence failed')
        rows = []
        for i, t in enumerate(job['times']):
            frame = t * scene.render.fps
            scene.frame_set(math.floor(frame), subframe=frame % 1)
            obj_eval = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            points = positions(obj_eval)
            world = clip.world(t)
            maximum, worst = maximum_distance(points, posed_vertices(data, world))
            native_joints = np.array([rig.matrix_world @ rig.pose.bones[n].head for n in WATCH])
            expected = [np.array(world[clip.by_name[n]])[:3, 3] for n in WATCH]
            joint_error = maximum_distance(native_joints[:, (0, 2, 1)] * [1., 1., -1.], expected)[0]
            points.astype('<f8').tofile(stage / f'{label}-{i}-native.bin')
            rows.append(dict(time=t, raw_vs_native_m=maximum, worst_vertex=worst, joints_m=joint_error))
        results[label] = dict(glb_sha256=case['sha256'], rest_error_m=rest_error,
                              vertices=len(rest), triangles=len(data['tri']), joints=WATCH, samples=rows)
    dump(stage / 'native.json', dict(blender=bpy.app.version_string,
         blender_build=bpy.app.build_hash.decode('ascii'), cases=results))


def maximum_distance(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.ndim != 2 or len(a) == 0 or a.shape[1] != 3:
        raise ValueError('Mismatched vertex or joint count')
    distances = np.linalg.norm(a - b, axis=1)
    if not np.isfinite(distances).all():
        raise ValueError('Nonfinite surface or joint readback')
    index = int(distances.argmax())
    return float(distances[index]), index


def shading_angles(data, world, faces, points):
    """Compare the r170 skin shader's corner normals with deformed triangle normals."""
    from hand_reusable import skin_linear

    tri = data['tri'][faces]
    vertex_normals = np.einsum('nij,nj->ni', skin_linear(data, world), data['attributes']['NORMAL'])
    lengths = np.linalg.norm(vertex_normals, axis=1)
    corners = (vertex_normals / np.maximum(lengths[:, None], 1e-12))[tri]
    xyz = points[tri]
    faces_n = np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0])
    doubled_area = np.linalg.norm(faces_n, axis=1)
    valid = (doubled_area > 2e-12) & (lengths[tri].min(axis=1) > 1e-12)
    normals = faces_n / np.maximum(doubled_area[:, None], 2e-12)
    dots = np.einsum('nkj,nj->nk', corners, normals)
    return np.degrees(np.arccos(np.clip(dots.min(axis=1), -1, 1))), valid


def capture_metrics(out, capture):
    from PIL import Image

    path = out / capture['file']
    if sha(path) != capture['sha256']:
        raise ValueError('Captured image identity changed')
    image = np.asarray(Image.open(path).convert('RGB'), dtype=int)
    size = capture['pixels_per_panel']
    if image.shape != (size, 2 * size, 3):
        raise ValueError('Unexpected side-by-side image shape')
    # Captions identify each input. Exclude them when comparing the images.
    left, right = np.split(image[round(size*.12):], 2, axis=1)
    background = [16, 21, 28]
    coverage = [float((np.max(abs(panel-background), axis=2) > 8).mean()) for panel in (left, right)]
    if min(coverage) < .02:
        raise ValueError('Missing model in captured panel')
    return dict(foreground_fractions=coverage,
                image_difference_fraction_over_8=float((np.max(abs(right-left), axis=2) > 8).mean()))


def lateral_contours(view, tri, panels):
    """Measure section arc length and distance on the same 35 mm disk in both exports."""
    from squat_pelvis_sections import clipped_segments

    radius, step = .035, .0002
    center = np.array(view['origin'])
    curves = {}
    for label, xyz in panels.items():
        _, segments = clipped_segments(xyz[tri], center, view['normal'])
        start = segments[:, 0] - center
        delta = segments[:, 1] - segments[:, 0]
        squared = np.einsum('ij,ij->i', delta, delta)
        valid = squared > 1e-20
        start, delta, squared = start[valid], delta[valid], squared[valid]
        nearest = -np.einsum('ij,ij->i', start, delta) / squared
        foot = start + nearest[:, None] * delta
        h2 = radius**2 - np.einsum('ij,ij->i', foot, foot)
        span = np.sqrt(np.maximum(h2, 0) / squared)
        lo, hi = np.maximum(0, nearest - span), np.minimum(1, nearest + span)
        keep = (h2 > 0) & (hi > lo)
        if not keep.any():
            raise ValueError('Posterior sagittal neighborhood contains no section')
        curves[label] = np.stack([start[keep] + t[keep, None] * delta[keep] for t in (lo, hi)], axis=1)

    def directed(source, target):
        target_start = target[:, 0]
        target_delta = target[:, 1] - target_start
        length2 = np.einsum('ij,ij->i', target_delta, target_delta)
        distances = []
        for a, b in source:
            steps = max(1, math.ceil(np.linalg.norm(b-a) / step))
            offset = np.linspace(a, b, steps + 1)[:, None, :] - target_start
            alpha = np.clip(np.einsum('nsi,si->ns', offset, target_delta) / length2, 0, 1)
            closest = np.linalg.norm(offset - alpha[:, :, None] * target_delta, axis=2).min(axis=1)
            distances.append(float(closest.max()))
        return 1000 * max(distances)

    control, candidate = curves['control'], curves['candidate']
    return dict(radius_mm=1000*radius, sample_spacing_at_most_mm=1000*step,
                section_length_mm={label: 1000 * float(np.linalg.norm(lines[:, 1] - lines[:, 0], axis=1).sum())
                                   for label, lines in curves.items()},
                control_to_candidate_max_mm=directed(control, candidate),
                candidate_to_control_max_mm=directed(candidate, control),
                scope='All triangle sections clipped to the same disk. Greatest sampled distance to the other '
                      'curve union. Each directed maximum may understate the continuous maximum by at most '
                      'half the sample spacing. Coincident sheets cannot be distinguished by nearest distance.')


def verify_recording(stage, out, name, frames, schedule, description):
    path = out / (name + '.mp4')
    frame_dir = stage / name
    sequence = str(frame_dir / '%04d.png')
    subprocess.run(['ffmpeg', '-n', '-v', 'error', '-framerate', '30', '-i', sequence, '-c:v', 'libx264',
                    '-threads', '2', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                    str(path)], check=True)
    metadata = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,nb_frames,r_frame_rate:frame=best_effort_timestamp_time',
        '-of', 'json', str(path)]))
    stream, = metadata['streams']
    pts = [float(f['best_effort_timestamp_time']) for f in metadata['frames']]
    if (int(stream['nb_frames']) != len(schedule) or stream['r_frame_rate'] != '30/1'
            or (stream['width'], stream['height']) != (1024, 512) or len(frames) != len(schedule)):
        raise ValueError('Unexpected comparison recording dimensions or timing')
    np.testing.assert_array_equal([f['seconds'] for f in frames], schedule)
    np.testing.assert_allclose(pts, schedule, rtol=0, atol=.000001)
    for i, frame in enumerate(frames):
        if sha(frame_dir / f'{i:04d}.png') != frame['sha256']:
            raise ValueError('Source frame changed after capture')
    stats = subprocess.run(['ffmpeg', '-i', str(path), '-framerate', '30', '-i', sequence,
                            '-lavfi', '[0:v][1:v]psnr', '-frames:v', str(len(frames)), '-f', 'null', '-'],
                           capture_output=True, text=True, check=True).stderr
    match = re.search(r'average:([\d.]+)', stats)
    if not match or float(match.group(1)) <= 35.:
        raise ValueError('Decoded comparison recording differs from Chromium source frames')
    return dict(file=path.name, sha256=sha(path), stream=stream, decoded_source_psnr_db=float(match.group(1)),
                capture=description,
                ffmpeg=subprocess.check_output(['ffmpeg', '-version'], text=True).splitlines()[0], source_frames=frames)


def verify(candidate, out, identity_control, study='pelvis', rejected=False):
    from squat_contact_build import BLENDER
    from squat_pelvis_sections import edge_projection, figure, slice_view

    residual = study in ('knee', 'abdominal-boundary', 'posterior-support')
    if study == 'posterior-support':
        source, source_hash = ABDOMINAL_CONTROL, ABDOMINAL_SHA
    else:
        source, source_hash = (PELVIS_CONTROL, PELVIS_SHA) if residual else (CONTROL, CONTROL_SHA)
    if (sha(source) != source_hash or (sha(candidate) == source_hash) != identity_control
            or not out.is_relative_to(ROOT / 'work') and not out.is_relative_to(ROOT / 'outputs')):
        raise ValueError('Expected pinned control, distinct candidate and a fresh local evidence folder '
                         '(use --identity-control only for a control-versus-itself calibration)')
    paths = dict(control=source, candidate=candidate)
    titles = {'knee': ('Pelvis control', 'Knee candidate'), 'pelvis': ('Counterbalance control', 'Pelvis candidate'),
              'posterior-support': ('Abdominal control', 'Posterior knee trial'),
              'abdominal-boundary': ('Pelvis control', 'Boundary candidate')}[study]
    if rejected:
        titles = (titles[0], 'Rejected ' + titles[1].lower())
    cases = {label: dict(model=p.relative_to(ROOT).as_posix(), sha256=sha(p)) for label, p in paths.items()}
    scripts = ('studio/squat_pelvis_consumers.py', 'studio/squat_pelvis_browser.mjs', 'studio/squat_pelvis_sections.py',
               'studio/hand_capabilities_validate.py', 'studio/heatsy_gltf.py', 'studio/hand_reusable.py', 'pipeline/qa_glb.py',
               'node_modules/three/src/renderers/shaders/ShaderChunk/skinnormal_vertex.glsl.js',
               'node_modules/three/build/three.module.js', 'node_modules/three/examples/jsm/loaders/GLTFLoader.js')
    revisions = {name: sha(ROOT / name) for name in scripts}
    assets = {label: asset(p) for label, p in paths.items()}
    control, clip = assets['control']
    other, trial = assets['candidate']
    np.testing.assert_array_equal(control['tri'], other['tri'])
    # Keep each ID attached to the same surface, including split seam vertices.
    for attr in ('POSITION', 'TEXCOORD_0'):
        np.testing.assert_array_equal(control['attributes'][attr], other['attributes'][attr])
    # Identify every changed positive-weight influence independent of skin joint
    # palette order. Duplicate seam vertices remain separately addressable.
    def influences(data):
        weights = data['attributes']['WEIGHTS_0']
        names = np.array(data['names'])[data['attributes']['JOINTS_0']]
        names = np.where(weights > 0, names, '')
        order = np.argsort(names, axis=1, kind='stable')
        return tuple(np.take_along_axis(values, order, axis=1) for values in (names, weights))

    changed = np.logical_or.reduce([np.any(a != b, axis=1)
                                    for a, b in zip(influences(control), influences(other))])
    if not identity_control and not changed.any():
        raise ValueError('Expected a derivative with at least one changed skin influence')
    incident = np.flatnonzero(changed[control['tri']].any(axis=1))
    root_times = clip.tracks[clip.by_name['root']]['translation'][0]
    np.testing.assert_array_equal(root_times, trial.tracks[trial.by_name['root']]['translation'][0])
    if len(root_times) != 91 or not np.allclose(root_times, np.arange(1, 92)/30, rtol=0, atol=2e-7):
        raise ValueError('Expected the original 91-key exported counterbalance timing')
    frames = [0, 1, 10.5, 21.5, 22, 30, 46, 64.5, 77, 90.5, 91]
    times = [float(np.interp(f, range(92), [0., *root_times])) for f in frames]
    views = {}
    witnesses = KNEE_WITNESSES if residual else WITNESSES
    for name, (frame, pair) in witnesses.items():
        t = times[frames.index(frame)]
        world = posed_vertices(control, clip.world(t))
        views[name] = dict(frame=frame, seconds=t, faces=pair,
                           **slice_view(world[control['tri'][list(pair)]]))
    if residual:
        # Include the leading hold at zero, all 91 authored keys and the loop closure.
        tracking = [dict(seconds=float(t)) for t in [0., *root_times]]
        recordings = {f'{study}-{camera}-loop': camera for camera in ('front','side')}
        capture_views = {'front-bottom': dict(**views['right-knee-bottom'], camera='front'),
                         'side-bottom': dict(**views['right-knee-bottom'], camera='side')}
        if study == 'posterior-support':
            # Follow the same patch through one descent/return. The sagittal plane and
            # camera target are computed once on the control and held for both skins.
            pair = KNEE_WITNESSES['right-knee-bottom'][1]
            for phase, frame in [('descent', 40), ('bottom', 46), ('return', 52)]:
                t = float(root_times[frame - 1])
                patch = posed_vertices(control, clip.world(t))[control['tri'][list(pair)]]
                center = patch.mean(axis=(0, 1))
                # Use the midpoint of the two x-intervals' overlap when one exists.
                lo, hi = max(patch[:, :, 0].min(axis=1)), min(patch[:, :, 0].max(axis=1))
                if hi > lo:
                    center[0] = (lo + hi) / 2
                views['right-lateral-' + phase] = dict(
                    frame=frame, seconds=t, faces=pair, origin=center.tolist(), normal=[-1, 0, 0],
                    right=[0, 0, 1], up=[0, 1, 0], plane='Sagittal through control right posterior patch')
                if phase != 'bottom':
                    capture_views['side-' + phase] = dict(seconds=t, origin=center.tolist(), camera='side',
                                                          kinds=['close'])
        if study == 'abdominal-boundary':
            bottom = views['right-knee-bottom']['seconds']
            edge_center = posed_vertices(control, clip.world(bottom))[SHORT_EDGES[2]].mean(axis=0).tolist()
            for camera in ('front', 'side'):
                capture_views[f'{camera}-abdominal-bottom'] = dict(seconds=bottom, origin=edge_center,
                                                                   camera=camera, kinds=['close'])
    else:
        tracking = []
        for frame in range(91):
            t = frame / 30
            world = clip.world(t)
            heads = [np.asarray(world[clip.by_name['upperleg01.' + side]])[:3, 3] for side in ('L', 'R')]
            tracking.append(dict(seconds=t, origin=np.mean(heads, axis=0).tolist()))
        recordings = {'pelvis-loop': 'tracking'}
        capture_views = views
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='pelvis-consumer-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        job = dict(times=times, frames=frames, cases=cases, views=capture_views, tracking=tracking,
                   titles=dict(zip(paths, titles)), recordings=recordings,
                   vertices=len(control['attributes']['POSITION']),
                   topology_sha256=hashlib.sha256(control['tri'].astype('<u4').tobytes()).hexdigest(),
                   out=out.relative_to(ROOT).as_posix())
        dump(stage / 'job.json', job)
        for tool, command in [
            ('native', [str(BLENDER), '-b', '--factory-startup', '-t', '2', '--python-exit-code', '1',
                        '-P', str(Path(__file__).resolve()), '--', str(stage)]),
            ('chromium', ['node', 'studio/squat_pelvis_browser.mjs', stage.relative_to(ROOT).as_posix()])]:
            with (out / (tool + '.log')).open('w', encoding='utf-8') as log:
                subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        browser = json.loads((stage / 'browser.json').read_bytes())
        blender = json.loads((stage / 'native.json').read_bytes())
        expected = {f'{name}-{kind}-{size}.png' for name, view in capture_views.items()
                    for kind in view.get('kinds', ('context', 'close')) for size in (320, 960)}
        if len(browser['captures']) != len(expected) or {im['file'] for im in browser['captures']} != expected:
            raise ValueError('Missing matched views')
        for capture in browser['captures']:
            capture.update(capture_metrics(out, capture))
        recorded = browser.pop('recording_frames')
        if recorded.keys() != recordings.keys():
            raise ValueError('Missing comparison recording')
        videos = {}
        for name, camera in recordings.items():
            description = (f'Matched full-body {camera} view. Includes the leading hold and final key.' if residual
                           else 'Exact GLBs at each frame. Both cameras follow the midpoint of the original proximal hip heads.')
            videos[name] = verify_recording(stage, out, name, recorded[name], [f['seconds'] for f in tracking],
                                            description)
        rows = {}
        motion_delta = []
        shading = []
        for label, (data, sampler) in assets.items():
            mesh = blender['cases'][label]
            web = browser['cases'][label]
            if (mesh['glb_sha256'] != cases[label]['sha256'] or web['sha256'] != cases[label]['sha256']
                    or web['topology_sha256'] != job['topology_sha256'] or [r['time'] for r in mesh['samples']] != times
                    or web['times'] != times):
                raise ValueError('Consumer identity, topology or sample schedule changed')
            rows[label] = []
            for i, t in enumerate(times):
                record = mesh['samples'][i]
                chromium = np.fromfile(stage / f'{label}-{i}-browser.bin', dtype='<f8').reshape(-1, 3)
                native_xyz = np.fromfile(stage / f'{label}-{i}-native.bin', dtype='<f8').reshape(-1, 3)
                raw = posed_vertices(data, sampler.world(t))
                web_raw, id_raw = maximum_distance(chromium, raw)
                web_native, id_native = maximum_distance(chromium, native_xyz)
                rows[label].append(dict(**record, raw_vs_browser_m=web_raw, worst_browser_vertex=id_raw,
                                        native_vs_browser_m=web_native, worst_native_browser_vertex=id_native))
                if changed.any():
                    rows[label][-1]['changed_vertices_max_m'] = {
                        key: maximum_distance(a[changed], b[changed])[0] for key, a, b in (
                            ('raw_vs_native', raw, native_xyz), ('raw_vs_browser', raw, chromium),
                            ('native_vs_browser', native_xyz, chromium))}
                if label == 'candidate':
                    world = clip.world(t)
                    baseline = posed_vertices(control, world)
                    observed = np.linalg.norm(raw-baseline, axis=1)
                    motion_delta.append(dict(time=t, max_surface_delta_m=float(observed.max()),
                                             worst_vertex=int(observed.argmax()),
                                             vertices_moved_over_1mm=int((observed > .001).sum()),
                                             max_outside_changed_rows_m=float(observed[~changed].max(initial=0.))))
                    if len(incident):
                        before, valid_before = shading_angles(control, world, incident, baseline)
                        after, valid_after = shading_angles(data, sampler.world(t), incident, raw)
                        valid = valid_before & valid_after
                        if not valid.any():
                            raise ValueError('All incident normals degenerate')
                        incoming = valid & (before <= 90) & (after > 90)
                        incoming_ids = np.flatnonzero(incoming)
                        worst = int(incoming_ids[after[incoming_ids].argmax()]) if len(incoming_ids) else None
                        shading.append(dict(time=t, valid_faces=int(valid.sum()), incident_faces=len(incident),
                                            control_opposed=int((valid & (before > 90)).sum()),
                                            candidate_opposed=int((valid & (after > 90)).sum()),
                                            incoming_opposed=len(incoming_ids), worst_incoming_face=None if worst is None else int(incident[worst]),
                                            control_p95_deg=float(np.percentile(before[valid], 95)),
                                            candidate_p95_deg=float(np.percentile(after[valid], 95))))
        for name, view in views.items():
            panels = {label: posed_vertices(data, sampler.world(view['seconds']))
                      for label, (data, sampler) in assets.items()}
            view['sections'] = figure(out, name, view, control, panels, titles=titles,
                                      parts=('Face', 'Face') if residual else ('Trunk', 'Thigh'))
            if name.startswith('right-lateral-'):
                view['contours'] = lateral_contours(view, control['tri'], panels)
        if any(sha(paths[label]) != case['sha256'] for label, case in cases.items()):
            raise ValueError('Input changed during verification')
        if any(sha(ROOT / name) != digest for name, digest in revisions.items()):
            raise ValueError('Consumer code changed during verification')
        maxima = {label: {key: max(row[key] for row in batch) for key in
                          ('raw_vs_native_m', 'joints_m', 'raw_vs_browser_m', 'native_vs_browser_m')}
                  for label, batch in rows.items()}
        passed = all(value < LIMIT for case in maxima.values() for value in case.values())
        report = dict(status='PASS' if passed else 'FAIL', identity_control=identity_control, limit_m=LIMIT,
                      cases=cases, consumer_code_sha256=revisions, vertices_per_pose=job['vertices'], triangles=len(control['tri']),
                      changed_skin_vertices=int(changed.sum()), control_to_candidate=motion_delta,
                      shading=dict(samples=shading, scope='Faces incident to any changed skin influence. '
                          'Largest angle between a material corner normal under the Three.js skin shader and '
                          'the posed triangle normal. Opposed means greater than 90 degrees. Descriptive only.'),
                      topology_sha256=job['topology_sha256'], maxima=maxima, samples=rows, views=views,
                      blender=blender['blender'], blender_build=blender['blender_build'],
                      browser=browser, python=sys.version, numpy=np.__version__, human_approved=False,
                      native_rest_error_m={k:v['rest_error_m'] for k,v in blender['cases'].items()},
                      scope='Index-matched positions on the entire mesh at sampled times. Native and Chromium '
                            'read the exact input GLBs. Witness cross-sections use the pinned control plane. '
                            'Human appearance and movement review are pending.')
        if residual:
            report['recordings'] = videos
        else:
            report['recording'] = videos['pelvis-loop']
        if rejected:
            report['geometry_disposition'] = 'REJECTED'
        if study == 'abdominal-boundary':
            bottom = views['right-knee-bottom']['seconds']
            panels = {label: posed_vertices(d, c.world(bottom)) for label, (d,c) in assets.items()}
            report['abdominal_edges'] = dict(seconds=bottom, **edge_projection(out, control, panels, SHORT_EDGES, titles))
        dump(out / 'consumer-comparison.json', report)
        print(json.dumps(dict(status=report['status'], maxima=maxima, out=str(out)), indent=2))
        return passed


if __name__ == '__main__':
    if '--python-exit-code' in sys.argv and '--' in sys.argv:
        stage = Path(sys.argv[sys.argv.index('--') + 1])
        native(json.loads((stage / 'job.json').read_bytes()), stage)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('candidate', type=Path)
        parser.add_argument('new_evidence_folder', type=Path)
        parser.add_argument('--identity-control', action='store_true')
        parser.add_argument('--rejected', action='store_true', help='Label a rejected candidate on every comparison')
        focus = parser.add_mutually_exclusive_group()
        for study in ('knee', 'abdominal-boundary', 'posterior-support'):
            focus.add_argument('--'+study, action='store_const', const=study, default='pelvis', dest='study',
                               help=f'Use the pinned control and views for the {study} study')
        args = parser.parse_args()
        raise SystemExit(0 if verify(args.candidate.resolve(), args.new_evidence_folder.resolve(),
                                     args.identity_control, args.study, args.rejected) else 2)
