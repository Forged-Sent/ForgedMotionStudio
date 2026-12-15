"""Measure fixed skin patches and posture on both exported clips at 60 Hz."""
import json
import math
import sys

import numpy as np

from squat_contact import CONTROL, OUT, body, Clip, load, posed_vertices, sha, sole_regions


def geometry(path):
    gltf, blob = load(path)
    return body(gltf, blob), Clip(gltf, blob)


def angle(a, b):
    return math.degrees(math.atan2(np.linalg.norm(np.cross(a, b)), a @ b))


def knee_speeds(clip):
    """One-sided keyed finite differences around the exported standing hold."""
    times = clip.tracks[clip.by_name['root']]['translation'][0]
    worlds = [clip.world(t) for t in times]
    result = {}
    for side in ('L','R'):
        joint = clip.by_name['lowerleg01.' + side]
        path = np.array([np.asarray(w[joint])[:3, 3] for w in worlds])
        velocities = np.diff(path, axis=0) / np.diff(times)[:, None]
        result[side] = dict(start_m_s=np.linalg.norm(velocities[0]),
                            end_m_s=np.linalg.norm(velocities[-1]),
                            standing_reversal_m_s=np.linalg.norm(velocities[0]-velocities[-1]),
                            peak_m_s=np.linalg.norm(velocities,axis=1).max())
    return result


def measure(data, clip, regions):
    fps = 60
    times = np.linspace(0, clip.duration, round(clip.duration * fps) + 1)
    standing = posed_vertices(data, clip.world(0))
    positions = data['attributes']['POSITION']
    patches = {}
    for name, ids in regions.items():
        heights = standing[ids, 1]
        witnesses = ids[heights <= heights.min() + .003]
        patches[name] = dict(vertices=len(ids), witnesses=len(witnesses),
                             stand_gap_mm=1000*heights.min(), lowest_mm=[], planar_travel_mm=[])
        patches[name]['ids'] = witnesses

    floor = []
    posture = []
    for t in times:
        world = clip.world(t)
        points = posed_vertices(data, world)
        floor.append(1000 * points[:, 1].min())
        def joint(name):
            return np.asarray(world[clip.by_name[name]])[:3, 3]
        frame = {'time':float(t),'pelvis_height_m':joint('root')[1],
                 'torso_lean_deg':angle(joint('neck01')-joint('root'), np.array([0,1,0]))}
        for side in ('L','R'):
            shoulder, elbow, wrist, hip, knee, ankle = [joint(n + '.' + side) for n in
                ('upperarm01','lowerarm01','wrist','upperleg01','lowerleg01','foot')]
            frame[side] = dict(wrist_forward_of_shoulder_m=wrist[2]-shoulder[2],
                               wrist_below_shoulder_m=shoulder[1]-wrist[1],
                               elbow_interior_deg=angle(shoulder-elbow,wrist-elbow),
                               knee_interior_deg=angle(hip-knee,ankle-knee))
        posture.append(frame)
        for name, patch in patches.items():
            ids = patch['ids']
            patch['lowest_mm'].append(float(1000 * points[regions[name], 1].min()))
            planar = (points[ids] - standing[ids])[:, (0, 2)]
            patch['planar_travel_mm'].append(float(1000 * np.linalg.norm(planar, axis=1).max()))
    for patch in patches.values():
        patch.pop('ids')
        gap = patch.pop('lowest_mm')
        travel = patch.pop('planar_travel_mm')
        patch.update(min_gap_mm=min(gap), max_gap_mm=max(gap),
                     max_gap_s=float(times[np.argmax(gap)]), max_travel_mm=max(travel),
                     max_travel_s=float(times[np.argmax(travel)]))
    lowest = min(posture,key=lambda frame:frame['pelvis_height_m'])
    final = posed_vertices(data, clip.world(clip.duration))
    return dict(vertices=len(positions), samples=len(times), duration_s=clip.duration,
                min_skin_height_mm=min(floor), max_min_skin_height_mm=max(floor),
                max_skin_loop_error_mm=1000*np.linalg.norm(final-standing, axis=1).max(),
                patches=patches, standing=posture[0], bottom=lowest, knee_speeds=knee_speeds(clip),
                hip_drop_m=posture[0]['pelvis_height_m']-lowest['pelvis_height_m'])


def compare(candidate_path):
    original, control = geometry(CONTROL)
    candidate, derived = geometry(candidate_path)
    # Witness indices have meaning only on the original topology and vertex order.
    if original['attributes'].keys() != candidate['attributes'].keys():
        raise ValueError('Different primitive attributes')
    for name in original['attributes'].keys() - {'POSITION'}:
        np.testing.assert_array_equal(original['attributes'][name], candidate['attributes'][name], err_msg=name)
    np.testing.assert_array_equal(original['tri'], candidate['tri'])
    def floor_offset(clip):
        return clip.nodes[clip.by_name['Human.rig']]['extras']['fms_ground_offset_m']
    # Blender bakes the standing floor offset into POSITION and compensates in
    # every inverse bind. Verify both transforms after undoing that known offset.
    shift = floor_offset(derived) - floor_offset(control)
    translation = np.eye(4)
    translation[1, 3] = shift
    position_error = np.abs(candidate['attributes']['POSITION'].astype(float)
                            - original['attributes']['POSITION'] - translation[:3, 3]).max()
    bind_error = np.abs(candidate['ibm'] @ translation - original['ibm']).max()
    if not (position_error < 1e-6 and bind_error < 1e-6):
        raise ValueError(f'Unexpected geometry or bind change: {position_error}, {bind_error}')
    if original['names'] != candidate['names']:
        raise ValueError('Different skin joints')
    regions = sole_regions(posed_vertices(original, control.world(0)))
    before = measure(original, control, regions)
    after = measure(candidate, derived, regions)
    # Local fixture targets in millimetres. Every heel and ball must stay close
    # to the plane and its standing placement, including between authored keys.
    checks = {name:patch['max_gap_mm'] <= 1 and patch['max_travel_mm'] <= 1
              for name,patch in after['patches'].items()}
    checks['floor'] = bool(after['min_skin_height_mm'] >= -1)
    checks['mesh_closure'] = bool(after['max_skin_loop_error_mm'] <= .1)
    for side in ('L','R'):
        knee = after['knee_speeds'][side]
        checks['eased_knee_' + side] = bool(knee['standing_reversal_m_s'] < .05 and
            knee['peak_m_s'] <= 1.3 * before['knee_speeds'][side]['peak_m_s'])
    report = dict(status='PASS' if all(checks.values()) else 'FAIL',
                  checks=checks, glb_sha256=sha(candidate_path), control_sha256=sha(CONTROL),
                  unchanged_attributes=sorted(original['attributes'].keys() - {'POSITION'}),
                  identical_topology=True, standing_floor_shift_m=shift,
                  max_bind_residual=bind_error, max_position_residual_m=position_error,
                  before=before, after=after,
                  scope='Fixed standing heel and forefoot bands. Distances to a plane in mm at 60 Hz. No pressure or force measurement.')
    return report


def main():
    report = compare(OUT/'squat-technical.glb')
    (OUT/'sole-motion.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    print(report['status'],report['checks'])
    return int(report['status'] != 'PASS')


if __name__ == '__main__':
    sys.exit(main())
