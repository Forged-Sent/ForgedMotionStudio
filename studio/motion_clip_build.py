"""Build a fresh local diagnostic from one exact, checked source profile."""

import argparse
import numpy as np

from animation_recipe import fingerprint
from hand_capabilities_validate import sha
from heatsy_gltf import save
from motion_clip_geometry import inspect, source_samples
from motion_clip_rig import ATHLETE, BODY_NOTICE, RIG, CanonicalRig, bind_body
from motion_clips import FPS, PROFILES, candidate, checked_profile, directory, normalize, open_pack, selected, write


# Bound the angular span of LINEAR quaternion keys for native subframe
# playback. The original clock and end poses are preserved in motion.json.
SUBDIVISIONS = 8


def build(run, variation):
    request = candidate(variation)
    profile = checked_profile(request)
    data, receipt = selected(request)
    g, b, _ = open_pack(profile.pack)
    document, binary = bind_body()
    rig = CanonicalRig(document, binary)
    folder = directory(run) / variation
    folder.mkdir(parents=True)
    write(folder / 'motion.json', data)
    dense = normalize(profile.pack, profile.clip, g, b, receipt, FPS * SUBDIVISIONS)
    if dense['frames'][::SUBDIVISIONS] != data['frames']:
        raise ValueError('Resampling changed a source key')
    write(folder / 'bake.json', dense)
    times = np.arange(2 * (len(dense['frames']) - 1) + 1, dtype=float) / (2 * dense['fps'])
    height, rows = source_samples(g, b, profile, times)
    write(folder / 'source.json', dict(**receipt, normalized=fingerprint(folder / 'motion.json', folder),
                                       bind_pelvis_m=height, samples=rows))
    solve = rig.bake(document, binary, dense, request, height, [s['clearance_m'] for s in rows[::2]])
    write(folder / 'retarget.json', dict(schema='fms-clip-retarget/1', profile=request,
                                        rig=RIG, body=fingerprint(ATHLETE), notice=fingerprint(BODY_NOTICE),
                                        source=fingerprint(folder / 'source.json', folder),
                                        bake=fingerprint(folder / 'bake.json', folder),
                                        solve=solve, public_ready=False))
    document['asset']['extras'] = dict(diagnostic=dict(
        variation=variation, motion_sha256=sha(folder / 'motion.json'), source_clip=profile.clip,
        source_sha256=profile.pack.sha256, retarget_sha256=sha(folder / 'retarget.json'),
        motion_license='CC0-1.0', generation_state='diagnostic', public_ready=False))
    save(folder / 'diagnostic.glb', document, binary)
    report = inspect(folder, profile, rig, dense, solve, rows, times)
    print(folder, report['glb_sha256'], 'surface seam', report['loop_surface_m'],
          'strain', report['strain_pass'], 'contacts', report['supports'], flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    opts = parser.parse_args()
    build(opts.run, opts.variation)
    raise SystemExit(2)  # A diagnostic sample is not a qualified exercise.
