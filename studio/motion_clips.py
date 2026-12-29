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
from tempfile import TemporaryDirectory

import numpy as np

from animation_recipe import ROOT, fingerprint
from exercise_research import BUILDER, STATUS_FIELDS, indexed, research_snapshot
from heatsy_gltf import accessor
from squat_portable import fields, json_record, require

sys.path.insert(0, str(ROOT / 'pipeline'))
import motion
from asset_library import LIBRARY_PATH
from qa_glb import Clip

BASE = ROOT / 'motions/cc0/mesh2motion'
NOTICE = BASE / 'LICENSE-CC0.md'
NOTICE_SHA = '52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f'
CATALOG = ROOT / 'reference-library/data/exercise-variations.json'
OUTPUT = ROOT / 'outputs/motion-clips'
FPS = 24  # Measured source clock. The add-on's first key is at 1/24, not zero.
LICENSE = 'CC0-1.0'
PACK_INDEX_SHA = '872be3b2421f1cdb3c577ad681b3e84b682de6abd6a6c98c5b71a891cbdd95a0'
# The pack digest cannot catch an edit to the importer's endpoint table.
MAPPING_SHA = '01f6a77f874a699226d2989703827ed7e4ab11438f678c9750460d9617986cff'
ROOT_POLICY = 'world pelvis displacement from frame zero'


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
    asset_sha256: str
    reference_sha256: str
    forearm_twist_share: float = 0.
    constraint: str | None = None
    toe_extension_limit_deg: float = 36.
    free_finger_rays: bool = False


# Pin only the reviewed asset rows, so an unrelated library addition is harmless.
PROFILES = {
    'jumping-jack': Profile('motion/cc0/jumping-jacks', ADDON, 'Jumping Jacks',
                            'jump', 'stance-flight', 'no-hand-load',
                            '1014e2477ec2a612af9ce810d4441337017b01d8539f168a0a8e73ab515cd0fd',
                            '3992c3822c81752f9f564d2b399ebe8760d35159375bdb200181f81f63d4515e',
                            forearm_twist_share=.75, constraint='rolling-sole',
                            free_finger_rays=True),
    'push-up': Profile('motion/cc0/pushup', ADDON, 'Pushup',
                       'push', 'palm-toe-support', 'palm-support',
                       'bf16a4ba372209a33156525df060217efd7df84b14aa4e2e2b28f636037a5e12',
                       '026cc6f0a4d166f9c813bf706cd7ae764e0da29acd163c0c1daa248e909f7e0c',
                       constraint='stationary-palm-toe'),
}
# Existing library rows without a diagnostic profile still make rights claims.
# Pin just their records. Never derive exercise capabilities from these IDs.
RESEARCH_ASSET_HASHES = {
    'motion/cc0/crawl': '7036703030f399edb544df60a216cec8e7973f41a6a71246fc868ea882545689',
    'motion/cc0/meditate': '00a1694baa48197b2afb4b9aa80b11c79a4703e5d4697b23f6b501259b645a1d',
    'motion/cc0/jog': '5ac0c110e31d811b869f8cecec9491de19bf28b321f0c0389ab680f72e39de58',
    'motion/cc0/sprint': '81288a143b3a66876818f5b8cdc256d9ef7e88861cdd48e09833b6afe6cf19bc',
    'motion/cc0/walk': '79f5635c46dc31cea7bbe774df93a1c564b5dbad1112c6cbbd57884730a31d3e',
}
# Editorial family, motion family, grip and solver must agree on every entry path.
POLICIES = {
    'stance-flight': ('jumping-jack', 'jump', 'no-hand-load', 'rolling-sole'),
    'palm-toe-support': ('push-up', 'push', 'palm-support', 'stationary-palm-toe'),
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


def pinned_glb(path, expected):
    """Decode the same immutable bytes that were hashed, also for read-only lookup.

    Both registered packs and the MPFB bind have exactly two chunks. The
    trusted whole-file digest fixes the headers and lengths before slicing.
    """
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Unexpected GLB bytes: {path.name}')
    end = 20 + int.from_bytes(raw[12:16], 'little')
    require(raw[:4] == b'glTF' and raw[16:20] == b'JSON' and raw[end+4:end+8] == b'BIN\0'
            and end + 8 + int.from_bytes(raw[end:end+4], 'little') == len(raw), 'Unexpected GLB layout')
    return json.loads(raw[20:end]), raw[end+8:], raw


def rig_hash(g, b):
    """Bind name, side, hierarchy, local rest TRS, joint order and inverse binds."""
    skin, = g['skins']
    names = [n['name'] for n in g['nodes']]
    required = {joint for pair in motion.M2M_SEG.values() for joint in pair} | {'pelvis'}
    joints = skin['joints']
    if (len(set(names)) != len(names) or len(set(joints)) != len(joints)
            or any(type(i) is not int or not 0 <= i < len(names) for i in joints)
            or not required <= {names[i] for i in joints}):
        raise ValueError('Missing or ambiguous source skeleton')
    if any('matrix' in n for n in g['nodes']):
        raise ValueError('Matrix nodes unsupported by the TRS sampler')
    ibm = accessor(g, b, skin['inverseBindMatrices'])
    if ibm.shape != (len(joints), 16) or not np.isfinite(ibm).all():
        raise ValueError('Nonfinite inverse bind matrices')
    return sha256(encoded([g['nodes'], skin['joints'], ibm.tolist()])).hexdigest()


def open_pack(pack):
    if pack not in (ADDON, BASIC) or sha256(encoded(motion.M2M_SEG)).hexdigest() != MAPPING_SHA:
        raise ValueError('Unregistered source pack or canonical joint mapping')
    try:
        notice = pinned(NOTICE, NOTICE_SHA)
    except OSError as error:
        raise ValueError(f'Source rights notice unreadable: {NOTICE.name}') from error
    except ValueError as error:
        raise ValueError(f'Source rights notice invalid: {error}') from error
    try:
        g, b, raw = pinned_glb(pack.path, pack.sha256)
    except OSError as error:
        raise ValueError(f'Motion source pack unreadable: {pack.path.name}') from error
    except ValueError as error:
        raise ValueError(f'Motion source pack invalid: {error}') from error
    file = dict(path=pack.path.relative_to(ROOT).as_posix(), sha256=pack.sha256, bytes=len(raw))
    names = [a['name'] for a in g['animations']]
    if not all(names) or len(names) != pack.count or len(set(names)) != pack.count:
        raise ValueError('Missing or duplicate animation identity')
    if rig_hash(g, b) != pack.rig_sha256:
        raise ValueError('Incompatible source skeleton')
    return g, b, dict(source=file, license=LICENSE, notice=notice, rig='ue-mannequin',
                      rig_sha256=pack.rig_sha256, mapping_sha256=MAPPING_SHA, joints=len(g['skins'][0]['joints']),
                      generator=g['asset']['generator'])


def checked_index(records, index):
    if type(index) is not int or not 0 <= index < len(records):
        raise ValueError('Invalid animation index')
    return records[index]


def channel_array(g, b, index):
    """Only accept the dense accessor layout understood by both decoders."""
    a = checked_index(g['accessors'], index)
    if 'sparse' in a or a.get('normalized') or a['componentType'] != 5126:
        raise ValueError('Unsupported source accessor')
    v = checked_index(g['bufferViews'], a.get('bufferView'))
    width = {'SCALAR': 4, 'VEC3': 12, 'VEC4': 16}.get(a['type'])
    start, offset, count = v.get('byteOffset', 0), a.get('byteOffset', 0), a['count']
    stride = v.get('byteStride', width)
    if (not width or v.get('buffer', 0) != 0 or type(count) is not int or count < 1 or
            any(type(n) is not int or n < 0 or n % 4 for n in (start, offset, stride)) or
            stride < width or offset + stride * (count - 1) + width > v['byteLength'] or
            start + v['byteLength'] > len(b)):
        raise ValueError('Source accessor exceeds its buffer view')
    return accessor(g, b, index)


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
        sampler = checked_index(animation['samplers'], channel['sampler'])
        mode = sampler.get('interpolation', 'LINEAR')
        if mode not in ('LINEAR', 'STEP'):
            raise ValueError('Unsupported interpolation')
        times = channel_array(g, b, sampler['input'])
        values = channel_array(g, b, sampler['output'])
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


def check_header(data, pack, name, fps, *, normalized):
    """The adapter may supply motion only. Reject additional verdicts at either boundary."""
    header = dict(format=motion.FORMAT, skeleton=motion.SKELETON, license=LICENSE, fps=fps,
                  clip=name, source=f'Mesh2Motion {pack.path.name}#{name}',
                  tool='pipeline/motion.py from_m2m', axial_rotation='from the source rig')
    keys = {'frames'}
    if normalized:
        header.update(source_sha256=pack.sha256, rig_sha256=pack.rig_sha256, notice_sha256=NOTICE_SHA,
                      public_ready=False, root_policy=ROOT_POLICY)
        keys.update(('pelvis_origin_m', 'source_to_canonical_yaw'))
    require(type(fps) is int and fps > 0 and set(data) == keys | header.keys()
            and isinstance(data['frames'], list), 'Unexpected canonical metadata or clock')
    fields(data, **header)


def check_frame_shape(frame, *, normalized):
    keys = {'hip_height', 'root', 'pelvis', 'dirs', 'twists'}
    if normalized:
        keys.update(('time_s', 'hip_above_foot_joints_m'))
    require(set(frame) == keys and set(frame['pelvis']) == {'left', 'forward', 'up'}
            and all(set(frame[k]) == set(motion.DIR_BONES) for k in ('dirs', 'twists')),
            'Missing or unexpected canonical bone or field')
    vectors = [frame['root'], *frame['pelvis'].values(), *frame['dirs'].values(), *frame['twists'].values()]
    require(all(isinstance(v, list) and len(v) == 3 and all(type(x) in (float, int) and math.isfinite(x)
                                                          for x in v) for v in vectors),
            'Expected finite three-component canonical vectors')


def validate_frames(data, duration, fps=FPS):
    """Rebind an incoming canonical document to its real action, including rolls and root."""
    pack = next((p for p in (BASIC, ADDON) if p.sha256 == data.get('source_sha256')), None)
    require(pack is not None, 'Unknown normalized source')
    name = data.get('clip')
    _check_frames(data, duration, fps, pack, name)
    g, b, _ = open_pack(pack)
    actions = [a for a in g['animations'] if a['name'] == name]
    require(len(actions) == 1, 'Unknown action in the selected pack')
    info = structure(g, b, actions[0])
    require(abs(info['duration_s'] - duration) < 1e-6, 'Unexpected source duration')
    expected = normalize(pack, name, g, b, info, fps)
    require(encoded(expected) == encoded(data), 'Canonical motion differs from the selected source')


def _check_frames(data, duration, fps, pack, name):
    check_header(data, pack, name, fps, normalized=True)
    frames = data['frames']
    origin = np.asarray(data['pelvis_origin_m'])
    yaw = np.asarray(data['source_to_canonical_yaw'])
    if (not math.isfinite(duration) or duration <= 0 or
            origin.shape != (3,) or not np.isfinite(origin).all() or
            yaw.shape != (3, 3) or not np.isfinite(yaw).all() or np.linalg.det(yaw) < .999999 or
            np.max(abs(yaw @ yaw.T - np.eye(3))) > 1e-7 or not np.array_equal(yaw[2], [0., 0., 1.]) or
            len(frames) != round(duration * fps) + 1 or abs((len(frames) - 1) / fps - duration) > 1e-6):
        raise ValueError('Invalid canonical contract or clock')
    for i, frame in enumerate(frames):
        check_frame_shape(frame, normalized=True)
        if (type(frame['time_s']) not in (int, float) or frame['time_s'] != i / fps or
                type(frame['hip_height']) not in (int, float) or not math.isfinite(frame['hip_height']) or
                type(frame['hip_above_foot_joints_m']) not in (int, float) or
                not math.isfinite(frame['hip_above_foot_joints_m']) or
                np.shape(frame['root']) != (3,) or not np.isfinite(frame['root']).all() or
                (not i and any(frame['root'])) or
                abs(frame['hip_height'] - data['pelvis_origin_m'][2] - frame['root'][2]) > 1e-7):
            raise ValueError('Invalid normalized clock or root')
        pelvis = np.array([frame['pelvis'][key] for key in ('left', 'up', 'forward')])
        axes = np.array([list(frame[key][b] for b in motion.DIR_BONES) for key in ('dirs', 'twists')])
        if (axes.shape != (2, 16, 3) or not np.isfinite(axes).all() or
                np.max(abs(np.linalg.norm(axes, axis=2) - 1)) > 2e-5 or
                np.max(abs(np.sum(axes[0] * axes[1], axis=1))) > 5e-4 or
                pelvis.shape != (3, 3) or not np.isfinite(pelvis).all() or
                (not i and (abs(pelvis[2, 0]) > 1e-5 or pelvis[2, 1] > 0.)) or
                np.linalg.det(pelvis) < .9999 or np.max(abs(pelvis @ pelvis.T - np.eye(3))) > 3e-5):
            raise ValueError('Invalid canonical direction, roll or pelvis handedness')


def check_pose(frame, positions, origin, yaw):
    """Check named endpoints, including sides, without assuming symmetry."""
    if not np.allclose(frame['root'], yaw @ (positions['pelvis'] - origin), rtol=0, atol=1e-7):
        raise ValueError('Normalized root differs from the source pelvis')
    left = yaw @ (positions['thigh_l'] - positions['thigh_r'])
    forward = np.cross(left, yaw @ (positions['spine_03'] - positions['pelvis']))
    for key, axis in [('left', left), ('forward', forward), ('up', np.cross(forward, left))]:
        if np.linalg.norm(axis) <= 1e-7 or not np.allclose(
                frame['pelvis'][key], axis / np.linalg.norm(axis), rtol=0, atol=1e-5):
            raise ValueError('Pelvis basis differs from the source hips and spine')
    for bone, (start, end) in motion.M2M_SEG.items():
        if '.' in bone and not all(key.endswith('_' + bone[-1].lower()) for key in (start, end)):
            raise ValueError('Source side differs from the canonical bone')
        direction = yaw @ (positions[end] - positions[start])
        length = np.linalg.norm(direction)
        if not length > 1e-7 or not np.allclose(frame['dirs'][bone], direction / length, rtol=0, atol=1e-5):
            raise ValueError('Source direction mismatch for ' + bone)


def importer_copy(pack, g, b, scratch):
    """The legacy from_m2m accepts a pathname. Never let it reopen the mutable source."""
    require(pack in (ADDON, BASIC), 'Unregistered source pack')
    doc, blob, raw = pinned_glb(pack.path, pack.sha256)
    require(doc == g and blob == b, 'Decoded source differs from pinned bytes')
    path = Path(scratch) / pack.path.name
    with path.open('xb') as stream:
        stream.write(raw)
    return path


def normalize(pack, name, g, b, channel_info, fps=FPS, *, scratch_root=OUTPUT):
    actions = [a for a in g['animations'] if a['name'] == name]
    require(len(actions) == 1, 'Expected one named animation')
    fields(channel_info, **structure(g, b, actions[0]))
    pinned(NOTICE, NOTICE_SHA)
    scratch_root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch_root, prefix='import-') as scratch:
        path = importer_copy(pack, g, b, scratch)
        return _normalize(path, pack, name, g, b, channel_info, fps)


def _normalize(path, pack, name, g, b, channel_info, fps):
    """Keep from_m2m's orientation convention. Restore actual world travel.

    The legacy in-place adapter subtracts a different foot height on every
    frame. Keep that measurement separately so a jump cannot lose its flight.
    """
    clip = Clip(g, b, animation=name)
    if (type(fps) is not int or fps <= 0 or clip.duration != channel_info['duration_s']
            or sha256(encoded(motion.M2M_SEG)).hexdigest() != MAPPING_SHA):
        raise ValueError('Wrong canonical source or mapping')
    data = motion.from_m2m(path, name, fps=fps)
    check_header(data, pack, name, fps, normalized=False)
    data.update(source_sha256=pack.sha256, notice_sha256=NOTICE_SHA, rig_sha256=pack.rig_sha256,
                root_policy=ROOT_POLICY, public_ready=False)
    names = {'pelvis'} | {joint for pair in motion.M2M_SEG.values() for joint in pair}
    rest = Clip(dict(g, animations=[]), b).world(0.)
    axes = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    # Express each reference in its rest joint space before transport.
    rolls = {}
    for bone, (start, end) in motion.M2M_SEG.items():
        head, tail = (np.asarray(rest[clip.by_name[n]]) for n in (start, end))
        direction = axes @ (tail[:3, 3] - head[:3, 3])
        direction /= np.linalg.norm(direction)
        # Independent copy of build_exercise's ordered rest cues. Sharing
        # the adapter's twist_ref would certify a flipped roll on both rigs.
        for cue in ([0., -1., 0.], [0., 0., 1.], [1., 0., 0.]):
            side = cue - direction * (direction @ cue)
            if np.linalg.norm(side) > .3:
                rolls[bone] = (axes @ head[:3, :3]).T @ (side / np.linalg.norm(side))
                break
    for i, frame in enumerate(data['frames']):
        check_frame_shape(frame, normalized=False)
        t = i / fps
        w = clip.world(t)
        if not np.isfinite(list(w.values())).all():
            raise ValueError('Nonfinite source world matrices')
        positions = {j: axes @ np.asarray(w[clip.by_name[j]])[:3, 3] for j in names}
        pelvis = positions['pelvis']
        relative = float(pelvis[2] - min(positions[k][2] for k in ('foot_l', 'foot_r', 'ball_l', 'ball_r')))
        if i == 0:
            origin = pelvis
            initial_height = relative
            forward = np.cross(positions['thigh_l'] - positions['thigh_r'], positions['spine_03'] - pelvis)
            yaw = np.array(motion._yaw_to_face_minus_y(forward))
            require(np.allclose((yaw @ forward)[:2], [0., -np.linalg.norm(forward[:2])], rtol=0, atol=1e-10),
                    'Initial heading must face canonical -Y')
            data['source_to_canonical_yaw'] = yaw.tolist()
            data['pelvis_origin_m'] = origin.tolist()
        # Both values are rounded independently in motion.make_frame.
        fields(frame, hip_height=round(relative, 5), root=[0., 0., round(relative - initial_height, 5)])
        frame.update(time_s=t, hip_above_foot_joints_m=frame['hip_height'],
                     hip_height=float(pelvis[2]), root=(yaw @ (pelvis - origin)).tolist())
        check_pose(frame, positions, origin, yaw)
        # A composite spine or translated finger base can change the segment
        # without a matching rotation. Project as build_exercise.aim_bone does.
        for bone, roll in frame['twists'].items():
            start = motion.M2M_SEG[bone][0]
            ref = yaw @ axes @ np.asarray(w[clip.by_name[start]])[:3, :3] @ rolls[bone]
            if not np.allclose(roll, ref / np.linalg.norm(ref), rtol=0, atol=1e-5):
                raise ValueError('Source roll mismatch for ' + bone)
            axis = np.asarray(frame['dirs'][bone])
            projected = roll - axis * (axis @ roll) / (axis @ axis)
            if np.linalg.norm(projected) < 1e-4:
                raise ValueError('Degenerate source roll')
            frame['twists'][bone] = motion._r(motion._n(projected))
    _check_frames(data, channel_info['duration_s'], fps, pack, name)
    return data


def reference_inputs():
    raw = CATALOG.read_bytes()
    index, evidence = research_snapshot()
    fields(index, variations_sha256=sha256(raw).hexdigest())
    return indexed(raw), {rid: record['sha256'] for rid, record in evidence.items()}


def references():
    return reference_inputs()[0]


def checked_assets(raw):
    """Validate every local pack link before sampling, including legacy file#clip aliases."""
    registry = json_record(raw)
    fields(registry, format='opengym3d-asset-library/1')
    assets = registry['assets']
    require(len({a['id'] for a in assets}) == len(assets), 'Duplicate asset ID')
    index, = [a for a in assets if a['id'] == 'motion/cc0/pack-index']
    fields(index, type='reference', license=LICENSE, commercial_use=True)
    require(sha256(encoded(index)).hexdigest() == PACK_INDEX_SHA, 'Changed pack provenance')
    pins = {p.asset: p.asset_sha256 for p in PROFILES.values()}
    require(len(pins) == len(PROFILES), 'Repeated profile asset')
    pins.update(RESEARCH_ASSET_HASHES)
    paths = {pack.path.relative_to(ROOT / 'motions').as_posix() for pack in (ADDON, BASIC)}
    by_ref = {}
    for asset in assets:
        file = asset.get('file', '')
        if asset['id'] not in pins and (asset['type'] != 'motion' or file.partition('#')[0] not in paths):
            continue
        # Both spellings can match Library.motion_for_ref. No first-match wins.
        ref = file + '#' + asset['clip'] if asset.get('clip') else file
        require(ref not in by_ref, 'Missing or ambiguous motion asset')
        by_ref[ref] = asset
    require({a['id'] for a in by_ref.values()} == pins.keys(), 'Missing or unregistered pack asset')
    for asset in by_ref.values():
        fields(asset, type='motion', format='glb', rig='ue-mannequin', license=LICENSE, commercial_use=True)
        require(asset['file'] in paths and asset['clip'] and
                not (asset.keys() | index.keys()) & (STATUS_FIELDS | {'approval'}),
                'Invalid motion link or exercise status')
        require(isinstance(asset['source'], str) and asset['source'].strip(), 'Missing source provenance')
        require(sha256(encoded(asset)).hexdigest() == pins[asset['id']], 'Changed motion asset provenance')
    return by_ref


def checked_asset(raw, profile):
    path = profile.pack.path.relative_to(ROOT / 'motions').as_posix()
    asset = checked_assets(raw).get(path + '#' + profile.clip)
    require(asset is not None and asset['id'] == profile.asset and
            sha256(encoded(asset)).hexdigest() == profile.asset_sha256, 'Missing or ambiguous motion asset')
    return asset


def candidate(variation, *, registry=None):
    if not isinstance(variation, str) or variation not in PROFILES:
        raise ValueError('No exact motion profile')
    p = PROFILES[variation]
    policy = POLICIES.get(p.contact)
    surfaces = CONTACTS.get(p.contact)
    require(policy is not None and surfaces, f'Missing contact policy or required surfaces for {variation}')
    row = references()[variation]
    asset = checked_asset(LIBRARY_PATH.read_bytes() if registry is None else registry, p)
    require((row['family'], p.family, p.grip, p.constraint) == policy,
            'Unsupported reference family, motion family or support policy')
    # A kneeling and a toe-supported variation can share family and grip.
    require(row['id'] == variation and sha256(encoded(row)).hexdigest() == p.reference_sha256,
            'Exact reference variation differs from the motion profile')
    if (row['grip_id'] != p.grip or row['equipment'] or row.keys() & STATUS_FIELDS
            or row['review_status'] != 'unreviewed' or row.get('approval', 'unreviewed') != 'unreviewed'
            or not 0 <= p.forearm_twist_share <= 1 or not 0 <= p.toe_extension_limit_deg <= 36
            or (p.free_finger_rays and p.grip != 'no-hand-load')):
        raise ValueError('Incompatible asset, license, grip or contact profile')
    return dict(variation_id=variation, family=p.family, reference_family=row['family'],
                reference_sha256=p.reference_sha256, asset=p.asset, clip=p.clip,
                asset_record_sha256=p.asset_sha256, asset_source=asset['source'],
                source_sha256=p.pack.sha256, notice_sha256=NOTICE_SHA, rig_sha256=p.pack.rig_sha256,
                contact=p.contact, required_surfaces=list(surfaces), generation_state='diagnostic',
                forearm_twist_share=p.forearm_twist_share, constraint=p.constraint,
                toe_extension_limit_deg=p.toe_extension_limit_deg, free_finger_rays=p.free_finger_rays,
                technique_match='unverified', movement_approved=False, public_ready=False)


def checked_profile(request):
    """Only the exact built-in request is valid. No caller-provided verdicts."""
    if not isinstance(request, dict) or encoded(request) != encoded(candidate(request.get('variation_id'))):
        raise ValueError('Profile differs from registered source, contacts or review state')
    return PROFILES[request['variation_id']]


def selected(request, normalized=None, *, scratch_root=OUTPUT):
    registry, catalog = fingerprint(LIBRARY_PATH), fingerprint(CATALOG)
    profile = checked_profile(request)
    rows, evidence = reference_inputs()
    row = rows[request['variation_id']]
    fields(request, reference_sha256=sha256(encoded(row)).hexdigest())
    g, b, record = open_pack(profile.pack)
    (index, anim), = [(i, a) for i, a in enumerate(g['animations']) if a['name'] == profile.clip]
    info = structure(g, b, anim)
    if normalized is None:
        data = normalize(profile.pack, profile.clip, g, b, info, scratch_root=scratch_root)
    else:
        data = json_record(normalized)
        require(encoded(data) + b'\n' == normalized and data.get('clip') == profile.clip
                and data.get('source_sha256') == profile.pack.sha256, 'Wrong normalized clip bytes')
        validate_frames(data, info['duration_s'])
    pinned(profile.pack.path, profile.pack.sha256)
    pinned(NOTICE, NOTICE_SHA)
    pinned(LIBRARY_PATH, registry['sha256'])
    pinned(CATALOG, catalog['sha256'])
    require(reference_inputs()[1] == evidence, 'Reference evidence changed during sampling')
    return data, dict(schema='fms-source-clip/2', **record, **info, profile=request,
                      index=index, animation_sha256=sha256(encoded(anim)).hexdigest(),
                      registry=registry, catalog=catalog,
                      reference_evidence={rid: evidence[rid] for rid in row['reference_ids']})


def inventory(run):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT, prefix='inventory-') as scratch:
        return _inventory(run, scratch)


def inventory_header(registry, catalog):
    rows, evidence = reference_inputs()
    tools = [fingerprint(Path(path)) for path in
             (__file__, motion.__file__, motion.qa_glb.__file__, ROOT / 'studio/heatsy_gltf.py',
              ROOT / 'studio/exercise_research.py', BUILDER)]
    return dict(schema='fms-source-inventory/1', library=registry, catalog=catalog, variations=sorted(rows),
                families=sorted({row['family'] for row in rows.values()}), reference_evidence=evidence,
                pack_index_sha256=PACK_INDEX_SHA, canonical_bones=motion.DIR_BONES, tools=tools, public_ready=False)


def inventory_item(pack, index, anim, asset, profile):
    targets = {(ch['target']['node'], ch['target']['path']) for ch in anim['channels']}
    name = anim['name']
    ref = pack.path.relative_to(ROOT / 'motions').as_posix() + '#' + name
    item = dict(index=index, clip=name, channels=len(anim['channels']), reference=ref,
                distinct_targets=len(targets), animation_sha256=sha256(encoded(anim)).hexdigest(),
                asset=asset['id'] if asset else None, profile=profile, generation_state='research-only')
    if asset:
        item.update(asset_record_sha256=sha256(encoded(asset)).hexdigest(), asset_source=asset['source'])
    return item


def inventory_inputs(run, expected_sha256, assets):
    """Preflight a whole batch by asset ID. Never take filenames or permissions from the receipt."""
    require(assets and all(isinstance(a, str) for a in assets) and len(set(assets)) == len(assets),
            'Expected distinct diagnostic asset IDs')
    by_asset = {p.asset: key for key, p in PROFILES.items()}
    require(len(by_asset) == len(PROFILES) and set(assets) <= by_asset.keys(),
            'Missing or ambiguous diagnostic asset ID')
    folder = directory(run)
    require(folder.resolve() == folder, 'Unexpected inventory directory')
    with (folder / 'inventory.json').open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    require(len(raw) <= 1024 * 1024 and sha256(raw).hexdigest() == expected_sha256,
            'Inventory fingerprint differs')
    record = json_record(raw)
    packs = record.pop('packs')
    header = inventory_header(fingerprint(LIBRARY_PATH), fingerprint(CATALOG))
    require(encoded(record) == encoded(header) and len(packs) == 2, 'Stale inventory inputs or tools')
    # Authenticate both pack ledgers even for a one-member export. Replaying
    # 162 motion trajectories here would defeat selecting a single action.
    registry = LIBRARY_PATH.read_bytes()
    library = checked_assets(registry)
    profiles = {p.asset: candidate(key, registry=registry) for key, p in PROFILES.items()}
    sources = {}
    for spec, group in zip((ADDON, BASIC), packs, strict=True):
        g, b, expected = open_pack(spec)
        sources[spec] = g, b
        require(encoded({k: v for k, v in group.items() if k != 'clips'}) == encoded(expected)
                and len(group['clips']) == spec.count, 'Wrong inventory pack')
        for index, action in enumerate(g['animations']):
            ref = spec.path.relative_to(ROOT / 'motions').as_posix() + '#' + action['name']
            asset = library.pop(ref, None)
            profile = profiles.get(asset['id']) if asset else None
            identity = inventory_item(spec, index, action, asset, profile)
            item = group['clips'][index]
            if profile:
                identity['generation_state'] = profile['generation_state']
            fields(item, **identity)
            require(item['status'] in ('PASS', 'BLOCKED') and (not profile or item['status'] == 'PASS'),
                    'Invalid diagnostic inventory status')
            allowed = {'targets', 'paths', 'interpolation', 'clocks', 'duration_s', 'fps'}
            allowed.update(('normalized_sha256', 'frames') if item['status'] == 'PASS' else ('reason',))
            require(item.keys() <= identity.keys() | allowed | {'status'}, 'Unknown inventory fields')
    require(not library, 'Unresolved inventory assets')
    result = {}
    for asset in assets:
        key = by_asset[asset]
        profile = PROFILES[key]
        request = candidate(key)
        g, b = sources[profile.pack]
        item, = [c for p in packs for c in p['clips'] if c['asset'] == asset]
        index = item['index']
        action = checked_index(g['animations'], index)
        require(action['name'] == profile.clip, 'Incorrect action index')
        row = inventory_item(profile.pack, index, action, checked_asset(LIBRARY_PATH.read_bytes(), profile), request)
        info = structure(g, b, action)
        with (folder / (key + '.json')).open('rb') as stream:
            normalized = stream.read(8 * 1024 * 1024 + 1)
        require(len(normalized) <= 8 * 1024 * 1024, 'Oversize normalized input')
        data, _ = selected(request, normalized)
        row.update(info, status='PASS', normalized_sha256=sha256(normalized).hexdigest(),
                   frames=len(data['frames']), generation_state=request['generation_state'])
        require(encoded(item) == encoded(row), 'Inventory clip differs from pinned action')
        result[key] = normalized
    return result


def _inventory(run, scratch):
    registry, catalog = fingerprint(LIBRARY_PATH), fingerprint(CATALOG)
    raw = LIBRARY_PATH.read_bytes()
    fields(registry, sha256=sha256(raw).hexdigest())
    assets = checked_assets(raw)
    profiles = {p.asset: candidate(key, registry=raw) for key, p in PROFILES.items()}
    report = dict(inventory_header(registry, catalog), packs=[])
    folder = directory(run)
    folder.mkdir(parents=True)
    for pack in (ADDON, BASIC):
        g, b, entry = open_pack(pack)
        path = importer_copy(pack, g, b, scratch)
        entry['clips'] = []
        for index, anim in enumerate(g['animations']):
            name = anim['name']
            ref = pack.path.relative_to(ROOT / 'motions').as_posix() + '#' + name
            asset = assets.pop(ref, None)
            profile = profiles.get(asset['id']) if asset else None
            item = inventory_item(pack, index, anim, asset, profile)
            try:
                info = structure(g, b, anim)
                item.update(info)
                data = _normalize(path, pack, name, g, b, info, FPS)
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
    require(not assets, 'Asset references an absent animation')
    require(reference_inputs()[1] == report['reference_evidence'], 'Reference evidence changed during inventory')
    pinned(LIBRARY_PATH, registry['sha256'])
    pinned(CATALOG, catalog['sha256'])
    pinned(NOTICE, NOTICE_SHA)
    require(report['tools'] == inventory_header(registry, catalog)['tools'], 'Intake tools changed during inventory')
    write(folder / 'inventory.json', report)
    failures = [(c['clip'], c['reason']) for p in report['packs'] for c in p['clips'] if c['status'] != 'PASS']
    print(folder, len(report['variations']), 'references;', sum(len(p['clips']) for p in report['packs']),
          'clips;', failures, 'inventory SHA-256', fingerprint(folder / 'inventory.json')['sha256'])
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(2 if inventory(parser.parse_args().run) else 0)
