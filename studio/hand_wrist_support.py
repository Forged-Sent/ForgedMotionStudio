"""Keep neutral MPFB wrist skin with the distal forearm that drives it."""

import hashlib

import numpy as np

from athlete_elbow_blend import weighted_binary
from hand_capabilities_validate import Clip, body
from hand_grip_rig import HandRig
from hand_relaxed import SIDES
from hand_skin_support import HandSkinSupport
from hand_thumb_relaxation import neutral_track


# Retain a positive weight in every originally active slot. JOINTS_0 and its
# ordering remain valid without repacking or expanding the four-weight skin.
MAXIMUM_TRANSFER = .99


def bake_wrist_support(document, blob):
    """Fade proximal forearm influence toward the wrist on a neutral unloaded clip.

    The distal bone and neutral wrist have the same skin operator. The proximal
    bone can have a different swing even with the wrist fixed. Retain the input
    motion and adjust only their shared skin weights along the distal bind ray.
    """
    if (len(document.get('animations', [])) != 1 or len(document.get('skins', [])) != 1
            or len(document.get('meshes', [])) != 1
            or sum('mesh' in node for node in document['nodes']) != 1):
        raise ValueError('Expected one unloaded MPFB skeleton and mesh')
    primitive, = document['meshes'][0]['primitives']
    if primitive.get('targets') or 'WEIGHTS_1' in primitive['attributes']:
        raise ValueError('Expected a four-weight MPFB mesh without morph targets')
    clip, skin = Clip(document, blob), body(document, blob)
    rigs = {side: HandRig.from_skin(clip, skin, side) for side in SIDES}
    for rig in rigs.values():
        neutral_track(clip, rig, rig.wrist)

    support = HandSkinSupport(clip, skin)
    weights = support.weights.copy()
    report = {}
    for side, rig in rigs.items():
        proximal, distal, wrist = rig.arm[1:]
        slots = [skin['names'].index(name) for name in (proximal, distal)]
        active = [(support.joints == slot) & (support.weights > 0.) for slot in slots]
        upper, lower = [(support.weights * flag).sum(axis=1) for flag in active]
        rim = support.sides[side]
        pinned = np.isin(support.weld, support.weld[np.r_[rim.palm, rim.distal]])
        origin = rig.pivot(distal)
        ray = rig.pivot(wrist) - origin
        length_squared = ray @ ray
        if not np.isfinite(length_squared) or length_squared <= 0.:
            raise ValueError(f'Missing distal forearm bind segment on {side}')
        axial = (rig.points[support.first][support.weld] - origin) @ ray / length_squared
        shared = (upper > 0.) & (lower > 0.) & (axial > 0.) & ~pinned
        rows = support.whole_welds(shared)[support.weld]
        if (not rows.any() or any(np.any(flag[rows].sum(axis=1) != 1) for flag in active)
                or any(np.any(mass[rows] != mass[support.first][support.weld][rows])
                       for mass in (upper, lower))):
            raise ValueError(f'Expected consistent paired forearm weights on split vertices on {side}')

        along = np.clip(axial[rows], 0., 1.)
        transfer = (MAXIMUM_TRANSFER * along**2 * (3. - 2. * along) * upper[rows]).astype(weights.dtype)
        weights[active[0] & rows[:, None]] -= transfer
        weights[active[1] & rows[:, None]] += transfer
        changed = rows & (weights != support.weights).any(axis=1)
        if not changed.any():
            raise ValueError(f'No distal forearm weight recovered on {side}')
        report[side] = dict(wrist=wrist, proximal=proximal, distal=distal,
            wrist_neutral_xyzw=rig.wrist_rest.as_quat().tolist(),
            distal_bind_length_m=float(np.sqrt(length_squared)), vertices=int(changed.sum()),
            welds=len(np.unique(support.weld[changed])), maximum_weight_transfer=float(transfer.max()))

    if (not np.isfinite(weights).all() or not np.array_equal(weights > 0., support.weights > 0.)
            or np.max(abs(weights.sum(axis=1) - 1.)) > 2e-7):
        raise ValueError('Distal support changed skin capacity or broke normalization')
    return document, weighted_binary(document, blob, skin, weights), dict(
        sides=report, inverse_binds_sha256=hashlib.sha256(skin['ibm'].astype('<f4').tobytes()).hexdigest(),
        maximum_transfer=MAXIMUM_TRANSFER)
