"""Rebuild blocked carry derivatives. Neither a recipe nor a Studio worker."""

import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_carry import PACKET, VARIATION, run_folder
from athlete_grip_reference import read, skin_primitive
from carry_geometry import expected_pose
from carry_grip_audit import open_study
from carry_grip_stride import BLOCKS, SIDES, TOOL, clocks, reopen, study_folder
import carry_leg
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_lab_export import add
from heatsy_gltf import load, save
from motion_clip_corrective import operators_at
from motion_clip_leg_review import read_fit
from motion_clips import encoded, write
from squat_portable import require


PARENTS = {
    'standard': 'bf1dd88cc0c4568c5834d68d3ad8e517edd3091ff35fd283155fe8fefc653ab9',
    'short': 'adbd7b349fa1084b1b58d739af1d6a9aa7a84ed31e6ec858302b797e05aed923',
}
FIT_SHA = 'b3a82c56861d00341a9f167d8adc2ec93484b641f447553fdd51a2cee7c9a85e'
PROFILE = 'fms-carry-leg-study/1'


def directory(run):
    path = run_folder(run)
    require(run.startswith('carry-leg-') and path.resolve() == path, 'Expected a local carry-leg-* study')
    return path


def parent(lane):
    folder = study_folder('carry-grip-g7b-' + lane)
    context = open_study(folder, PARENTS[lane])
    require(context.lane == lane, 'Wrong calibration stride')
    clip, data = reopen(folder / 'carry.glb', context)
    return SimpleNamespace(folder=folder, context=context, clip=clip, data=data,
                           skin=body(clip.gltf, clip.blob), digest=sha(folder / 'carry.glb'))


def calibrate(run):
    folder = directory(run)
    require(not folder.exists(), 'Expected a fresh calibration')
    source = parent('standard')
    times = clocks(source.clip)[0][::4]  # every other packed key
    operators = operators_at(source.clip, source.skin, times)
    fields = carry_leg.fit(source.skin, operators)
    carry_leg.apply(source.skin, fields)
    record = dict(schema='fms-carry-leg-fit/1', study_sha256=PARENTS['standard'],
                  step_keys=2, fields=fields, **BLOCKS)
    require(sha256(encoded(record) + b'\n').hexdigest() == FIT_SHA, 'Unregistered carry calibration')
    folder.mkdir()
    write(folder / 'fit.json', record)
    print(run, 'BLOCKED', len(times), 'poses', FIT_SHA)


def derivative(source, fields):
    revised = carry_leg.apply(source.skin, fields)
    doc, blob = deepcopy(source.clip.gltf), bytearray(source.clip.blob)
    # Append one accessor. Both earlier binaries, the hand targets, both
    # implements and every local animation channel stay intact.
    weights = revised['attributes']['WEIGHTS_0']
    skin_primitive(doc)[2]['attributes']['WEIGHTS_0'] = add(doc, blob, weights, 'VEC4')
    doc['buffers'][0]['byteLength'] = len(blob)
    meta = doc['asset']['extras']['diagnostic']
    meta.update(profile=PROFILE, leg_fit_sha256=FIT_SHA, grip_glb_sha256=source.digest,
                held_out=source.context.lane == 'short', **BLOCKS)
    return doc, blob, revised


def verify(path, expected):
    doc, blob, revised = expected
    g, b = load(path)
    require(encoded(g) == encoded(doc) and b == blob, 'Unexpected carry derivative')
    skin = body(g, b)
    preservation(skin, revised)
    return Clip(g, b), static_morphed_body(g, b, skin)


def receipt(source, folder, data):
    lane = source.context.lane
    revised = data['attributes']['WEIGHTS_0']
    changed = (revised != source.skin['attributes']['WEIGHTS_0']).any(axis=1)
    tools = [Path(__file__), Path(carry_leg.__file__), PACKET,
             *(ROOT / 'studio' / name for name in ('motion_clip_flank.py', 'motion_clip_surface.py',
                                                   'motion_clip_corrective.py', 'hand_lab_export.py'))]
    return dict(schema=PROFILE, lane=lane, variation=VARIATION, held_out=lane == 'short',
                grip_study_sha256=PARENTS[lane], parent_sha256=source.digest, fit_sha256=FIT_SHA,
                weights_sha256=sha256(revised.tobytes()).hexdigest(), changed_rows=int(changed.sum()),
                tools=[fingerprint(t) for t in tools], rights=source.context.rights,
                files=[fingerprint(folder / name, folder) for name in
                       ('carry.glb', 'capture-plan.json', 'parity-samples.json')], **BLOCKS)


def capture(source, folder, clip, data):
    """Use the parent's exact camera plan and probe times with fresh CPU surfaces."""
    plan = read(source.folder / 'capture-plan.json')
    prior, = read(source.folder / 'parity-samples.json')['cases']
    item, = plan['cases']
    require(item['sha256'] == source.digest == prior['sha256'], 'Wrong parent parity plan')
    item['sha256'] = sha(folder / 'carry.glb')
    mounts = [SimpleNamespace(name=TOOL[s], rig=source.context.grips[s].rig) for s in SIDES]
    tools = np.unique(source.context.fx.shaft.faces.reshape(-1, 3), axis=0)
    samples = []
    for i, probe in enumerate(prior['samples']):
        t = probe['time']
        world = clip.world(t)
        samples.append(expected_pose(folder, 'carry', i, t, posed_vertices(data, world),
                                     clip, world, mounts, tools))
    write(folder / 'capture-plan.json', plan)
    write(folder / 'parity-samples.json', dict(plan_sha256=sha(folder / 'capture-plan.json'),
                                               cases=[dict(item, samples=samples)]))


def build(run, lane, fit):
    folder = directory(run)
    require(not folder.exists(), 'Expected a fresh carry study')
    source = parent(lane)
    fields = read_fit(directory(fit) / 'fit.json', FIT_SHA)['fields']
    expected = derivative(source, fields)
    folder.mkdir()
    for name, digest in source.context.rights.items():
        verify_file(dict(path=name, sha256=digest), source.folder)
        (folder / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source.folder / name, folder / name)
    path = folder / 'carry.glb'
    save(path, *expected[:2])
    clip, data = verify(path, expected)
    capture(source, folder, clip, data)
    write(folder / 'study.json', receipt(source, folder, data))
    print(run, 'BLOCKED', sha(path), 'study', sha(folder / 'study.json'))


def open_export(run, digest, fit):
    folder = directory(run)
    verify_file(dict(path='study.json', sha256=digest), folder)
    record = read(folder / 'study.json')
    source = parent(record['lane'])
    fields = read_fit(directory(fit) / 'fit.json', FIT_SHA)['fields']
    clip, data = verify(folder / 'carry.glb', derivative(source, fields))
    require(encoded(receipt(source, folder, data)) + b'\n' == (folder / 'study.json').read_bytes(),
            'Changed carry study')
    for name, pin in source.context.rights.items():
        verify_file(dict(path=name, sha256=pin), folder)
    return source, clip, data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('calibrate').add_argument('run')
    export = commands.add_parser('export')
    export.add_argument('run')
    export.add_argument('lane', choices=PARENTS)
    export.add_argument('--fit', required=True)
    args = parser.parse_args()
    if args.action == 'calibrate':
        calibrate(args.run)
    else:
        build(args.run, args.lane, args.fit)
    raise SystemExit(2)
