"""Isolate elbow-local rotation with the existing MPFB forearm split.

Supplemental diagnostic only. This cannot replace either sealed parent.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body
from heatsy_gltf import save
from locomotion import SIDES, write_tracks
from motion_clip_build import SUBDIVISIONS
from motion_clip_planted import CONTROLS, clock
from motion_clip_rig import CanonicalRig, bind_body
from motion_clip_shoulder import replace_skin
from motion_clip_support import align
from motion_clips import PROFILES, candidate, directory, pinned_glb, write
from qa_glb import q_slerp
from squat_portable import require


PLANTED = {'push-up': '0ba4ed19f44defcc9d68b593377ea332189481b6077542e1a5b80b502a943712'}


def continuous(rotation):
    keys = rotation.as_quat()
    for i in range(1, len(keys)):
        if keys[i-1] @ keys[i] < 0:
            keys[i] *= -1
    return keys


def redistribute(control, current, wrist, rest, upper, lower):
    """Restore the old elbow transform and keep the wrist's position and orientation.

    Rotating the second forearm joint alone would use the wrong pivot.
    Express the old wrist target relative to the restored split point, then
    check reach before swinging the distal ray and undoing that wrist turn.
    """
    change = control.inv() * current
    distal = change * rest
    expected = change.apply(upper + rest.apply(lower)) - upper
    miss = float(np.max(abs(np.linalg.norm(expected, axis=1) - np.linalg.norm(lower))))
    require(miss < 1e-5, 'Split forearm cannot preserve wrist position')
    swing = Rotation.from_matrix(np.array([align(a, b) for a, b in
                                           zip(distal.apply(lower), expected, strict=True)]))
    corrected = swing * distal
    return corrected, corrected.inv() * distal * wrist, dict(
        radial_error_m=miss, peak_roll_deg=float(np.degrees(change.magnitude()).max()))


def study(run, control, planted, key):
    candidate(key)  # Require the original pack, catalog and rights checks.
    parent = directory(planted) / key
    old = Clip(*pinned_glb(directory(control) / key / 'diagnostic.glb', CONTROLS[key])[:2])
    doc, data, _ = pinned_glb(parent / 'diagnostic.glb', PLANTED[key])
    clip = Clip(doc, data)
    meta = doc['asset']['extras']['diagnostic']
    files = {}
    for name, pin in [('source.json', 'source_receipt_sha256'), ('motion.json', 'motion_sha256')]:
        files[name] = (parent / name).read_bytes()
        require(sha256(files[name]).hexdigest() == meta[pin], 'Changed planted source')
    rows = json.loads(files['source.json'])['samples']
    angles = [sum(row['sides'][s]['elbow_flexion_deg'] for s in SIDES) / 2
              for row in rows[::2*SUBDIVISIONS]]
    plan = list(clock(angles, SUBDIVISIONS))
    g, buf = bind_body()
    rig = CanonicalRig(g, buf)
    replace_skin(g, buf, rig.skin, body(doc, data))
    tracks = {(n, path): t[1] for n, channels in clip.tracks.items() for path, t in channels.items()}
    times = clip.tracks[rig.bind.root]['translation'][0]
    require(np.array_equal(times, np.asarray([t for t, _, _ in plan], dtype='<f4')), 'Wrong planted clock')
    sides = {}
    for side in SIDES:
        arm, split, wrist = [rig.nodes[n + '.' + side] for n in ('lowerarm01', 'lowerarm02', 'wrist')]
        require((split, 'rotation') not in tracks and clip.parent[split] == arm and clip.parent[wrist] == split,
                'Expected unanimated forearm split')
        before = old.tracks[arm]['rotation'][1]
        raw = Rotation.from_quat([q_slerp(before[i], before[j], t) if i != j else before[i]
                                  for _, _, (i, j, t) in plan])
        local = rig.bind.locals[split]
        distal, hand, sides[side] = redistribute(
            raw, Rotation.from_quat(tracks[arm, 'rotation']), Rotation.from_quat(tracks[wrist, 'rotation']),
            Rotation.from_matrix(local[:3, :3]), local[:3, 3], rig.bind.locals[wrist][:3, 3])
        tracks[arm, 'rotation'] = continuous(raw)
        tracks[wrist, 'rotation'] = continuous(hand)
        tracks[split, 'rotation'] = continuous(distal)
    out = directory(run) / key
    out.mkdir(parents=True)
    for name, raw in files.items():
        with (out / name).open('xb') as stream:
            stream.write(raw)
    receipt = out / 'retarget.json'
    write(receipt, dict(schema='fms-forearm-study/1', variation=key, control_sha256=CONTROLS[key],
          planted_sha256=PLANTED[key], source_sha256=PROFILES[key].pack.sha256, sides=sides,
          script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), movement_approved=False,
          public_ready=False, engineering='BLOCKED', eligible_for_assessment=False))
    meta.update(retarget_sha256=sha256(receipt.read_bytes()).hexdigest(), study='forearm split and ray restore')
    g['asset'] = doc['asset']
    write_tracks(g, buf, times, tracks, key)
    save(out / 'diagnostic.glb', g, buf)
    print(out, sha256((out / 'diagnostic.glb').read_bytes()).hexdigest(), sides)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PLANTED)
    parser.add_argument('--control', required=True)
    parser.add_argument('--planted', required=True)
    args = parser.parse_args()
    study(args.run, args.control, args.planted, args.variation)
    raise SystemExit(2)
