"""Bake unloaded thumb adduction on the calibrated MPFB wrist and skin."""
from copy import deepcopy

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body
from hand_grip_rig import HandRig
from hand_lab_export import add
from hand_relaxed import SIDES
from hand_skin_support import HandSkinSupport


RELAXED_ADDUCTION_DEG = 14.
NEUTRAL_TOLERANCE_RAD = 1e-5


def thumb_adduction_axis(rig):
    """Express rotation toward the fingers about the palm normal in CMC space."""
    cmc, mcp, _ = rig.chains['thumb']
    direction = rig.pivot(mcp) - rig.pivot(cmc)
    normal, along = (rig.frame[name] for name in ('normal', 'up'))
    toward_palm = float(np.cross(normal, direction) @ along)
    if abs(toward_palm) < 1e-5:
        raise ValueError('Cannot determine the thumb adduction direction')
    return rig.joints[cmc]['wrist_from_joint'][:3, :3].T @ (np.sign(toward_palm) * normal)


def neutral_track(clip, rig, joint):
    node = rig.joints[joint]['node']
    (channel,) = [entry for entry in clip.gltf['animations'][0]['channels']
                  if entry['target'] == dict(node=node, path='rotation')]
    sampler = channel['sampler']
    if sum(entry['sampler'] == sampler for entry in clip.gltf['animations'][0]['channels']) != 1:
        raise ValueError(f'Unexpected shared rotation channel for {joint}')
    times, values, interpolation = clip.tracks[node]['rotation']
    if (interpolation not in ('LINEAR', 'STEP') or len(times) < 2 or len(times) != len(values)
            or times[0] != 0 or times[-1] != clip.duration or not np.isfinite(times).all()
            or np.any(np.diff(times) <= 0) or not np.isfinite(values).all()
            or np.max(np.abs(np.linalg.norm(values, axis=1) - 1)) > NEUTRAL_TOLERANCE_RAD):
        raise ValueError(f'Invalid rotation track for {joint}')
    rest = rig.joints[joint]['neutral']
    if np.max((rest.inv() * Rotation.from_quat(values)).magnitude()) > NEUTRAL_TOLERANCE_RAD:
        raise ValueError(f'Expected calibrated neutral {joint} throughout the input clip')
    return sampler, times


def thumb_web_weights(clip, data, rigs):
    """Retain the existing welded smoother only on the mixed thumb web."""
    support = HandSkinSupport(clip, data)
    smoothed, _ = support.smoothed_weights()
    weights = support.weights.copy()
    for side, rim in support.sides.items():
        rig = rigs[side]
        mass = sum(rig.joint_mass[name] for name in rig.chains['thumb'])
        mixed_web = rim.regions['thumb_web'] & rim.blend & (mass > 0.) & (mass < .999998)
        # Whole welds keep UV seams closed. The support excludes the palm and
        # distal pad witnesses and preserves the set of positive influences.
        rows = support.whole_welds(mixed_web)[support.weld]
        if not rows.any():
            raise ValueError(f'Missing mixed MPFB thumb web on {side}')
        weights[rows] = smoothed[rows]
    return weights


def bake_relaxed_thumbs(document, blob, *, support_web=True):
    """Adduct two unloaded thumbs. Keep the input wrist, MCP and IP rotations.

    This is an authoring preset for an unloaded, previously calibrated clip.
    A matched skeletal control may omit smoothing for deformation diagnosis.
    """
    if (len(document.get('animations', [])) != 1 or len(document.get('skins', [])) != 1
            or len(document.get('meshes', [])) != 1
            or sum('mesh' in node for node in document['nodes']) != 1):
        raise ValueError('Expected a single unloaded MPFB skeletal clip')
    primitive, = document['meshes'][0]['primitives']
    if primitive.get('targets') or 'WEIGHTS_1' in primitive['attributes']:
        raise ValueError('Expected an original four-weight skin without morphs')
    clip, data = Clip(document, blob), body(document, blob)
    rigs = {side: HandRig.from_skin(clip, data, side) for side in SIDES}
    result, binary = deepcopy(document), bytearray(blob)
    animation, = result['animations']
    frames = {}
    for side, rig in rigs.items():
        cmc, mcp, ip = rig.chains['thumb']
        for joint in (rig.wrist, mcp, ip):
            neutral_track(clip, rig, joint)
        sampler, times = neutral_track(clip, rig, cmc)
        axis = thumb_adduction_axis(rig)
        target = rig.joints[cmc]['neutral'] * Rotation.from_rotvec(axis * np.deg2rad(RELAXED_ADDUCTION_DEG))
        animation['samplers'][sampler]['output'] = add(result, binary, np.tile(target.as_quat(), (len(times), 1)), 'VEC4')
        frames[side] = dict(wrist=rig.wrist, cmc=cmc, mcp=mcp, ip=ip, local_axis=axis.tolist(),
                            degrees=RELAXED_ADDUCTION_DEG, local_xyzw=target.as_quat().tolist())
    changed_rows = 0
    if support_web:
        weights = thumb_web_weights(clip, data, rigs)
        changed_rows = int(np.any(weights != data['attributes']['WEIGHTS_0'], axis=1).sum())
        if not changed_rows:
            raise ValueError('No thumb web skin weights changed')
        result['meshes'][0]['primitives'][0]['attributes']['WEIGHTS_0'] = add(result, binary, weights, 'VEC4')
    result['buffers'][0]['byteLength'] = len(binary)
    return result, binary, dict(sides=frames, blend_rows=changed_rows)
