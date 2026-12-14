"""Checked local Mesh2Motion intake. Clip identities never dispatch Studio builds."""

import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

from animation_recipe import ROOT, fingerprint
from exercise_research import indexed
from heatsy_gltf import accessor, load

sys.path.insert(0, str(ROOT / 'pipeline'))
import motion
from asset_library import Library, LIBRARY_PATH
from qa_glb import Clip

BASE = ROOT / 'motions/cc0/mesh2motion'
NOTICE = BASE / 'LICENSE-CC0.md'
NOTICE_SHA = '52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f'
CATALOG = ROOT / 'reference-library/data/exercise-variations.json'
OUTPUT = ROOT / 'outputs/motion-clips'
FPS = 24  # Measured source clock. The add-on's first key is at 1/24, not zero.
LICENSE = 'CC0-1.0'


@dataclass(frozen=True)
class Pack:
    path: Path
    sha256: str
    rig_sha256: str
    count: int


ADDON = Pack(BASE / 'human-addon-animations.glb',
             'a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95',
             '73d4bbb7ed60006ff1964442c95d07c43569bcc77e29b038d129dc91cb91db3b', 75)
BASIC = Pack(BASE / 'human-base-animations.glb',
             '406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c',
             'cacff563172d05a15d2e1c0debccade774b161cb8c7193871105bde4dae815cc', 87)


@dataclass(frozen=True)
class Profile:
    asset: str
    pack: Pack
    clip: str
    family: str
    contact: str
    grip: str
    forearm_twist_share: float = 0.


# Exact authored candidates only. Library.motion_for_ref resolves the asset.
PROFILES = {
    'jumping-jack': Profile('motion/cc0/jumping-jacks', ADDON, 'Jumping Jacks',
                            'jump', 'stance-flight', 'no-hand-load', .5),
    'push-up': Profile('motion/cc0/pushup', ADDON, 'Pushup',
                       'push', 'palm-toe-support', 'palm-support'),
}
CONTACTS = {
    'stance-flight': ('sole.L', 'sole.R'),
    'palm-toe-support': ('palm.L', 'palm.R', 'toe.L', 'toe.R'),
}


def encoded(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(',', ':')).encode()


def write(path, value):
    with path.open('xb') as stream:
        stream.write(encoded(value) + b'\n')


def directory(run):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', run) or len(run) > 60:
        raise ValueError('Expected a simple motion run ID')
    return OUTPUT / run


def pinned(path, expected):
    record = fingerprint(path)
    if record['sha256'] != expected:
        raise ValueError(f'Unexpected source or rights bytes: {path.name}')
    return dict(record, bytes=path.stat().st_size)


def rig_hash(g, b):
    """Bind name, side, hierarchy, local rest TRS, joint order and inverse binds."""
    skin, = g['skins']
    names = [n['name'] for n in g['nodes']]
    required = {joint for pair in motion.M2M_SEG.values() for joint in pair} | {'pelvis'}
    if len(set(names)) != len(names) or not required <= {names[i] for i in skin['joints']}:
        raise ValueError('Missing or ambiguous source skeleton')
    if any('matrix' in n for n in g['nodes']):
        raise ValueError('Matrix nodes unsupported by the TRS sampler')
    ibm = accessor(g, b, skin['inverseBindMatrices'])
    if not np.isfinite(ibm).all():
        raise ValueError('Nonfinite inverse bind matrices')
    return sha256(encoded([g['nodes'], skin['joints'], ibm.tolist()])).hexdigest()


def open_pack(pack):
    notice = pinned(NOTICE, NOTICE_SHA)
    file = pinned(pack.path, pack.sha256)
    g, b = load(pack.path)
    names = [a['name'] for a in g['animations']]
    if not all(names) or len(names) != pack.count or len(set(names)) != pack.count:
        raise ValueError('Missing or duplicate animation identity')
    if rig_hash(g, b) != pack.rig_sha256:
        raise ValueError('Incompatible source skeleton')
    return g, b, dict(source=file, license=LICENSE, notice=notice, rig='ue-mannequin',
                      rig_sha256=pack.rig_sha256, joints=len(g['skins'][0]['joints']),
                      generator=g['asset']['generator'])


def structure(g, b, animation):
    """Validate before Clip builds its last-wins dictionary of targets."""
    seen = set()
    counts, clocks, interpolation = Counter(), set(), Counter()
    for channel in animation['channels']:
        target = channel['target']
        node, path = target['node'], target['path']
        if (node, path) in seen:
            raise ValueError('Duplicate channel target')
        seen.add((node, path))
        if type(node) is not int or not 0 <= node < len(g['nodes']) or path not in ('translation', 'rotation', 'scale'):
            raise ValueError('Unsupported animation target')
        sampler = animation['samplers'][channel['sampler']]
        mode = sampler.get('interpolation', 'LINEAR')
        if mode not in ('LINEAR', 'STEP'):
            raise ValueError('Unsupported interpolation')
        times = accessor(g, b, sampler['input'])
        values = accessor(g, b, sampler['output'])
        if (times.dtype != np.float32 or times.shape[1] != 1 or len(times) < 1 or
                not np.isfinite(times).all() or times[0, 0] < 0 or
                np.any(np.diff(times[:, 0]) <= 0) or
                np.max(abs(times[:, 0] * FPS - np.rint(times[:, 0] * FPS))) > 1e-4):
            raise ValueError('Bad source key times')
        if (values.dtype != np.float32 or values.shape != (len(times), 4 if path == 'rotation' else 3)
                or not np.isfinite(values).all()):
            raise ValueError('Invalid channel values')
        if path == 'rotation' and np.max(abs(np.linalg.norm(values, axis=1) - 1)) > 1e-5:
            raise ValueError('Invalid source quaternion')
        if path == 'scale' and np.max(abs(values - 1)) > 1e-5:
            raise ValueError('Non-rigid source scale')
        counts[path] += 1
        interpolation[mode] += 1
        clocks.add((float(times[0, 0]), float(times[-1, 0]), len(times)))
    if any((joint, path) not in seen for joint in g['skins'][0]['joints']
           for path in ('translation', 'rotation', 'scale')):
        raise ValueError('Incomplete joint channels')
    duration = max(t[1] for t in clocks)
    if duration <= 0:
        raise ValueError('Empty animation')
    return dict(targets=len(seen), paths=dict(counts), interpolation=dict(interpolation),
                clocks=sorted(clocks), duration_s=duration, fps=FPS)


def validate_frames(data, duration, fps=FPS):
    frames = data['frames']
    if (data['format'] != motion.FORMAT or data['skeleton'] != motion.SKELETON or data['fps'] != fps or
            len(frames) != round(duration * fps) + 1 or data['license'] != LICENSE):
        raise ValueError('Invalid canonical contract or clock')
    for i, frame in enumerate(frames):
        if (frame['time_s'] != i / fps or not math.isfinite(frame['hip_height']) or
                np.shape(frame['root']) != (3,) or not np.isfinite(frame['root']).all() or
                (not i and any(frame['root']))):
            raise ValueError('Invalid normalized clock or root')
        if any(set(frame[name]) != set(motion.DIR_BONES) for name in ('dirs', 'twists')):
            raise ValueError('Missing or unexpected canonical bone')
        pelvis = np.array([frame['pelvis'][key] for key in ('left', 'up', 'forward')])
        axes = np.array([list(frame[key][b] for b in motion.DIR_BONES) for key in ('dirs', 'twists')])
        if (axes.shape != (2, 16, 3) or not np.isfinite(axes).all() or
                np.max(abs(np.linalg.norm(axes, axis=2) - 1)) > 2e-5 or
                np.max(abs(np.sum(axes[0] * axes[1], axis=1))) > 5e-4 or
                pelvis.shape != (3, 3) or not np.isfinite(pelvis).all() or
                np.linalg.det(pelvis) < .9999 or np.max(abs(pelvis @ pelvis.T - np.eye(3))) > 3e-5):
            raise ValueError('Invalid canonical direction, roll or pelvis handedness')


def check_pose(frame, positions, origin, yaw):
    """Check named endpoints, including sides, without assuming symmetry."""
    if not np.allclose(frame['root'], yaw @ (positions['pelvis'] - origin), rtol=0, atol=1e-7):
        raise ValueError('Normalized root differs from the source pelvis')
    for bone, (start, end) in motion.M2M_SEG.items():
        if '.' in bone and not all(key.endswith('_' + bone[-1].lower()) for key in (start, end)):
            raise ValueError('Source side differs from the canonical bone')
        direction = yaw @ (positions[end] - positions[start])
        length = np.linalg.norm(direction)
        if not length > 1e-7 or not np.allclose(frame['dirs'][bone], direction / length, rtol=0, atol=1e-5):
            raise ValueError('Source direction mismatch for ' + bone)


def normalize(pack, name, g, b, channel_info, fps=FPS):
    """Keep from_m2m's orientation convention. Restore actual world travel.

    The legacy in-place adapter subtracts a different foot height on every
    frame. Keep that measurement separately so a jump cannot lose its flight.
    """
    clip = Clip(g, b, animation=name)
    data = motion.from_m2m(pack.path, name, fps=fps)
    data.update(source_sha256=pack.sha256, notice_sha256=NOTICE_SHA, rig_sha256=pack.rig_sha256,
                root_policy='world pelvis displacement from frame zero', public_ready=False)
    names = {'pelvis'} | {joint for pair in motion.M2M_SEG.values() for joint in pair}
    for i, frame in enumerate(data['frames']):
        t = i / fps
        w = clip.world(t)
        if not np.isfinite(list(w.values())).all():
            raise ValueError('Nonfinite source world matrices')
        positions = {j: np.asarray(motion.yup_to_blender(motion.qa_glb.m_pos(w[clip.by_name[j]]))) for j in names}
        pelvis = positions['pelvis']
        if i == 0:
            origin = pelvis
            forward = np.cross(positions['thigh_l'] - positions['thigh_r'], positions['spine_03'] - pelvis)
            yaw = np.array(motion._yaw_to_face_minus_y(forward))
            data['source_to_canonical_yaw'] = yaw.tolist()
            data['pelvis_origin_m'] = origin.tolist()
        frame.update(time_s=t, hip_above_foot_joints_m=frame['hip_height'],
                     hip_height=float(pelvis[2]), root=(yaw @ (pelvis - origin)).tolist())
        check_pose(frame, positions, origin, yaw)
        # A composite spine or translated finger base can change the segment
        # without a matching rotation. Project as build_exercise.aim_bone does.
        for bone, roll in frame['twists'].items():
            axis = np.asarray(frame['dirs'][bone])
            projected = roll - axis * (axis @ roll) / (axis @ axis)
            if np.linalg.norm(projected) < 1e-4:
                raise ValueError('Degenerate source roll')
            frame['twists'][bone] = motion._r(motion._n(projected))
    validate_frames(data, channel_info['duration_s'], fps)
    return data


def references():
    return indexed(CATALOG.read_bytes())


def candidate(variation):
    if not isinstance(variation, str) or variation not in PROFILES:
        raise ValueError('No exact motion profile')
    p = PROFILES[variation]
    row = references()[variation]
    asset = Library().by_id(p.asset)
    if (asset.type != 'motion' or asset.license != LICENSE or asset['rig'] != 'ue-mannequin'
            or asset['file'] != p.pack.path.relative_to(ROOT / 'motions').as_posix()
            or asset['clip'] != p.clip or row['grip_id'] != p.grip or row['equipment']
            or row['review_status'] != 'unreviewed' or row.get('approval', 'unreviewed') != 'unreviewed'
            or not CONTACTS.get(p.contact)):
        raise ValueError('Incompatible asset, license, grip or contact profile')
    return dict(variation_id=variation, family=p.family, reference_family=row['family'],
                reference_sha256=sha256(encoded(row)).hexdigest(), asset=p.asset, clip=p.clip,
                asset_record_sha256=sha256(encoded(asset)).hexdigest(), asset_source=asset['source'],
                source_sha256=p.pack.sha256, notice_sha256=NOTICE_SHA, rig_sha256=p.pack.rig_sha256,
                contact=p.contact, required_surfaces=list(CONTACTS[p.contact]), generation_state='diagnostic',
                forearm_twist_share=p.forearm_twist_share,
                technique_match='unverified', movement_approved=False, public_ready=False)


def checked_profile(request):
    """Only the exact built-in request is valid. No caller-provided verdicts."""
    if not isinstance(request, dict) or encoded(request) != encoded(candidate(request.get('variation_id'))):
        raise ValueError('Profile differs from registered source, contacts or review state')
    return PROFILES[request['variation_id']]


def selected(request):
    profile = checked_profile(request)
    g, b, record = open_pack(profile.pack)
    anim, = [a for a in g['animations'] if a['name'] == profile.clip]
    info = structure(g, b, anim)
    data = normalize(profile.pack, profile.clip, g, b, info)
    pinned(profile.pack.path, profile.pack.sha256)
    return data, dict(schema='fms-source-clip/1', **record, **info, profile=request,
                      registry=fingerprint(LIBRARY_PATH), catalog=fingerprint(CATALOG))


def inventory(run):
    library = Library()
    if library.by_id('motion/cc0/pack-index').license != LICENSE:
        raise ValueError('Incompatible pack license')
    profiles = {p.asset: candidate(key) for key, p in PROFILES.items()}
    rows = references()
    report = dict(schema='fms-source-inventory/1', library=fingerprint(LIBRARY_PATH),
                  catalog=fingerprint(CATALOG), variations=sorted(rows),
                  families=sorted({row['family'] for row in rows.values()}),
                  canonical_bones=motion.DIR_BONES, packs=[], public_ready=False)
    folder = directory(run)
    folder.mkdir(parents=True)
    for pack in (ADDON, BASIC):
        g, b, entry = open_pack(pack)
        entry['clips'] = []
        for index, anim in enumerate(g['animations']):
            name = anim['name']
            ref = pack.path.relative_to(ROOT / 'motions').as_posix() + '#' + name
            asset = library.motion_for_ref(ref)
            profile = profiles.get(asset.id) if asset else None
            targets = {(ch['target']['node'], ch['target']['path']) for ch in anim['channels']}
            item = dict(index=index, clip=name, channels=len(anim['channels']), reference=ref,
                        distinct_targets=len(targets), animation_sha256=sha256(encoded(anim)).hexdigest(),
                        asset=asset.id if asset else None, profile=profile, generation_state='research-only')
            try:
                info = structure(g, b, anim)
                item.update(info)
                data = normalize(pack, name, g, b, info)
                item.update(status='PASS', normalized_sha256=sha256(encoded(data) + b'\n').hexdigest(),
                            frames=len(data['frames']))
                if profile:
                    item['generation_state'] = profile['generation_state']
                    write(folder / (profile['variation_id'] + '.json'), data)
            except ValueError as error:
                item.update(status='BLOCKED', reason=str(error))
            entry['clips'].append(item)
        pinned(pack.path, pack.sha256)
        report['packs'].append(entry)
    report['tools'] = [fingerprint(Path(path)) for path in
                       (__file__, motion.__file__, motion.qa_glb.__file__, ROOT / 'studio/heatsy_gltf.py')]
    write(folder / 'inventory.json', report)
    failures = [(c['clip'], c['reason']) for p in report['packs'] for c in p['clips'] if c['status'] != 'PASS']
    print(folder, len(rows), 'references;', sum(len(p['clips']) for p in report['packs']), 'clips;', failures)
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(2 if inventory(parser.parse_args().run) else 0)
