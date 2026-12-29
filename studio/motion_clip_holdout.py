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
from motion_clip_shapes import Playback, append_shapes, verify_derivative
from motion_clip_strain import SHARED_SHA, scan, shared_pairs, trace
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
    'swim': (BASIC, 67, 'Swim_Fwd'),
    'idle': (BASIC, 68, 'Swim_Idle'),
    'victory': (ADDON, 65, 'Victory'),
    'land': (BASIC, 32, 'Jump_Land'),
    'takeoff': (BASIC, 33, 'Jump_Start'),
}

# Unregistered action from the checked pack inventory. Never synthesize an
# asset ID, exercise recipe or support policy from an animation title.
PACK_ONLY = {
    'takeoff': ('94e8767b0247a257aca607347f4c8be7d146b4c9acbef5b2bc9ff92886955624',
                'abc4fa0bde65a9caa31499ad1a928ff1e220da1db4fd8cf39639c4b7b9c8b16e'),
    'land': ('5a8c6272e0666b6c6bd4fe176e55754032074dc1a0f231c450244c2750f05ca1',
             'faffb26024981c097dc42a19326e6cd540da78d7cba10d083ae103963957c01d'),
    'swim': ('af41dd8feca428d2b4e6b994a213d98d9ff69d9eae4383f85902b607c237e6ad',
             '7798528001f3e87dbc4f246aacf4d56907e39a36dde3e505ac3806224d340900'),
    'idle': ('d660070fddeaa9182de4198062c15a42beca239e6fe8ad599ae8766e60921e87',
             'bf64bfb1528a1499ba1bf8ae99fe7f669d0ba3c0d0b5e7980f935a34fb8d7213'),
    'victory': ('1e32347f4c6fabc4bf4e2dd7fb231b0b080fd697695794bc3b34d84631f81ca8',
                '6d45211a3e3fc107f00b7ccec011ded555f41035ee4d1357bf96862da64c19fc'),
}


def source(key='crawl'):
    require(key in CONTROLS_ONLY, 'Expected an explicit skin stress control')
    bundle, index, name = CONTROLS_ONLY[key]
    ref = bundle.path.relative_to(ROOT / 'motions').as_posix() + '#' + name
    asset = checked_assets(LIBRARY_PATH.read_bytes()).get(ref)
    doc, blob, pack = open_pack(bundle)
    action = doc['animations'][index]
    animation_sha = sha256(encoded(action)).hexdigest()
    require(action['name'] == name, 'Wrong held-out action')
    if key in PACK_ONLY:
        require(asset is None and animation_sha == PACK_ONLY[key][0], 'Wrong pack-only control')
    else:
        require(asset and asset['id'] == 'motion/cc0/' + key and asset['clip'] == name, 'Wrong held-out asset')
    info = structure(doc, blob, action)
    data = normalize(bundle, name, doc, blob, info)
    dense = normalize(bundle, name, doc, blob, info, FPS * SUBDIVISIONS)
    require(data['frames'] == dense['frames'][::SUBDIVISIONS], 'Changed source key')
    if key in PACK_ONLY:
        require(sha256(encoded(data) + b'\n').hexdigest() == PACK_ONLY[key][1], 'Changed pack-only motion')
    receipt = dict(**pack, **info, asset=asset['id'] if asset else None, index=index, clip=name,
                   animation_sha256=animation_sha, generation_state='research-only',
                   movement_approved=False, public_ready=False)
    return data, dense, receipt, Clip(doc, blob, name), body(doc, blob)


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


def direct_control(folder, data, dense, receipt, src, src_skin):
    """Build the unmodified MPFB control shared by skin and contact studies."""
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
    return doc, blob, rig, tracks


def holdout(run, fit, isolation=None, *, key='crawl', surface_fit=None, elbow_fit=None):
    elbow = None
    if elbow_fit is not None:
        from motion_clip_elbow import checked_elbow, elbow_digest, elbow_skin
        require(surface_fit is not None and key != 'crawl', 'Expected a non-calibration surface control')
        elbow = checked_elbow(directory(elbow_fit) / 'elbow-fit.json')
        elbow_sha = elbow_digest(elbow)
    record = checked_shoulder(directory(fit) / 'shoulder-fit.json')
    surface = checked_surface(directory(surface_fit) / 'surface-fit.json') if surface_fit is not None else None
    pairs = witnesses(isolation) if isolation is not None else None
    data, dense, receipt, src, src_skin = source(key)
    folder = directory(run) / (key + '-control')
    doc, blob, rig, tracks = direct_control(folder, data, dense, receipt, src, src_skin)
    header = doc['asset']['extras']['diagnostic']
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
        # skin changes in this pair. Keep the original direct solve as well.
        save(baseline, doc, blob)
        calibrated = folder.name in elbow['intervals']
        if calibrated:
            require(key == 'sprint' and sha(baseline) == elbow['sprint_sha256'], 'Changed elbow calibration action')
            header.update(used_for_calibration=True, used_for_surface_calibration=False,
                          used_for_elbow_calibration=True)
        control_skin = expected
        expected = elbow_skin(control_skin, elbow, transfer=True)
        replace_skin(doc, blob, control_skin, expected)
        if 'offsets_m' in elbow:
            header.update(corrective=append_shapes(doc, blob, expected, elbow, align=True))
        header.update(elbow_fit_sha256=elbow_sha, control_sha256=sha(baseline))
    save(output, doc, blob)
    original, revised = (Clip(*load(p)) for p in (baseline, output))
    verify_derivative(original, revised, elbow, transfer=True)
    skin = body(original.gltf, original.blob)
    edited = body(revised.gltf, revised.blob)
    preservation(skin, control_skin)
    preservation(edited, expected)
    playback = Playback(revised, edited, elbow)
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
        samples.append(expected_pose(folder, 'sample', i, time, playback.posed(world, time),
                                     revised, world, [], None))
    write(folder / 'parity-samples.json', dict(glb=output.name, sha256=sha(output), variation=folder.name,
                                               duration_s=revised.duration, fps=FPS, samples=samples,
                                               contact_views={}))
    times = sorted(grid + extras)
    report, operators = scan(original, skin, edited, times, src, src_skin, playback=playback)
    if playback.values is not None:
        report.update(corrective=header['corrective'], total_channels=len(tracks) + 1)
    report.update(schema='fms-skin-holdout/1', engineering='BLOCKED', public_ready=False, contacts='unqualified',
                  movement_approved=False, control_sha256=sha(baseline), candidate_sha256=sha(output),
                  signed_off=False, wrist_fit=False, shoulder_fit_sha256=FIT_SHA, channels=len(tracks),
                  joints=len(skin['joints']), source=receipt, direction_error=float(max(errors)),
                  notices=[fingerprint(p) for p in (BODY_NOTICE, NOTICE, ROOT / 'LICENSE')])
    if surface is not None:
        report.update(surface_fit_sha256=SURFACE_SHA, used_for_calibration=key == 'crawl')
    if elbow_fit is not None:
        if calibrated:
            report.update(used_for_calibration=True, used_for_surface_calibration=False)
        report.update(elbow_fit_sha256=elbow_sha, unfitted_sha256=sha(unfitted),
                      comparison='surface-to-elbow', used_for_elbow_calibration=calibrated)
    if pairs is not None:
        playback.require_fixed(np.unique(pairs))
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
