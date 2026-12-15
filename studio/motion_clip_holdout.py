"""Cross-check a frozen MPFB field on an unregistered, unloaded motion.

Use the checked CC0 assets solely as skin stress tests. No stance
solver, wrist fitting, exercise profile, registration, or approval here.
"""

import argparse
from hashlib import sha256

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import fingerprint
from carry_geometry import expected_pose
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from heatsy_gltf import load, save
from locomotion import point, write_tracks
from motion_clip_build import SUBDIVISIONS
from motion_clip_rig import (ATHLETE_SHA, BODY_NOTICE, CanonicalRig, EXPORT_NOTICE, SEGMENTS,
                             bind_body, yup)
from motion_clip_shoulder import CONTROLS, FIT_SHA, checked_shoulder, control, replace_skin, shoulder_skin
from motion_clip_strain import SHARED_SHA, fixed_tracks, scan, shared_pairs, trace
from motion_clip_surface import SURFACE_SHA, checked_surface, surface_skin
from motion_clips import (ADDON, BASIC, FPS, LIBRARY_PATH, NOTICE, ROOT, checked_assets, directory, encoded,
                          normalize, open_pack, structure, write)
from squat_portable import json_record, require


CONTROLS_ONLY = {
    'crawl': (ADDON, 11, 'Crawl'),
    'jog': (BASIC, 30, 'Jog'),
    'sprint': (BASIC, 66, 'Sprint'),
    'meditate': (ADDON, 47, 'Meditate'),
    'walk': (BASIC, 80, 'Walk'),
}


def source(key='crawl'):
    require(key in CONTROLS_ONLY, 'Expected an explicit skin stress control')
    bundle, index, name = CONTROLS_ONLY[key]
    ref = bundle.path.relative_to(ROOT / 'motions').as_posix() + '#' + name
    asset = checked_assets(LIBRARY_PATH.read_bytes())[ref]
    doc, blob, pack = open_pack(bundle)
    action = doc['animations'][index]
    require(asset['id'] == 'motion/cc0/' + key and action['name'] == asset['clip'] == name,
            'Wrong held-out action')
    info = structure(doc, blob, action)
    data = normalize(bundle, name, doc, blob, info)
    dense = normalize(bundle, name, doc, blob, info, FPS * SUBDIVISIONS)
    require(data['frames'] == dense['frames'][::SUBDIVISIONS], 'Changed source key')
    receipt = dict(**pack, **info, asset=asset['id'], index=index, clip=name,
                   animation_sha256=sha256(encoded(action)).hexdigest(), generation_state='research-only',
                   movement_approved=False, public_ready=False)
    return data, dense, receipt, Clip(doc, blob, asset['clip']), body(doc, blob)


def bake(rig, dense, clip, skin):
    """Direct common solve only. Preserve scaled minimum height without inferring support."""
    bind = Clip(dict(clip.gltf, animations=[]), clip.blob).world(0.)
    scale = point(rig.bind.world, rig.bind.root)[1] / point(bind, clip.by_name['pelvis'])[1]
    origin = point(rig.bind.world, rig.bind.root).copy()
    origin[1] = dense['pelvis_origin_m'][2] * scale
    tracks, times = {}, []
    for sample in dense['frames']:
        time = sample['time_s']
        clearance = posed_vertices(skin, clip.world(time))[:, 1].min()
        changes, _ = rig.apply(sample, origin, scale, scale * clearance)
        for node, local in changes.items():
            q = Rotation.from_matrix(local[:3, :3]).as_quat()
            keys = tracks.setdefault((node, 'rotation'), [])
            keys.append(-q if keys and np.dot(q, keys[-1]) < 0 else q)
        root = rig.bind.root
        tracks.setdefault((root, 'translation'), []).append(changes[root][:3, 3].copy())
        times.append(time)
    return np.array(times, dtype='<f4'), tracks


def transfer(doc, blob, skin, record, surface=None):
    """Transfer only the audited rows onto an otherwise original MPFB skin."""
    _, frozen = control(directory('final-proof') / 'jumping-jack')
    revised = shoulder_skin(frozen, record)
    rows = record['vertices']
    if surface is not None:
        revised = surface_skin(revised, surface)
        rows = np.union1d(rows, surface['vertices'])
    attrs = dict(skin['attributes'])
    for name in ('JOINTS_0', 'WEIGHTS_0'):
        original = attrs[name]
        require(np.array_equal(original[rows], frozen['attributes'][name][rows]), 'Different control bind')
        index = doc['meshes'][0]['primitives'][0]['attributes'][name]
        view = doc['bufferViews'][doc['accessors'][index]['bufferView']]
        start = view['byteOffset']
        end = start + view['byteLength']
        require(blob[start:end] == original.tobytes(), 'Changed MPFB storage')
        values = original.copy()
        values[rows] = revised['attributes'][name][rows]
        attrs[name] = values
        blob[start:end] = values.tobytes()
    return dict(skin, attributes=attrs)


def witnesses(isolation):
    """Read only the original persistent IDs. Neither trial strain nor poses feed the fit."""
    sets = []
    for key, digest in CONTROLS.items():
        with (directory(isolation) / (key + '.json')).open('rb') as stream:
            raw = stream.read(2**20)
        require(len(raw) < 2**20, 'Oversize edge report')
        report = json_record(raw)
        require(report['control_sha256'] == digest, 'Different shoulder control')
        sets.append(set(map(tuple, report['persistent_before'])))
    return shared_pairs(sets)


def holdout(run, fit, isolation=None, *, key='crawl', surface_fit=None, elbow_fit=None):
    if elbow_fit is not None:
        from motion_clip_elbow import ELBOW_SHA, checked_elbow, elbow_skin
        require(surface_fit is not None and key != 'crawl', 'Expected a non-calibration surface control')
        elbow = checked_elbow(directory(elbow_fit) / 'elbow-fit.json')
    record = checked_shoulder(directory(fit) / 'shoulder-fit.json')
    surface = checked_surface(directory(surface_fit) / 'surface-fit.json') if surface_fit is not None else None
    pairs = witnesses(isolation) if isolation is not None else None
    data, dense, receipt, src, src_skin = source(key)
    folder = directory(run) / (key + '-control')
    folder.mkdir(parents=True)
    write(folder / 'motion.json', data)
    write(folder / 'bake.json', dense)
    write(folder / 'source.json', receipt)
    doc, blob = bind_body()
    rig = CanonicalRig(doc, blob)
    clock, tracks = bake(rig, dense, src, src_skin)
    write_tracks(doc, blob, clock, tracks, folder.name)
    doc['asset']['copyright'] = EXPORT_NOTICE
    header = dict(variation=folder.name, source_clip=receipt['clip'], source_sha256=data['source_sha256'],
                  motion_sha256=sha(folder / 'motion.json'), source_receipt_sha256=sha(folder / 'source.json'),
                  athlete_sha256=ATHLETE_SHA, generation_state='research-only', movement_approved=False,
                  public_ready=False, contacts='unqualified', motion_license=receipt['license'])
    doc['asset']['extras'] = dict(diagnostic=header)
    baseline, output = folder / 'control.glb', folder / 'diagnostic.glb'
    unfitted = baseline if elbow_fit is None else folder / 'unfitted.glb'
    save(unfitted, doc, blob)
    expected = transfer(doc, blob, rig.skin, record, surface)
    header.update(shoulder_fit_sha256=FIT_SHA, control_sha256=sha(unfitted))
    if surface is not None:
        header.update(surface_fit_sha256=SURFACE_SHA, used_for_calibration=key == 'crawl')
    control_skin = rig.skin
    if elbow_fit is not None:
        # Compare to the identical shoulder/surface transfer. Only the elbow
        # weights change in this pair. Keep the original direct solve as well.
        save(baseline, doc, blob)
        control_skin = expected
        expected = elbow_skin(control_skin, elbow, transfer=True)
        replace_skin(doc, blob, control_skin, expected)
        header.update(elbow_fit_sha256=ELBOW_SHA, control_sha256=sha(baseline))
    save(output, doc, blob)
    original, revised = (Clip(*load(p)) for p in (baseline, output))
    fixed_tracks(original, revised)
    skin = body(original.gltf, original.blob)
    edited = body(revised.gltf, revised.blob)
    preservation(skin, control_skin)
    preservation(edited, expected)
    errors = []
    for frame in dense['frames']:
        world = revised.world(frame['time_s'])
        errors.extend(np.linalg.norm(rig.direction(world, k) - yup(frame['dirs'][k]) /
                                     np.linalg.norm(yup(frame['dirs'][k]))) for k in SEGMENTS)
    require(max(errors) < 1e-5, 'Direct held-out retarget changed direction')
    last = (len(dense['frames']) - 1) * 2
    rate = dense['fps'] * 2
    grid = [i / rate for i in range(last + 1)]
    probes = sorted({round(last * i / 8) for i in range(9)})
    extras = [(i + .5) / rate for i in probes[:-1]]
    samples = []
    for i, time in enumerate(sorted([grid[i] for i in probes] + extras)):
        world = revised.world(time)
        samples.append(expected_pose(folder, 'sample', i, time, posed_vertices(edited, world),
                                     revised, world, [], None))
    write(folder / 'parity-samples.json', dict(glb=output.name, sha256=sha(output), variation=folder.name,
                                               duration_s=revised.duration, fps=FPS, samples=samples,
                                               contact_views={}))
    times = sorted(grid + extras)
    report, operators = scan(original, skin, edited, times, src, src_skin)
    report.update(schema='fms-skin-holdout/1', engineering='BLOCKED', public_ready=False, contacts='unqualified',
                  movement_approved=False, control_sha256=sha(baseline), candidate_sha256=sha(output),
                  signed_off=False, wrist_fit=False, shoulder_fit_sha256=FIT_SHA, channels=len(tracks),
                  joints=len(skin['joints']), source=receipt, direction_error=float(max(errors)),
                  notices=[fingerprint(p) for p in (BODY_NOTICE, NOTICE, ROOT / 'LICENSE')])
    if surface is not None:
        report.update(surface_fit_sha256=SURFACE_SHA, used_for_calibration=key == 'crawl')
    if elbow_fit is not None:
        report.update(elbow_fit_sha256=ELBOW_SHA, unfitted_sha256=sha(unfitted),
                      comparison='surface-to-elbow', used_for_elbow_calibration=False)
    if pairs is not None:
        before, after = [trace(original, s, operators, pairs, times) for s in (skin, edited)]
        path = folder / 'edges.json'
        write(path, dict(pairs_sha256=SHARED_SHA, control_sha256=report['control_sha256'],
                         candidate_sha256=report['candidate_sha256'], times_s=times,
                         before=before, after=after, public_ready=False))
        report['shared'] = dict(evidence=fingerprint(path, folder), pairs_sha256=SHARED_SHA,
                                failures_before=sum(e['failed'] for e in before['edges']),
                                failures_after=sum(e['failed'] for e in after['edges']))
    write(folder / 'study.json', report)
    print(output, report['candidate_sha256'], report['ever_before'], report['ever_after'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('fit')
    parser.add_argument('--control', choices=CONTROLS_ONLY, default='crawl')
    parser.add_argument('--surface-fit', help='Recheck Crawl calibration or test a held-out source')
    parser.add_argument('--elbow-fit', help='Compare frozen elbow weights with their surface control')
    parser.add_argument('--isolation', help='Compare the original 50 edges from motion_clip_strain')
    args = parser.parse_args()
    holdout(args.run, args.fit, args.isolation, key=args.control, surface_fit=args.surface_fit,
            elbow_fit=args.elbow_fit)
    raise SystemExit(2)
