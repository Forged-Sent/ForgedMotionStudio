"""Bake an unloaded MPFB hand preset into an existing skeletal GLB clip."""
from copy import deepcopy
import hashlib

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body, trs
from hand_deformation_lab import unit
from hand_lab_export import add

SIDES = ('L', 'R')
WRISTS = tuple('wrist.' + side for side in SIDES)
OPEN_NEUTRAL = 'open-neutral'
OPEN_RELAXED = 'open-relaxed'
PRESETS = (OPEN_NEUTRAL, OPEN_RELAXED)
# An unloaded engineering pose. Values are MCP, PIP and DIP flexion in degrees.
FLEXION = {2: (6., 8., 3.5), 3: (7., 11., 5.),
           4: (9., 14.5, 6.), 5: (11., 18., 7.)}
SPREAD_REDUCTION = .22
BIND_TOLERANCE = 1e-5


def local_rest(clip, bind, name, parent):
    """Check the named glTF joint and its local rest against its inverse bind."""
    joint = clip.by_name[name]
    upstream = clip.by_name[parent]
    if clip.parent.get(joint) != upstream or name not in bind or parent not in bind:
        raise ValueError(f'Expected MPFB skin joint {name} under {parent}')
    node = clip.nodes[joint]
    if 'matrix' in node:
        raise ValueError(f'Expected TRS rest for {name}')
    translation = node.get('translation', (0, 0, 0))
    rotation = node.get('rotation', (0, 0, 0, 1))
    scale = node.get('scale', (1, 1, 1))
    if not np.allclose(scale, 1, rtol=0, atol=BIND_TOLERANCE):
        raise ValueError(f'Nonrigid MPFB rest transform for {name}')
    expected = np.linalg.solve(bind[parent], bind[name])
    if not np.allclose(trs(translation, rotation, scale), expected, rtol=0, atol=BIND_TOLERANCE):
        raise ValueError(f'MPFB node rest and inverse bind disagree for {name}')
    return Rotation.from_quat(rotation)


def calibrate(clip, skin, preset):
    """Read neutral wrist rotations and anatomical flexion axes from this skin."""
    bind = dict(zip(skin['names'], np.linalg.inv(skin['ibm'].astype(float)), strict=True))
    if len(bind) != len(skin['names']) or not np.isfinite(list(bind.values())).all():
        raise ValueError('Invalid MPFB inverse binds')
    targets, frames = {}, {}
    for side in SIDES:
        suffix = '.' + side
        wrist = 'wrist' + suffix
        forearm = 'lowerarm02' + suffix
        targets[wrist] = local_rest(clip, bind, wrist, forearm)
        # Compare anatomical landmarks, rather than using any one bone's Y axis
        # as the direction of the forearm or palm.
        p = {name: bind[name + suffix][:3, 3] for name in
             ('wrist', 'lowerarm02', 'finger2-1', 'finger3-1', 'finger5-1')}
        palm = unit(p['finger3-1'] - p['wrist'])
        palmar = unit(np.cross(palm, p['finger2-1'] - p['finger5-1']))
        if side == 'R':
            palmar = -palmar
        long = unit(p['wrist'] - p['lowerarm02'])
        wrist_frame = Rotation.from_matrix(bind[wrist][:3, :3]).inv()
        report = frames[side] = dict(
            parent=forearm, wrist=wrist, rest_quaternion_xyzw=targets[wrist].as_quat().tolist(),
            forearm_axis_in_wrist=wrist_frame.apply(long).tolist(),
            palm_axis_in_wrist=wrist_frame.apply(palm).tolist(),
            palmar_axis_in_wrist=wrist_frame.apply(palmar).tolist(),
            neutral_forearm_to_palm_deg=float(np.degrees(np.arctan2(
                np.linalg.norm(np.cross(long, palm)), long @ palm))), fingers={})
        if preset == OPEN_NEUTRAL:
            continue
        for digit, angles in FLEXION.items():
            parent = 'metacarpal' + str(digit - 1) + suffix
            for segment, degrees in enumerate(angles, 1):
                joint = f'finger{digit}-{segment}' + suffix
                neutral = local_rest(clip, bind, joint, parent)
                frame = Rotation.from_matrix(bind[joint][:3, :3])
                forward = frame.apply([0., 1., 0.])
                axis = unit(np.cross(forward, palmar))
                flexion = Rotation.from_rotvec(axis * np.deg2rad(degrees))
                adduction = 0.
                if segment == 1 and digit != 3:
                    adduction = SPREAD_REDUCTION * np.arctan2(np.cross(forward, palm) @ palmar, forward @ palm)
                delta = frame.inv() * Rotation.from_rotvec(palmar * adduction) * flexion * frame
                targets[joint] = neutral * delta
                report['fingers'][joint] = dict(
                    parent=parent, flexion_axis_local=frame.inv().apply(axis).tolist(),
                    flexion_deg=degrees, adduction_deg=float(np.degrees(adduction)),
                    rest_quaternion_xyzw=neutral.as_quat().tolist())
                parent = joint
    return targets, frames


def bake_unloaded_hand(document, blob, preset):
    """Apply a selected unloaded pose to one original, non-morphed MPFB clip.

    The caller owns the input motion's intent. Use this for an unloaded clip
    with a free wrist. Existing finger articulation is rejected by OPEN_RELAXED.
    """
    if preset not in PRESETS or len(document.get('animations', [])) != 1:
        raise ValueError('Expected one clip and a supported unloaded hand preset')
    if (len(document.get('skins', [])) != 1 or len(document.get('meshes', [])) != 1 or
            sum('mesh' in node for node in document['nodes']) != 1):
        raise ValueError('Unloaded MPFB preset requires just the skinned athlete')
    primitive, = document['meshes'][0]['primitives']
    if primitive.get('targets') or 'WEIGHTS_1' in primitive['attributes']:
        raise ValueError('Expected original MPFB skin without corrective layers')
    clip, skin = Clip(document, blob), body(document, blob)
    if clip.duration <= 0:
        raise ValueError('Expected a moving input clip')
    targets, frames = calibrate(clip, skin, preset)
    result, binary = deepcopy(document), bytearray(blob)
    animation, = result['animations']
    for name, target in targets.items():
        joint = clip.by_name[name]
        channels = [c for c in animation['channels'] if c['target'] == dict(node=joint, path='rotation')]
        if len(channels) != 1:
            raise ValueError(f'Expected a unique existing rotation channel for {name}')
        index = channels[0]['sampler']
        if sum(ch['sampler'] == index for ch in animation['channels']) != 1:
            raise ValueError(f'Unexpected shared rotation sampler for {name}')
        times, rotations, interpolation = clip.tracks[joint]['rotation']
        if (interpolation not in ('LINEAR', 'STEP') or len(times) != len(rotations) or len(times) < 2
                or not np.isfinite(times).all() or times[0] != 0 or times[-1] != clip.duration
                or np.any(np.diff(times) <= 0) or not np.isfinite(rotations).all()
                or np.max(np.abs(np.linalg.norm(rotations, axis=1) - 1)) > BIND_TOLERANCE):
            raise ValueError(f'Invalid sampled rotation channel for {name}')
        if name not in WRISTS:
            rest = Rotation.from_quat(clip.nodes[joint]['rotation'])
            if np.max((rest.inv() * Rotation.from_quat(rotations)).magnitude()) > 1e-5:
                raise ValueError(f'Source already articulates {name}')
        animation['samplers'][index]['output'] = add(
            result, binary, np.tile(target.as_quat(), (len(times), 1)), 'VEC4')
    result['buffers'][0]['byteLength'] = len(binary)
    rig_digest = hashlib.sha256(skin['ibm'].astype('<f4').tobytes()).hexdigest()
    return result, binary, dict(preset=preset, inverse_binds_sha256=rig_digest, sides=frames)
