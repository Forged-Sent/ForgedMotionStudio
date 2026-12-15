"""Compare the two exported arm paths at the same phases and check the supporting body."""
import math

import numpy as np

from squat_contact import Clip, OUT as CONTACT, load, sha
from squat_timing import MODEL, PARENT_SHA


def measure(candidate):
    parent = CONTACT / MODEL
    if sha(parent) != PARENT_SHA:
        raise ValueError('Expected the qualified low-arm control')
    clips = [Clip(*load(path)) for path in (parent, candidate)]
    keys = np.asarray(clips[0].tracks[clips[0].by_name['root']]['translation'][0])
    np.testing.assert_array_equal(keys, clips[1].tracks[clips[1].by_name['root']]['translation'][0])
    if len(keys) != 91 or abs(keys[-1] - 91/30) > 1e-6:
        raise ValueError('Expected matching 91-key Blender exports')
    times = np.sort(np.r_[0., keys[0]/2, keys, (keys[1:] + keys[:-1]) / 2])
    supporting = ('root', 'spine01', 'neck01', 'head') + tuple(
        joint + '.' + side for side in ('L', 'R') for joint in ('upperleg01', 'lowerleg01', 'foot', 'toe1-1'))
    phases = {}
    worst = 0.
    wrist_paths = [{side: [] for side in ('L', 'R')} for clip in clips]
    phase_keys = {0: 'standing', 15: 'shallow', 29: 'lowered', 45: 'bottom', 61: 'rising', 75: 'returning'}
    phase_times = {float(keys[key]): name for key, name in phase_keys.items()}
    for t in times:
        worlds = [clip.world(t) for clip in clips]
        def joint(which, name):
            return np.asarray(worlds[which][clips[which].by_name[name]])[:3, 3]
        worst = max(worst, *(np.linalg.norm(joint(1, n) - joint(0, n)) for n in supporting))
        for which in (0, 1):
            for side in ('L', 'R'):
                wrist_paths[which][side].append(joint(which, 'wrist.' + side))
            if t not in phase_times:
                continue
            phase = phases.setdefault(phase_times[t], {'seconds': float(t)})
            sides = phase['control' if which == 0 else 'counterbalance'] = {}
            for side in ('L', 'R'):
                shoulder, elbow, wrist, knee = [joint(which, n + '.' + side) for n in
                                               ('upperarm01', 'lowerarm01', 'wrist', 'lowerleg01')]
                sides[side] = dict(
                    wrist_forward_of_shoulder_mm=1000*(wrist - shoulder)[2],
                    wrist_forward_of_knee_mm=1000*(wrist - knee)[2],
                    forearm_pitch_deg=math.degrees(math.atan2((wrist-elbow)[2], (elbow-wrist)[1])))
    checks = {'supporting_joints_within_0_1mm': bool(worst < .0001)}
    for side in ('L', 'R'):
        def pose(name):
            return phases[name]['counterbalance'][side]
        # Directional silhouette checks on the delivered GLB, independent of
        # the authored pitch keys. No photographic angle or phase time is prescribed.
        checks[side + '_shallow_trails'] = bool(pose('shallow')['wrist_forward_of_shoulder_mm'] < 0)
        checks[side + '_lowered_reaches'] = bool(pose('lowered')['wrist_forward_of_knee_mm'] > 0)
        checks[side + '_forearm_lowers_again'] = pose('bottom')['forearm_pitch_deg'] < pose('lowered')['forearm_pitch_deg']
    motion = {}
    for name, paths in zip(('control', 'counterbalance'), wrist_paths):
        motion[name] = {}
        for side, points in paths.items():
            velocity = np.diff(points, axis=0) / np.diff(times)[:, None]
            # t=0..first key holds standing. Compare motion on either side of it.
            reversal = float(np.linalg.norm(velocity[2] - velocity[-1]))
            motion[name][side] = dict(peak_wrist_speed_m_s=float(np.linalg.norm(velocity, axis=1).max()),
                                      standing_velocity_reversal_m_s=reversal)
    for side in ('L', 'R'):
        checks['eased_wrist_return_' + side] = motion['counterbalance'][side]['standing_velocity_reversal_m_s'] < .05
    return dict(status='PASS' if all(checks.values()) else 'FAIL', checks=checks,
                glb_sha256=sha(candidate), parent_sha256=PARENT_SHA, samples=len(times), phases=phases,
                supporting_joints=supporting, max_supporting_joint_delta_m=worst, wrist_motion=motion,
                scope='World-space projections along glTF +Z (forward) and +Y (up), at matched Blender keys.')
