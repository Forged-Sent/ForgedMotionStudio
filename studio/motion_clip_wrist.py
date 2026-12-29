"""Shared, private MPFB wrist correction. No support solve or exercise dispatch.

Use the original CC0 take and the exact MPFB parent for each study. Fit
once on the two exercise rigs. Walk is an unfitted-wrist stress control.
Every output remains unapproved, including a successful replay (exit 2).
"""

import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body, masks, preservation, sha
from hand_lab_export import add
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load, save
from motion_clip_corrective import operators_at, region
from motion_clip_crease import unit
from motion_clip_driver import interpolate
from motion_clip_flank import solve_patch, surface_domain, transport
from motion_clip_flank_review import UNAPPROVED, posed_normals, refine
from motion_clip_leg_review import PINS, read_fit
from motion_clip_rig import ATHLETE_SHA, bind_body
from motion_clip_sampler import morph_track
from motion_clip_strain import norm
from motion_clips import ADDON, BASIC, FPS, directory, encoded, open_pack, pinned_glb, write
from squat_portable import fields, require


# The ankle study already includes the flank, elbow and lower-body fields.
# Pushup uses the single-play four-support solve, including the opening hold.
PARENTS = {
    'jumping-jack': 'bc128fe93c3ef36e8f0fe9bba40507358fb3bc40f738d301d595d0c4d1e6754f',
    'push-up': 'c9c079e04bfb8cdbabb3f118fb9e6f25316c6435b5cd09947a43328e323d2364',
    'walk-control': PINS['walk-control'],
}
TAKES = {'jumping-jack': (ADDON, 40), 'push-up': (ADDON, 50), 'walk-control': (BASIC, 80)}
TRAINING = {key: PARENTS[key] for key in ('jumping-jack', 'push-up')}
NAMES = ['Wrist' + mode + side for side in 'LR' for mode in ('Extend', 'Flex', 'OffAxis')]
FIT_SHA = '53f5e21f3e03ea2709da414e9ac6405b96b5beddb916a6f7618ada055f5e073b'
EXPORTS = {
    'jumping-jack': '7657623e1ad0888fd0c42aef8d6386043ee392c8556163b2329c7cc1df7ab808',
    'push-up': '73fe4f8aab700213f811168ad3e7d2a59e5d27d87370bfea24f113384a9de4de',
    'walk-control': '58d6953fc7edcae64a9ad48490b7ff67c807c29a023f4171a57fc89469cc26a5',
}


def source_receipt(key):
    pack, index = TAKES[key]
    source, _, rights = open_pack(pack)
    action = source['animations'][index]
    return action['name'], dict(**rights, index=index, animation_sha256=sha256(encoded(action)).hexdigest())


def parent(key, run):
    name, receipt = source_receipt(key)
    folder = directory(run) / key
    g, b, _ = pinned_glb(folder / 'diagnostic.glb', PARENTS[key])
    fields(g['asset']['extras']['diagnostic'], variation=key, source_sha256=TAKES[key][0].sha256,
           source_clip=name, movement_approved=False, public_ready=False)
    skin, bind = body(g, b), body(*bind_body())
    require(skin['names'] == bind['names'] and skin['joints'] == bind['joints']
            and np.array_equal(skin['ibm'], bind['ibm']) and np.array_equal(skin['tri'], bind['tri'])
            and np.array_equal(skin['attributes']['POSITION'], bind['attributes']['POSITION']),
            'Changed MPFB bind geometry')
    return Clip(g, b), skin, receipt


def drive(skin, operators, side):
    """Resolve the wrist turn about the transverse axis of the bind palm.

    For two equally weighted rotations the squared loss of length in
    their rotation plane is sin²(theta/2). Split that contraction by the
    squared axial components, separating extension from flexion. A common
    rigid turn cancels. There is no time, action or handed pose lookup.
    """
    indices = [skin['names'].index(n + '.' + side) for n in
               ('lowerarm02', 'wrist', 'finger2-1', 'finger5-1', 'finger3-1')]
    _, wrist, index, little, middle = np.linalg.inv(skin['ibm'][indices].astype(float))[:, :3, 3]
    axis = unit(middle - wrist)
    normal = unit(np.cross(axis, index - little))
    across = np.cross(normal, axis) * {'L': 1., 'R': -1.}[side]
    arm, hand = indices[:2]
    relative = np.linalg.solve(operators[:, arm, :3, :3], operators[:, hand, :3, :3])
    # The vector part of a unit quaternion already has length sin(theta/2).
    xyz = Rotation.from_matrix(relative).as_quat(canonical=True)[:, :3]
    bend = xyz @ across
    return np.column_stack((np.maximum(bend, 0.)**2, np.minimum(bend, 0.)**2,
                            (xyz @ normal)**2 + (xyz @ axis)**2))


def domain(skin, side):
    weld, elbow = region(skin)
    active = masks(skin, side)['wrist_boundary']
    require(not np.any(active & elbow), 'Wrist and elbow domains overlap')
    return surface_domain(skin, weld, active)


def fit(jump, push):
    operators = []
    for key, run in zip(TRAINING, (jump, push), strict=True):
        clip, skin, _ = parent(key, run)
        if operators:
            preservation(skin, prior)
        prior = skin
        times = np.arange(round(clip.duration * FPS) + 1) / FPS
        operators.append(operators_at(clip, skin, times))
    ops = np.concatenate(operators)
    blocks = []
    for side in 'LR':
        patch = domain(skin, side)
        rows, free = patch[:2]
        center, linear = transport(skin, rows, ops)
        weights = drive(skin, ops, side)
        # A face can be inverted before fitting. Transport both bind
        # tangents with one common operator instead of copying that fold.
        z = solve_patch('wrist' + side, patch, center, linear, weights, bind_linear=linear)
        offsets = (z[free] * .001).astype('<f4')
        normals = posed_normals(skin, patch, ops, weights, offsets.astype(float))
        blocks.append(dict(side=side, rows=rows[free].tolist(), offsets_m=offsets.tolist(),
                           normals=normals.tolist()))
    return dict(schema='fms-wrist-field/1', athlete_sha256=ATHLETE_SHA, calibration=TRAINING,
                poses=len(ops), fields=blocks, **UNAPPROVED)


def targets(skin, record):
    """Expand only the calibrated rows, including every coincident UV copy."""
    fields(record, schema='fms-wrist-field/1', calibration=TRAINING, athlete_sha256=ATHLETE_SHA,
           **UNAPPROVED)
    weld, elbow = region(skin)
    for side, block in zip('LR', record['fields'], strict=True):
        rows = np.asarray(block['rows'])
        require(block['side'] == side and rows.ndim == 1 and rows.dtype.kind in 'iu'
                and len(rows) and rows.min() >= 0 and rows.max() < len(weld)
                and np.array_equal(rows, np.unique(rows))
                and np.array_equal(weld[rows], rows) and not elbow[rows].any(),
                'Invalid welded wrist patch')
        arrays = {}
        for role, name in [('POSITION', 'offsets_m'), ('NORMAL', 'normals')]:
            values = np.asarray(block[name], dtype='<f4')
            require(values.shape == (len(rows), 3, 3) and np.isfinite(values).all(), 'Invalid wrist vector')
            expanded = np.zeros((len(weld), 3, 3), '<f4')
            expanded[rows] = values
            arrays[role] = expanded[weld]
        for i in range(3):
            yield {role: a[:, i] for role, a in arrays.items()}


def extend(clip, skin, record, key):
    """Append sparse fields to a copy, leaving all parent buffers intact."""
    original, prior, _ = morph_track(clip)
    original = np.asarray(original, dtype='<f4')
    vectors = list(targets(skin, record))
    active = np.logical_or.reduce([v['POSITION'].any(axis=1) for v in vectors])
    incident = np.unique(skin['tri'][active[skin['tri']].any(axis=1)])
    doc, blob = deepcopy(clip.gltf), bytearray(clip.blob)
    mesh, = doc['meshes']
    primitive, = mesh['primitives']
    require(all(not accessor(doc, blob, t['POSITION'])[incident].any() for t in primitive['targets']),
            'Existing field moves the wrist patch')
    bounds = np.array([norm(v['POSITION'].astype(float)).max() for v in vectors])

    def evaluate(times):
        ops = operators_at(clip, skin, times)
        return np.column_stack([drive(skin, ops, side) for side in 'LR'])

    times, weights = refine(original, evaluate, bounds)
    old = interpolate(original, prior, times).astype('<f4')
    require(np.array_equal(old[np.searchsorted(times, original)], prior)
            and (weights >= 0).all() and (weights <= 1).all(), 'Changed parent key or invalid wrist driver')
    animation, = doc['animations']
    channel, = [c for c in animation['channels'] if c['target']['path'] == 'weights']
    sampler = animation['samplers'][channel['sampler']]
    if not np.array_equal(times, original):
        sampler['input'] = add(doc, blob, times, 'SCALAR')
    sampler['output'] = add(doc, blob, np.column_stack((old, weights)).ravel(), 'SCALAR')
    for vector in vectors:
        primitive['targets'].append({k: sparse(doc, blob, v) for k, v in vector.items()})
    mesh['weights'].extend([0.] * len(NAMES))
    mesh['extras']['targetNames'].extend(NAMES)
    doc['buffers'][0]['byteLength'] = len(blob)
    meta = doc['asset']['extras']['diagnostic']
    for name in ('retarget_sha256', 'parent_sha256', 'refined_driver_sha256', 'corrective'):
        if name in meta:
            meta['prior_' + name] = meta.pop(name)
    meta.update(generation_state='research-only', **identity(key))
    return doc, blob, dict(keys=len(times), original_keys=len(original), affected_rows=int(active.sum()),
                           targets=NAMES, peak_weights=weights.max(axis=0).tolist())


def identity(key):
    return dict(variation=key, parent_sha256=PARENTS[key], wrist_fit_sha256=FIT_SHA,
                held_out=key not in TRAINING, contacts='unqualified', **UNAPPROVED)


def export(run, key, parent_run, field):
    folder = directory(run) / key
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh wrist directory')
    clip, skin, source = parent(key, parent_run)
    record = read_fit(directory(field) / 'wrist-fit.json', FIT_SHA)
    doc, blob, study = extend(clip, skin, record, key)
    folder.mkdir(parents=True)
    path = folder / 'diagnostic.glb'
    save(path, doc, blob)
    require(sha(path) == EXPORTS[key], 'Unregistered wrist export')
    g, b = load(path)
    require(g == doc and b == blob and b.startswith(clip.blob)
            and Clip(g, b).tracks == clip.tracks, 'Changed wrist export or bone keys')
    preservation(body(g, b), skin)
    receipt = dict(schema='fms-wrist-study/1', glb_sha256=sha(path), rig_joints=len(skin['joints']),
                   source=source, **identity(key), **study)
    write(folder / 'study.json', receipt)
    print(key, receipt, flush=True)


def folds(points, faces, pairs):
    """Dihedral angle in degrees on welded triangles, including UV seams."""
    a, b, c = points[:, faces].transpose(2, 0, 1, 3)
    directions = unit(np.cross(b - a, c - a))
    left, right = pairs.T
    cosine = np.sum(directions[:, left] * directions[:, right], axis=-1)
    return np.degrees(np.arccos(np.clip(cosine, -1., 1.)))


def browser(run, key, study, verify_only=False):
    """Replay the real viewer or recheck its existing buffers and stills in place."""
    from motion_clip_dense import check_browser, error, mapped, plan, summary
    from motion_clip_review import read
    from motion_clip_sampled import check_study, indexed_reference

    folder, source = directory(run) / key, directory(study) / key
    require(folder.resolve() == folder and source.resolve() == source and
            (folder.is_dir() if verify_only else not folder.exists()), 'Unexpected wrist capture folder')
    path, receipt = source / 'diagnostic.glb', source / 'study.json'
    model = pinned_glb(path, EXPORTS[key])[:2]
    clip = Clip(*model)
    meta = clip.gltf['asset']['extras']['diagnostic']
    record = read(receipt)
    check_study(record, meta, key, EXPORTS[key])
    name, rights = source_receipt(key)
    fields(record, source=rights)
    fields(meta, source_sha256=TAKES[key][0].sha256, source_clip=name)
    fields(read(source / 'diagnostic.glb.gltf.json'), glb_sha256=EXPORTS[key], status='PASS')

    # Keep both sides of the off-grid miss and the earlier wrist comparison frame.
    fold = {'push-up': 179/192, 'jumping-jack': 2971/3072, 'walk-control': 1/6}[key]
    views = dict(start=0., extreme=.125 if key == 'walk-control' else .75, fold=fold, finish=clip.duration)
    t = float(np.float32(23/24))
    times = sorted(set(views.values()) | {.125, 1/6, .25, .5, .75, 176/192, 742/768, 2971/3072,
                                         1.21875, t - .000099/24, t, t + .000099/24})
    section = plan(model, times, 163)
    job = dict(schema='fms-wrist-parity/1', variation=key, review=study, fps=FPS, sha256=EXPORTS[key],
               study_sha256=sha(receipt), wrist_fit_sha256=FIT_SHA, parent_sha256=PARENTS[key],
               motion_sha256=meta['motion_sha256'], source_sha256=meta['source_sha256'],
               views=views, mpfb=section)
    inputs = folder / 'dense-input.json'
    pin = sha256(encoded(job) + b'\n').hexdigest()
    if not verify_only:
        folder.mkdir(parents=True)
        write(inputs, job)
        subprocess.run(['node', str(Path(__file__).with_name('motion_clip_dense.mjs')), str(folder), pin],
                       check=True, timeout=180)
    require(sha(inputs) == pin and sha(path) == EXPORTS[key] and sha(receipt) == job['study_sha256'],
            'Changed browser inputs')
    report = read(folder / 'dense-browser.json')
    check_browser(report, job, pin, lanes=('mpfb',))
    require(all(sha(folder / row['path']) == row['sha256'] for row in report['screenshots']),
            'Changed wrist capture')
    poses, _ = mapped(folder / 'mpfb.f32', section, report['mpfb']['measurements'][0]['sha256'])
    names, n = section['joints'], section['vertices']
    reference = indexed_reference(clip, names, morph_track(clip))
    result = summary([error(pose, reference(t), n, names, t) for pose, t in zip(poses, times, strict=True)])
    if not verify_only:
        write(folder / 'comparison.json', dict(mpfb=result, **identity(key)))
    print(key, result['status'], result['peak_skin'], result['peak_joint'], flush=True)
    require(result['failures'] == 0, 'Browser wrist parity failed')


def planted_patches(areas, triangles, fixed, samples):
    """Trace the original material faces after all wrist morphs and skinning.

    Each sample contains the concatenated patches in areas order. A moving
    crease outside the planted rows must never replace a supporting vertex.
    """
    from carry_geometry import FLOOR_BAND_M
    from motion_clip_contacts import footprint
    from motion_clips import CONTACTS

    require(set(areas) == set(fixed) == set(CONTACTS['palm-toe-support']),
            'Expected the original two palms and two toes')
    offsets, stats = {}, {}
    start = 0
    for name, ids in areas.items():
        faces = triangles[np.isin(triangles, fixed[name]).all(axis=1)]
        require(len(faces) and (np.diff(ids) > 0).all() and np.isin(fixed[name], ids).all(),
                'Missing original material faces')
        end = start + len(ids)
        offsets[name] = slice(start, end), np.searchsorted(ids, faces)
        stats[name] = dict(rows=len(fixed[name]), faces=len(faces),
                           faces_sha256=sha256(encoded(faces.tolist())).hexdigest(),
                           max_gap_m=0., max_drift_m=0., min_projected_m2=float('inf'))
        start = end
    count = 0
    anchors = {}
    for tick, xyz in enumerate(samples):
        require(xyz.shape == (start, 3) and np.isfinite(xyz).all(), 'Invalid planted skin')
        count += 1
        for name, (section, faces) in offsets.items():
            local = xyz[section]
            active = abs(local[:, 1]) <= FLOOR_BAND_M
            require(np.array_equal(areas[name][active], fixed[name]),
                    f'Changed original support vertices on {name} at tick {tick}')
            xz = local[active][:, [0, 2]]
            if tick == 0:
                anchors[name] = xz.copy()
            row = stats[name]
            shape = footprint(local, faces)
            require(shape['triangles'] == row['faces'], f'Lost projected face on {name} at tick {tick}')
            row['min_projected_m2'] = min(row['min_projected_m2'], shape['projected_m2'])
            row['max_gap_m'] = max(row['max_gap_m'], float(abs(local[:, 1].min())))
            row['max_drift_m'] = max(row['max_drift_m'], float(norm(xz - anchors[name]).max()))
    require(count >= 2, 'Incomplete planted motion')
    # Preserve the tighter four-patch regression limits as well as the floor band.
    require(all(r['max_gap_m'] <= .000102 and r['max_drift_m'] <= .000080 for r in stats.values()),
            'Planted material moved beyond the four-support control')
    return dict(samples=count, patches=stats)


def planted_audit(clip, skin, parent_run, key):
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_geometry import SLIP_SUBSTEPS, patches
    from motion_clip_review import read
    from motion_clip_sampled import surface_reader

    meta = clip.gltf['asset']['extras']['diagnostic']
    path = directory(parent_run) / key / 'retarget.json'
    require(sha(path) == meta['prior_retarget_sha256'], 'Changed stationary control')
    fit = read(path)['solve']['planted_fit']
    fields(fit, source_path=True, playback='single-play', transitions=[], movement_approved=False)
    areas = patches(skin, 'palm-toe-support', False)
    surface = surface_reader(clip, morph_track(clip), np.concatenate(list(areas.values())))
    rate = 2 * FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    samples = (surface(tick / rate) for tick in range(round(clip.duration * rate) + 1))
    return dict(rate_hz=rate, retarget_sha256=meta['prior_retarget_sha256'],
                **planted_patches(areas, skin['tri'], fit['support_vertices'], samples))


def audit(run, key, parent_run, study):
    """Read back the sparse correction, including the fixed one-ring boundary."""
    from motion_clip_crease import adjacent
    from motion_clip_flank_audit import compare, incident, probes

    folder = directory(run) / key
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh wrist audit directory')
    before, skin, _ = parent(key, parent_run)
    g, b, _ = pinned_glb(directory(study) / key / 'diagnostic.glb', EXPORTS[key])
    after = Clip(g, b)
    preservation(body(g, b), skin)
    old_times, prior, names = morph_track(before)
    clock, packed, modes = morph_track(after)
    require(b.startswith(before.blob) and before.tracks == after.tracks and modes == names + NAMES
            and clock == old_times and np.array_equal(packed[:, :len(names)], prior),
            'Changed parent keys or fields')
    shapes = g['meshes'][0]['primitives'][0]['targets']
    field = np.array([accessor(g, b, target['POSITION']) for target in shapes[-len(NAMES):]], float)
    active = field.any(axis=(0, 2))
    prepared = incident(active)
    rows, _, _, faces, _ = prepared
    require(all(not accessor(g, b, target['POSITION'])[rows].any() for target in shapes[:-len(NAMES)]),
            'Parent field moves wrist')
    weld, _ = region(skin)
    pairs = adjacent(weld[rows[faces]])
    times = probes(np.asarray(clock))
    stats = {label: dict(edges=0, collapses=0, over_90=0, peak_deg=0.) for label in ('before', 'after')}
    peak_error = 0.
    added = 0
    for start in range(0, len(times), 32):
        t = times[start:start+32]
        ops = operators_at(after, skin, t)
        center, linear = transport(skin, rows, ops)
        original = center * .001
        actual = interpolate(clock, packed[:, -len(NAMES):], t)
        continuous = np.column_stack([drive(skin, ops, side) for side in 'LR'])

        def offset(values):
            delta = np.einsum('ti,inj->tnj', values, field[:, rows])
            return np.einsum('tnij,tnj->tni', linear, delta)

        shift = offset(actual)
        peak_error = max(peak_error, float(norm(shift - offset(continuous)).max()))
        revised = original + shift
        for x, y in zip(original, revised, strict=True):
            row, _, _ = compare(x, y, prepared)
            added += row['new_edges'] + row['new_faces']
            for label, stat in stats.items():
                stat['edges'] += row[label]['edges']
                stat['collapses'] += row[label]['faces']
        for points, stat in zip((original, revised), stats.values(), strict=True):
            angles = folds(points, faces, pairs)
            stat['over_90'] += int((angles > 90.).sum())
            stat['peak_deg'] = max(stat['peak_deg'], float(angles.max()))
    result = dict(schema='fms-wrist-audit/1', glb_sha256=EXPORTS[key], samples=len(times),
                  incident_faces=len(faces), adjacent_pairs=len(pairs), new_strain_events=added,
                  peak_driver_error_m=peak_error, **stats, **identity(key))
    if g['asset']['extras']['diagnostic'].get('constraint') == 'stationary-palm-toe':
        result['stationary_support'] = planted_audit(after, skin, parent_run, key)
    folder.mkdir(parents=True)
    write(folder / 'audit.json', result)
    print(key, result, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    train = sub.add_parser('calibrate')
    train.add_argument('run')
    train.add_argument('--jump', required=True)
    train.add_argument('--push', required=True)
    for name, option in (('export', '--field'), ('audit', '--study'), ('browser', '--study')):
        command = sub.add_parser(name)
        command.add_argument('run')
        command.add_argument('key', choices=PARENTS)
        if name == 'browser':
            command.add_argument('--verify-only', action='store_true')
        else:
            command.add_argument('--parent', dest='parent_run', required=True)
        command.add_argument(option, required=True)
    options = vars(parser.parse_args())
    action = options.pop('action')
    if action == 'calibrate':
        dest = directory(options.pop('run'))
        require(dest.resolve() == dest and not dest.exists(), 'Expected fresh wrist fit directory')
        fit_record = fit(**options)
        require(sha256(encoded(fit_record) + b'\n').hexdigest() == FIT_SHA, 'Unregistered wrist field')
        dest.mkdir(parents=True)
        write(dest / 'wrist-fit.json', fit_record)
        print('Wrist fit', FIT_SHA, flush=True)
    else:
        {'export': export, 'audit': audit, 'browser': browser}[action](**options)
    raise SystemExit(2)
