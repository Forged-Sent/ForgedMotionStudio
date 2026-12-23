"""Transport the sealed neutral hands on two pinned Walk derivatives. No exercise recipe."""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_carry import FPS, PINS, SOURCE, SOURCE_NOTICE, VARIATION, run_folder
from athlete_carry_grip_holdout import ARCHIVE, ARCHIVE_SHA256, frozen_grips, source_evidence, source_scene
from athlete_carry_grip_station import SIDES, TOOL, apply_grips
from athlete_grip_reference import CARRY, read
from carry_geometry import expected_pose
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_grip_study import write_json
from heatsy_gltf import load, save
from locomotion import INTERVALS

PROFILE = 'fms-carry-grip-stride/1'
DURATION = 1.6
BLOCKS = dict(engineering='BLOCKED', loaded_gait='BLOCKED', human_movement='PENDING',
              anatomy='PENDING', appearance='PENDING', redistribution='BLOCKED', public_ready=False)


@dataclass(frozen=True)
class Stride:
    directory: Path
    distance: float
    glb: str
    geometry: str


STRIDES = {
    'standard': Stride(CARRY, 1.12,
                       '477b8ad45b1563b1ea0cb88f480c2dc4313fa769a0a8747cfe06be40a93982a2',
                       'df32fb359a6e0029f88f8889fb3509ac26b53ea598dc234c898d06a8bb2244b2'),
    'short': Stride(run_folder('carry-cycle010-short-stride'), .98,
                    '539556e5edc13ebcebd8cc4b15a3292c6bb7a18dd65c08e8a42c4026b1c03de3',
                    '6a42b720ad086560a8d58bd780a8be2855503d283f5ca3be21a7fc8ddacb3fb4'),
}
RING = run_folder('carry-cycle010-ring') / 'carry.glb'
RING_SHA = 'bac9d5744d90bb1f3af9bf397294a4669fedf891c52444d40ae6908808b13b1a'


def study_folder(run):
    folder = run_folder(run)
    if not run.startswith('carry-grip-') or folder.is_symlink() or folder.is_junction():
        raise ValueError('Expected a local carry-grip-* study')
    return folder


def clocks(clip):
    """Keep packed knots, real interval midpoints, prior held poses and fresh offset probes."""
    keys = np.asarray(clip.tracks[clip.by_name['root']]['translation'][0], float)
    grid = np.sort(np.r_[keys, (keys[:-1] + keys[1:]) / 2])
    offsets = np.r_[.413, 1.383, np.random.default_rng(71216).uniform(0., DURATION, 31)]
    return grid, offsets


def check_tracks(clip, lane):
    """A child channel would silently override a registered digit, mount or wrist."""
    expected = {'root': {'rotation', 'translation'}, 'spine05': {'rotation'}}
    expected.update({bone + '.' + side: {'rotation'} for side in SIDES
                     for bone in ('foot', 'lowerleg01', 'upperleg01')})
    actual = {clip.nodes[i]['name']: set(channels) for i, channels in clip.tracks.items()}
    if actual != expected:
        raise ValueError('Only the frozen root, torso and leg tracks may animate')
    # The short control was sampled from the packed endpoint of the longer
    # stride. Seventeen float32 knots differ. Never substitute the other clock.
    end = DURATION if lane == 'standard' else float(np.float32(DURATION))
    keys = np.linspace(0., end, INTERVALS + 1, dtype='<f4')
    if any(not np.array_equal(track[0], keys) for channels in clip.tracks.values()
           for track in channels.values()):
        raise ValueError('Unexpected packed stride clock')


def source(lane):
    stride = STRIDES[lane]
    manifest, anchor, inputs = source_evidence()
    pins = {stride.directory / 'carry.glb': stride.glb, stride.directory / 'geometry.json': stride.geometry,
            SOURCE: PINS[SOURCE], SOURCE_NOTICE: PINS[SOURCE_NOTICE]}
    if lane == 'short':
        pins[RING] = RING_SHA
    for path, digest in pins.items():
        verify_file(dict(path=path.relative_to(ROOT).as_posix(), sha256=digest), ROOT)
    parent = Clip(*load(stride.directory / 'carry.glb'))
    check_tracks(parent, lane)
    diag = parent.gltf['asset']['extras']['diagnostic']
    historical = read(stride.directory / 'geometry.json')
    if lane == 'short':
        if diag['parent_glb_sha256'] != RING_SHA or historical['status'] != 'BLOCKED':
            raise ValueError('Wrong short-stride control')
        geometry = historical['geometry']
    else:
        geometry = historical['cases']['carry']
    if (diag['variation'] != VARIATION or diag['stride_m'] != stride.distance or diag['public_ready'] is not False
            or geometry['glb_sha256'] != stride.glb or geometry['gait_pass'] is not True
            or geometry['lower_shape_pass'] is not False or geometry['samples'] != 2 * INTERVALS + 1):
        raise ValueError('Expected the pinned support control with failed lower deformation')
    fx = source_scene(inputs)
    normalized = read(CARRY / 'motion.json')['source_normalized']
    verify_file(normalized, ROOT)
    inputs.append(normalized)
    donor, grips = frozen_grips(anchor, fx)
    preservation(body(parent.gltf, parent.blob), fx.carry.data)
    for side in SIDES:
        fx.shaft.check_mesh(parent, TOOL[side])
    for path in (*pins, Path(__file__), ARCHIVE / 'poses.json', ROOT / 'studio/carry_geometry.py',
                 ROOT / 'studio/hand_contact_alignment.py', ROOT / 'studio/carry_native.py',
                 ROOT / 'studio/carry_capture.mjs', ROOT / 'studio/animation_preview.js'):
        record = fingerprint(path)
        if record not in inputs:
            inputs.append(record)
    return SimpleNamespace(lane=lane, stride=stride, parent=parent, fx=fx, grips=grips, donor=donor,
                           rights=manifest['rights_files'], inputs=inputs, history=geometry)


def transport(context):
    """Apply the station's bind fields once, preserving every animated local and its sampler."""
    parent = context.parent
    base = deepcopy(parent.gltf)
    animation = base.pop('animations')
    doc, binary, expected = apply_grips(base, parent.blob, context.fx.carry.data,
                                        context.grips, context.fx.support)
    doc['animations'] = animation
    doc['asset']['extras']['diagnostic'] = dict(
        profile=PROFILE, variation=VARIATION, parent_glb_sha256=context.stride.glb,
        grip_manifest_sha256=ARCHIVE_SHA256, stride_m=context.stride.distance,
        playback='relative-repeat', source_clip='Walk', source_sha256=PINS[SOURCE], **BLOCKS)
    return doc, binary, expected


def reopen(path, context):
    """Reconstruct the exact derivative before reading data from it, including unused channels."""
    expected, binary, skin = transport(context)
    doc, blob = load(path)
    if (json.dumps(doc, allow_nan=False) != json.dumps(expected, allow_nan=False)
            or blob != binary or not blob.startswith(context.parent.blob)):
        raise ValueError('Stride differs from the sealed hand transport or original payload')
    clip = Clip(doc, blob)
    preservation(body(doc, blob), skin)
    return clip, static_morphed_body(doc, blob, skin)


def build(run, lane):
    folder = study_folder(run)
    context = source(lane)
    doc, binary, _ = transport(context)
    folder.mkdir()
    for name, digest in context.rights.items():
        verify_file(dict(path=name, sha256=digest), ARCHIVE)
        (folder / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ARCHIVE / name, folder / name)
    path = folder / 'carry.glb'
    save(path, doc, binary)
    candidate, data = reopen(path, context)
    item = dict(id='carry', glb=path.name, sha256=sha(path))
    mounts = [SimpleNamespace(name=TOOL[s], rig=context.grips[s].rig) for s in SIDES]
    equipment = np.unique(context.fx.shaft.faces.reshape(-1, 3), axis=0)
    grid, offsets = clocks(candidate)
    times = np.sort(np.r_[grid[::10], grid[5::20], offsets[:10]])
    samples = []
    for i, t in enumerate(times):
        world = candidate.world(t)
        samples.append(expected_pose(folder, 'carry', i, float(t), posed_vertices(data, world),
                                     candidate, world, mounts, equipment))
    plan = dict(schema='fms-animation-capture/1', variation=VARIATION, cases=[item], duration_s=DURATION,
                fps=FPS, travel_m=context.stride.distance, root='root', playback='relative-repeat',
                equipment={m.name: m.rig.wrist for m in mounts}, capture_times=[i * DURATION / 4 for i in range(4)])
    write_json(folder / 'capture-plan.json', plan)
    write_json(folder / 'parity-samples.json', dict(plan_sha256=sha(folder / 'capture-plan.json'),
                                                    cases=[dict(item, samples=samples)]))
    receipt = dict(schema=PROFILE, lane=lane, variation=VARIATION, parent_sha256=context.stride.glb,
                   grip_manifest_sha256=ARCHIVE_SHA256, inputs=context.inputs, rights=context.rights,
                   files=[fingerprint(folder / name, folder) for name in
                          ('carry.glb', 'capture-plan.json', 'parity-samples.json')], **BLOCKS)
    write_json(folder / 'study.json', receipt)
    print(run, 'BLOCKED', item['sha256'], 'study', sha(folder / 'study.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('lane', choices=STRIDES)
    args = parser.parse_args()
    build(args.run, args.lane)
    raise SystemExit(2)
