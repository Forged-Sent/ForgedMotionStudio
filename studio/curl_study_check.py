"""Offline replay of the sealed Cycle 013 curl. Never runs in the ZIP receiver."""
import argparse
from pathlib import Path
import subprocess

import numpy as np

from animation_recipe import ROOT, verify_file
from animation_recipe_archive import CURL, MAX_BYTES, digest, read_members
from athlete_grip_reference import fixture
from curl_review import PADS, verify_curl
from exercise_journey_check import decode, publish_readback
from hand_equipment_grip import proper
from hand_grip_study import PARTS, bounded_surface_gap
from hand_lab_validate import LabClip
from hand_shaft_contact import ShaftWall
from hand_thumb_contact import solid_entry_faces
from squat_portable import encoded, fields, json_record, require


MODEL = 'b74993cdfb00195348b35122c0a225789e5f5ff3e74207adf8488d786e588dd7'
# SHA-256 of the ordered raw-frame hashes, independent of the PNG input hashes.
DECODED = '3c1f18aede5eb735fcffc37b616be905fcd7b094ca5f6f093ebc701a703c2861'


def measure(model, motion, geometry):
    """Recompute each patch from the skinned triangles and the GLB implement."""
    fx = fixture()
    clip = model.clip
    fx.shaft.check_mesh(clip, 'Dumbbell')
    wall = ShaftWall.from_grip(fx.shaft)
    tri = model.data['tri']
    require(np.array_equal(tri, fx.regions.tri), 'Unexpected skin topology')
    tool, wrist = clip.by_name['Dumbbell'], clip.by_name['wrist.R']
    require(clip.parent[tool] == wrist, 'Changed equipment attachment')
    primary = {i/64 for i in range(129)} | {i/30 for i in range(1, 60, 2)}
    between = {i/256 for i in range(513)} - primary
    video = {i/24 for i in range(48)}
    rows = {r['time_s']: r for r in geometry['measurements']}
    require(rows.keys() == primary and len(geometry['measurements']) == len(primary), 'Incomplete curl clock')
    samples, shared = [], {}
    for time in sorted(primary | between | video):
        world, skin = clip.world(time), model.posed(time)
        pose, joint = proper(world[tool]), proper(world[wrist])
        error = float(abs(joint @ motion['wrist_from_equipment'] - pose).max())
        require(error < 1e-5, f'Wrist mount moved at {time} s')
        pads = wall.pads(skin, fx.regions, pose)
        require(pads.keys() == PADS and all(p['passed'] for p in pads.values()), f'Lost contact at {time} s')
        for name, pad in pads.items():
            faces = set(pad['patch_faces'])
            shared[name] = shared.get(name, faces) & faces
        local = (skin - pose[:3, 3]) @ pose[:3, :3]
        gaps = {}
        for name, part in zip(PARTS, fx.shaft.parts, strict=True):
            gaps[name] = bounded_surface_gap(local[tri], part['triangles'])
            require(gaps[name] > 0 and not solid_entry_faces(local, tri, part), f'Entry into {name} at {time} s')
        if time in primary:
            row = rows[time]
            fields(row, pads=pads, dumbbell_m=pose[:3, 3].tolist(), wrist_m=joint[:3, 3].tolist(),
                   mount_error=error, shaft_exact_clearance_m=gaps['shaft'],
                   head_clearance_m={k: v for k, v in gaps.items() if k != 'shaft'})
        samples.append(dict(time_s=time, recorded=time in video, measured=time in primary,
                            pads_sha256=digest(encoded(pads)), gaps_m=gaps, mount_error=error))
    require(all(len(ids) >= 3 for ids in shared.values()), 'Insufficient shared faces')
    return dict(measured=len(primary), between=len(between), recorded=len(video), distinct=len(samples),
                shared={k: sorted(v) for k, v in shared.items()}, samples=samples)


def verify(path, expected, out):
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    recipe, files = read_members(data, CURL, expected)
    geometry, _, recording = verify_curl(recipe, files)
    fields(recipe['outputs']['glb'], sha256=MODEL)
    motion = json_record(files[recipe['motion']['source']['path']])
    for item in motion['inputs']:
        verify_file(item, ROOT)
    out.mkdir()
    # No incoming path controls a write. The validator writes beside its copy.
    model, video = out/'wrist-mounted.glb', out/'quick-peek.mp4'
    for role, target in (('glb', model), ('loop', video)):
        with target.open('xb') as stream:
            stream.write(files[recipe['outputs'][role]['path']])
    subprocess.run(['node', 'studio/validate_gltf.mjs', str(model)], cwd=ROOT, check=True)
    schema = json_record(Path(str(model) + '.gltf.json').read_bytes())
    fields(schema, glb_sha256=MODEL, status='PASS')
    fields(schema['issues'], numErrors=0)
    frames = decode(video, recording['fps'], recording['frames'])
    require(digest(encoded(frames)) == DECODED and frames[0] == frames[-1] and
            len(set(frames)) == recording['distinct_decoded_frames'], 'Decoded curl frame sequence differs')
    poses = measure(LabClip(model), motion, geometry)
    publish_readback(out, dict(status='PASS', scope='Cycle 013 exported pad, clearance and recording replay',
                               engineering='BLOCKED', public_ready=False, archive_sha256=expected,
                               inputs=len({item['path'] for item in motion['inputs']}), glb_sha256=MODEL,
                               warnings=schema['issues']['numWarnings'], video_sha256=recording['sha256'],
                               decoded_sha256=frames, **poses))
    print(f"PASS · {poses['distinct']} poses · {len(frames)} frames · Engineering BLOCKED")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('out', type=Path, help='A new readback directory')
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args()
    verify(args.zip, args.sha256, args.out.resolve())
