"""Author an unloaded MPFB arm path from the four side-view air-squat cues."""
import math
import json

import numpy as np
from scipy.interpolate import PchipInterpolator

from squat_contact import motion
from squat_timing import PARENT_SHA


# The stills establish a trailing arm, a forward forearm, then a lower reach.
# These angles, thigh-depth keys and mirrored return are engineering choices.
DEPTH = (0., .30, .75, 1.)
FOREARM = (9., 0., 64., 44.)


def generate(verified_parent_motion):
    """Transform the normalized pose bytes checked by squat_timed_build.inputs."""
    normalized = json.loads(verified_parent_motion)
    frames = normalized['frames']
    angles = [math.atan2(-f['dirs']['thigh.L'][1], -f['dirs']['thigh.L'][2]) for f in frames]
    depths = np.asarray(angles) / max(angles)
    forearm_pitch = PchipInterpolator(DEPTH, FOREARM)(depths)
    for frame, depth, pitch in zip(frames, depths, forearm_pitch, strict=True):
        for side, sign in [('L', 1), ('R', -1)]:
            if 0 < depth < .60:
                # Rejoin the parent humerus with matching slope before the low
                # reach. A larger or longer backswing folds the axillary skin.
                bone = 'upper_arm.' + side
                direction = frame['dirs'][bone]
                a = math.atan2(-direction[1], -direction[2])
                a -= math.radians(11) * math.sin(math.pi * depth / .60) ** 2
                frame['dirs'][bone] = motion._n((sign * .15, -math.sin(a), -math.cos(a)))
            a = math.radians(pitch)
            # The original transverse component let the thumb cross the thigh.
            direction = motion._n((sign * .09, -math.sin(a), -math.cos(a)))
            for bone in ('forearm.', 'hand.'):
                frame['dirs'][bone + side] = direction
    normalized['source'] = dict(
        kind='synthetic', generator='studio/squat_counterbalance.py',
        parent_glb_sha256=PARENT_SHA, parent_motion=normalized['source'],
        reference_variation='air-squat', depth_basis='Normalized sagittal thigh excursion',
        depth_keys=DEPTH, forearm_pitch_deg=FOREARM, forearm_lateral_component=.09,
        shallow_upper_arm_excursion_deg=11, upper_arm_rejoins_parent_at=.60)
    normalized['limitations'] += [
        'Approximate side-view silhouette. Arm angles and mirrored return are authored.',
        'The existing hip crease intersects at depth. Exact frontal alignment and human review are outstanding.']
    return normalized
