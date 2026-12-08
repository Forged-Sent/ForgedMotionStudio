"""Build an isolated, unloaded MPFB squat from the measured engineering control.

The original squat owns the leg, pelvis and torso rotations. Its exported foot
trajectories calibrate the root translation for this specific symmetric rig.
"""
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
import motion
from hand_capabilities_validate import Clip, body, load, posed_vertices, sha

CONTROL = ROOT / 'outputs/bodyweight/squat-technical.glb'
SOURCE = ROOT / 'motions/synthetic/squat.json'
OUT = ROOT / 'outputs/bodyweight-contact'
WORK = ROOT / 'work/bodyweight-contact'
CONTROL_SHA = 'd5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7'
SOURCE_SHA = '8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9'
# The Git blob checks out with LF on some systems and CRLF on the review rig.
SOURCE_LF_SHA = '47ede241ae2d24036ac84dee42f6e3311ba3dd3d53216d27189ff6b7e0982b6d'


def sole_regions(points):
    """Fixed vertex IDs from the standing control in glTF Y-up, facing +Z."""
    regions = {}
    for side, sign in [('L', 1), ('R', -1)]:
        foot = (sign * points[:, 0] > 0) & (points[:, 1] < .09)
        depth = points[:, 2]
        back, front = depth[foot].min(), depth[foot].max()
        along = (depth - back) / (front - back)
        for name, low, high in [('heel', 0, .30), ('forefoot', .55, .85)]:
            regions[side + '_' + name] = np.flatnonzero(foot & (along >= low) & (along <= high))
    return regions


def support_pitch(standing, regions):
    """Find a supporting line through the lowest heel and forefoot surfaces."""
    def height_difference(pitch):
        height = standing[:, 1] * math.cos(pitch) - standing[:, 2] * math.sin(pitch)
        return np.mean([height[regions[s + '_forefoot']].min()
                        - height[regions[s + '_heel']].min() for s in ('L', 'R')])

    lo, hi = -math.pi / 6, math.pi / 6
    if not height_difference(lo) > 0 > height_difference(hi):
        raise ValueError('No supporting heel/forefoot pitch in calibration interval')
    for _ in range(40):
        mid = (lo + hi) / 2
        if height_difference(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def ease_standing(frames):
    """Integrate a half-cosine speed ramp over the first/last tenth of the rep.

    The two-link solve starts at full knee extension. A cosine hip trajectory
    alone produces nonzero knee speed there. This clock starts and ends at zero
    speed and catches up at constant speed through the middle of the movement.
    """
    last = len(frames) - 1
    ramp = last / 10
    cruise = last / (last - ramp)
    result = []
    for i in range(last + 1):
        distance = min(i, last-i)
        if distance < ramp:
            phase = cruise * .5 * (distance - ramp/math.pi * math.sin(math.pi*distance/ramp))
        else:
            phase = cruise * (distance - ramp/2)
        key = phase if i <= last/2 else last-phase
        low = int(key)
        weight = key - low
        if weight == 0:
            result.append(frames[low])
            continue
        a, b = frames[low:low+2]
        def blend(x, y):
            return [v + weight*(w-v) for v,w in zip(x,y)]
        result.append({**a, 'root':blend(a['root'], b['root']),
                       'hip_height':a['hip_height'] + weight*(b['hip_height']-a['hip_height']),
                       'dirs':{n:list(motion._n(blend(v,b['dirs'][n]))) for n,v in a['dirs'].items()}})
    return result


def generate():
    source_hash = sha(SOURCE)
    if sha(CONTROL) != CONTROL_SHA or source_hash not in (SOURCE_SHA, SOURCE_LF_SHA):
        raise ValueError('Requires the original reviewed MPFB export and normalized motion')
    original = motion.load(SOURCE)
    frames = original['frames']
    g, blob = load(CONTROL)
    clip = Clip(g, blob)
    data = body(g, blob)
    times = clip.tracks[clip.by_name['root']]['translation'][0]
    if len(times) != len(frames) or not np.allclose(np.diff(times), 1/original['fps'], atol=1e-6):
        raise ValueError('Control root keys do not correspond to the source frames')
    standing = posed_vertices(data, clip.world(times[0]))
    pitch = support_pitch(standing, sole_regions(standing))
    # The retargeter scales all canonical root travel by one model-specific
    # hip-height ratio. Recover and verify that map at every exported key.
    names = ['root', 'foot.L', 'foot.R']
    tracks = []
    for t in times:
        world = clip.world(t)
        tracks.append([np.asarray(world[clip.by_name[n]])[:3, 3] for n in names])
    tracks = np.asarray(tracks)
    delta = tracks - tracks[:1]
    source_travel = np.array([motion.blender_to_yup(f['root']) for f in frames])
    scale = (delta[:, 0] * source_travel).sum() / np.square(source_travel).sum()
    np.testing.assert_allclose(source_travel * scale, delta[:, 0], atol=1e-6)
    np.testing.assert_allclose(delta[:, 1], delta[:, 2], atol=1e-6)
    # Feet are parallel in this fixture. The equal bilateral residual has an
    # exact translational solution, with no change to the leg joint rotations.
    corrections = -delta[:, 1:].mean(axis=1) / scale
    hip_drop = max(-frame['root'][2] for frame in frames)
    for fr, correction in zip(frames, corrections):
        depth = -fr['root'][2] / hip_drop
        offset = motion.yup_to_blender(correction)
        fr['root'] = [float(v + dv) for v, dv in zip(fr['root'], offset)]
        fr['hip_height'] += float(offset[2])
        for side, sign in [('L', 1), ('R', -1)]:
            x, y, z = fr['dirs']['foot.' + side]
            fr['dirs']['foot.' + side] = [x, y*math.cos(pitch) - z*math.sin(pitch),
                                          y*math.sin(pitch) + z*math.cos(pitch)]
            # Authored low-arm envelope. ACE's four stills establish qualitative
            # order only. These amplitudes and interpolation are synthetic.
            upper = 2 + 16 * depth
            lower = upper + 7 + 19 * depth
            for bone, angle, lateral in [('upper_arm', upper, .15),
                                         ('forearm', lower, .015), ('hand', lower, .015)]:
                a = math.radians(angle)
                fr['dirs'][bone + '.' + side] = list(motion._n((sign*lateral, -math.sin(a), -math.cos(a))))
    original['frames'] = ease_standing(frames)
    original['source'] = dict(kind='synthetic', generator='studio/squat_contact.py',
                              control_glb_sha256=CONTROL_SHA, original_motion_sha256=source_hash,
                              reference_variation='air-squat', arm_study='ACE unloaded side sequence',
                              timing='Half-cosine speed ramps at standing, each 10% of the cycle',
                              pitch_degrees=math.degrees(pitch), retarget_scale=float(scale))
    original['limitations'] = ['Synthetic arm angles and timing', 'Bilateral symmetric MPFB fixture only',
                               'Movement, anatomy and release unapproved']
    return original
