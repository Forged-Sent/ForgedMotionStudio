"""Build a two-dumbbell stride with both verified neutral shaft attachments."""

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from animation_recipe_archive import digest, package
from athlete_carry import (ATHLETE, DURATIONS, FPS, PACKET, PINS, STRIDE_M, VARIATION,
                           check_seconds, checked_consumers, read, run_folder)
from athlete_curl_ring import FADE_M, FLEXION_DEG, HALF_WIDTH_M, fit_shape, orient_digit
from carry_geometry import inspect
from carry_grip import CarryMount
from carry_loaded_geometry import inspect_transport
from carry_review import ARCHIVER, ARCHIVER_SHA, PARENT_ARCHIVER_SHA, browser_review
from hand_capabilities_validate import Clip, body, preservation, sha
from hand_grip_rig import HandRig
from hand_grip_study import EQUIPMENT, HANDHOLD, SkinRegions, run_path, verify as verify_grip, write_json
from hand_grip_transport import PalmAttachment
from hand_lab_export import add
from hand_mounted_grip import MountedGrip, apply_shapes, apply_weights, fixed_shape
from hand_skin_support import HandSkinSupport
from head_support_validate import convex_components, equipment_triangles
from heatsy_gltf import load, save
from locomotion import INTERVALS, StandingRig


PROFILE = 'fms-carry-stride/4'
PARENT = run_folder('carry-cycle005-review')
GRIP = run_path('named-grip-thumb-cycle007-review')
CONTACTS = ('palm', 'thumb', 'little')
INPUT_PINS = {
    PARENT/'recipe.json': '3afbc9464900925c71cd8d8ad4611c5025e9ab48e56a3f977d61124f54cbb1ae',
    PARENT/'carry.glb': 'da56fc9f4f498de26ae0a583c564d27add5c399001382046038f35830792b6b5',
    PARENT/'geometry.json': '0d786607d2f220706c60ef60e95fd3c14ea031a3448ea630e1d49b6d8a6f36e1',
    GRIP/'grip-review-receipt.json': 'c69499253a7bca2559fe9c31854570209b71342543714a775c18e8aac593bcb9',
}
SOURCES = ('studio/athlete_carry_loaded.py', 'studio/carry_loaded_geometry.py',
           'studio/hand_mounted_grip.py', 'studio/hand_thumb_contact.py',
           'studio/hand_index_pad_diagnostics.py', 'studio/hand_lab_export.py',
           'studio/athlete_curl_ring.py', 'studio/hand_hinge_skin.py', 'studio/hand_oriented_skin.py',
           'studio/hand_skin_support.py', 'studio/hand_reusable.py', 'studio/hand_reusable_export.py')


def source_records():
    for path, expected in INPUT_PINS.items():
        verify_file(dict(path=path.relative_to(ROOT).as_posix(), sha256=expected), ROOT)
    recipe = read(PARENT/'recipe.json')
    verify_recipe(recipe, VARIATION)
    motion = read(PARENT/'motion.json')
    if (not read(PARENT/'geometry.json')['cases']['carry']['gait_pass'] or
            verify_grip(GRIP.name)['status'] != 'PARTIAL'):
        raise ValueError('The saved planted stride and both neutral grip sources must verify')
    manifest = read(GRIP/'manifest.json')
    if motion['handhold_revision'] != HANDHOLD or manifest['handhold_revision'] != HANDHOLD:
        raise ValueError('Unexpected Handhold solver revision')
    files = (*INPUT_PINS, *PINS, PACKET, GRIP/'manifest.json', GRIP/'validation.json', GRIP/'poses.json',
             *(GRIP/f'{side.lower()}-neutral-candidate.glb' for side in ('L', 'R')),
             *(ROOT/path for path in SOURCES))
    records = {row['path']: row for row in motion['inputs'] + manifest['inputs']}
    # The planted parent predates semantic curl verification in the shared
    # packer. Bind both revisions explicitly. Only the new one runs here.
    if records.get(ARCHIVER) != dict(path=ARCHIVER, sha256=PARENT_ARCHIVER_SHA):
        raise ValueError('Unexpected archive tool in the planted stride')
    records[ARCHIVER] = dict(path=ARCHIVER, sha256=ARCHIVER_SHA)
    for item in records.values():
        verify_file(item, ROOT)
    records.update((row['path'], row) for row in map(fingerprint, files))
    return recipe, motion, list(records.values())


def profiles(control, skin, equipment, parts):
    """Read and independently calibrate the two individually measured seeds."""
    poses = read(GRIP/'poses.json')
    reviews = {item['id']: item for item in read(GRIP/'validation.json')['cases']}
    raw = Clip(*load(ATHLETE))
    grips, shapes, evidence = [], [], {}
    for side in ('L', 'R'):
        preset = side.lower() + '-neutral'
        name = preset + '-candidate'
        path = GRIP/(name + '.glb')
        fit, review = poses['cases'][preset], reviews[name]
        rig = HandRig.from_skin(raw, skin, side)
        if (fit['parent']['preset'] != 'NEUTRAL_CARRY' or fit['parent']['wrist'] != rig.wrist or
                not review['thumb_refinement_pass'] or review['technical_pass'] or
                review['glb_sha256'] != sha(path)):
            raise ValueError('The exact neutral partial-grip evidence differs on ' + side)
        asset = Clip(*load(path))
        np.testing.assert_array_equal(equipment_triangles(asset.gltf, asset.blob), equipment)
        if control.local(control.by_name[rig.wrist], 0.)[1] != asset.local(asset.by_name[rig.wrist], 0.)[1]:
            raise ValueError('The carry wrist local differs from its neutral grip source')
        patches = {pad: review['pads'][pad]['patch_faces'] for pad in CONTACTS}
        held = body(asset.gltf, asset.blob)
        half = fit['parent']['placement']['exposed_half_m']
        ring = Clip(orient_digit(asset, rig), asset.blob)
        support = HandSkinSupport(raw, held)
        (shape_doc, shape_binary, bake), patches, projection = fit_shape(
            asset, ring, held, support, rig, parts, half, patches)
        corrected = Clip(shape_doc, shape_binary)
        shape = fixed_shape(corrected)
        grip = MountedGrip.from_asset(corrected, skin, rig, 'Dumbbell', patches, half)
        grips.append(grip)
        shapes.append(shape)
        evidence[side] = dict(glb=fingerprint(path), preset='NEUTRAL_CARRY', hand=side, wrist=rig.wrist,
                              implement_node='Dumbbell.' + side, shaft_exposed_half_m=grip.exposed_half_m,
                              wrist_from_palm=grip.attachment.wrist_from_palm.tolist(),
                              palm_from_equipment=grip.attachment.palm_from_equipment.tolist(),
                              rotations_xyzw=grip.rotations, source_patch_faces=patches,
                              ring_support=dict(local_flexion_deg=FLEXION_DEG, width_m=HALF_WIDTH_M,
                                                fade_m=FADE_M, bake=bake, projection=projection,
                                                shape_sha256={key: digest(value.tobytes())
                                                              for key, value in shape.items()}))
    return grips, shapes, evidence


def retime(document, binary, times):
    """Change the stride clock with no interpolation or re-export of its poses."""
    (animation,) = document['animations']
    samplers = animation['samplers']
    if (len({sampler['input'] for sampler in samplers}) != 1 or
            any(sampler.get('interpolation', 'LINEAR') != 'LINEAR' for sampler in samplers) or
            document['accessors'][samplers[0]['input']]['count'] != len(times)):
        raise ValueError('Unexpected source stride key layout')
    clock = add(document, binary, times, 'SCALAR')
    for sampler in samplers:
        sampler['input'] = clock
    document['buffers'][0]['byteLength'] = len(binary)


def review_mounts(skin, grips, parent_motion):
    mounts = []
    for grip in grips:
        side = grip.rig.side
        source = parent_motion['mounts'][side]
        setup = dict(wrist_solution=source['wrist_solution'], fit=dict(exposed_half_m=grip.exposed_half_m))
        mounts.append(CarryMount(source['name'], grip.rig, SkinRegions(skin, grip.rig), grip.attachment, setup))
    return mounts


def build(run, seconds):
    seconds = check_seconds(seconds)
    _, motion, inputs = source_records()
    folder = run_folder(run)
    folder.mkdir(parents=True)
    original = Clip(*load(PARENT/'carry.glb'))
    skin = body(original.gltf, original.blob)
    equipment = equipment_triangles(*load(EQUIPMENT))
    parts = sorted(convex_components(equipment), key=lambda item: item['center'][0])
    grips, shapes, evidence = profiles(original, skin, equipment, parts)
    control_doc, control_bin = deepcopy(original.gltf), bytearray(original.blob)
    times = np.linspace(0., seconds, INTERVALS + 1, dtype='<f4')
    if seconds == motion['duration_s']:
        shutil.copyfile(PARENT/'carry.glb', folder/'control.glb')
    else:
        retime(control_doc, control_bin, times)
        save(folder/'control.glb', control_doc, control_bin)
    control = Clip(*load(folder/'control.glb'))
    document, binary = deepcopy(control.gltf), bytearray(control.blob)
    for grip in grips:
        grip.apply(document, control, evidence[grip.rig.side]['implement_node'])
    supported = apply_weights(document, binary, skin, grips)
    expected = apply_shapes(document, binary, supported, shapes)
    transfers = dict(schema='fms-neutral-grip-transport/2', handhold_revision=HANDHOLD,
                     gait_parent=fingerprint(PARENT/'carry.glb'), grip_pose=fingerprint(GRIP/'poses.json'),
                     grip_validation=fingerprint(GRIP/'validation.json'), implement=fingerprint(EQUIPMENT), sides=evidence)
    write_json(folder/'grip-transport.json', transfers)
    # The GLB embeds the motion digest. Bind this sibling by its name and
    # contents, leaving the run directory to the outer review recipe.
    motion.update(schema=PROFILE, duration_s=seconds, times_s=times.tolist(), inputs=inputs,
                  grip_transport=fingerprint(folder/'grip-transport.json', folder))
    for side, data in evidence.items():
        motion['mounts'][side].update(wrist_from_palm=data['wrist_from_palm'],
                                     palm_from_equipment=data['palm_from_equipment'],
                                     fit=dict(source=data['glb'], exposed_half_m=data['shaft_exposed_half_m']))
    write_json(folder/'motion.json', motion)
    document['asset']['extras']['diagnostic'].update(profile=PROFILE, motion_sha256=sha(folder/'motion.json'))
    path = folder/'carry.glb'
    save(path, document, binary)
    candidate = Clip(*load(path))
    preservation(body(candidate.gltf, candidate.blob), expected)
    if candidate.gltf['animations'] != control.gltf['animations'] or not candidate.blob.startswith(control.blob):
        raise ValueError('The existing animation keys or binary blocks changed')

    mounts = review_mounts(supported, grips, motion)
    old_mounts = [
        CarryMount(mount.name, mount.rig, SkinRegions(skin, mount.rig),
                   parent_attachment(control, mount), mount.setup)
        for mount in mounts
    ]
    cases, samples, geometry = [], [], {}
    probes = (0, 25, 50, 75, 100, 125, 150, 175, 200)
    for name, asset, attached, data, probe_ids in (
        ('carry', candidate, mounts, expected, probes), ('control', control, old_mounts, skin, probes[::2]),
    ):
        standing_doc = deepcopy(asset.gltf)
        standing_doc.pop('animations')
        rig = StandingRig(Clip(standing_doc, asset.blob), data)
        report, rows = inspect(folder, folder/(name + '.glb'), rig, attached, parts, STRIDE_M, True, probe_ids)
        item = dict(id=name, glb=name + '.glb', sha256=report['glb_sha256'])
        cases.append(item)
        samples.append({**item, 'samples': rows})
        geometry[name] = report
    candidate_report = geometry['carry']
    ref = geometry['control']
    for key in ('support', 'root_translation_m', 'max_ground_gap_m', 'floor_minimum_m', 'gait_pass', 'lower_shape_pass'):
        if candidate_report[key] != ref[key]:
            raise ValueError('Grip transfer changed the matched support or lower-body measurement: ' + key)
    transport = inspect_transport(candidate, control, mounts, grips, shapes, parts, candidate_report)
    candidate_report['contact_pass'] &= all(entry['passed'] for entry in transport['sides'].values())
    write_json(folder/'geometry.json', dict(
        schema='fms-carry-geometry/1', profile=PROFILE, variation=VARIATION, motion_sha256=sha(folder/'motion.json'),
        cases=geometry, grip_transport=transport, human_movement='pending', appearance='pending', public_ready=False))
    plan = dict(schema='fms-animation-capture/1', variation=VARIATION, cases=cases, duration_s=seconds,
                fps=FPS, travel_m=STRIDE_M, root='root', equipment={m.name: m.rig.wrist for m in mounts},
                capture_times=[i*seconds/4 for i in range(4)], playback='relative-repeat')
    write_json(folder/'capture-plan.json', plan)
    write_json(folder/'parity-samples.json', dict(plan_sha256=sha(folder/'capture-plan.json'), cases=samples))

    shutil.copytree(PARENT/'licenses', folder/'licenses')
    (folder/'ATTRIBUTION.md').write_bytes((PARENT/'ATTRIBUTION.md').read_bytes() + (
        '\nThe neutral shaft attachments and thumb-web support derive from the two pinned MPFB static '
        'grips with the Handhold MIT seed. Each ring finger uses the same rounded hinge as the earlier '
        'right-arm lift, baked at its fixed angles into sparse hand attributes. The original walking poses, '
        'neutral wrists and arm transforms are preserved. See grip-transport.json for both cases.\n'
    ).encode('utf-8'))
    for item in inputs:
        verify_file(item, ROOT)
    return folder


def parent_attachment(control, mount):
    world = control.world(0.)
    wrist = world[control.by_name[mount.rig.wrist]]
    return PalmAttachment.bind(wrist, wrist, world[control.by_name[mount.name]])


def seal(run):
    folder = run_folder(run)
    recipe, _, inputs = source_records()
    motion = read(folder/'motion.json')
    attachment = folder/'grip-transport.json'
    if motion['inputs'] != inputs or motion['grip_transport'] != fingerprint(attachment, folder):
        raise ValueError('The loaded stride inputs or grip transport changed before sealing')
    plan = read(folder/'capture-plan.json')
    records = checked_consumers(folder, plan)
    browser = read(folder/'browser.json')
    geometry = read(folder/'geometry.json')
    case = geometry['cases']['carry']
    if (geometry['motion_sha256'] != sha(folder/'motion.json') or
            geometry['profile'] != PROFILE or motion['schema'] != PROFILE or
            any(geometry['cases'][item['id']]['glb_sha256'] != item['sha256'] for item in plan['cases']) or
            plan['duration_s'] != motion['duration_s'] or case['samples'] != 2 * INTERVALS + 1):
        raise ValueError('The loaded carry reports describe different output')
    if set(browser['videos']) != {'side', 'front'}:
        raise ValueError('Expected both recorded carry cameras')
    outputs = {'glb': fingerprint(folder/'carry.glb')}
    for key, item in browser['videos'].items():
        duration = plan['duration_s']
        if item['frames'] != round(duration * FPS) or item['fps'] != FPS or item['duration_s'] != duration:
            raise ValueError('A carry recording differs from the exported frame clock')
        verify_file(dict(path=item['file'], sha256=item['sha256']), folder)
        outputs['loop' if key == 'side' else 'front_loop'] = fingerprint(folder/item['file'])
    verify_file(browser['poster'], folder)
    outputs['poster'] = fingerprint(folder/browser['poster']['path'])
    recipe['outputs'] = outputs
    recipe['motion'].update(source=fingerprint(folder/'motion.json'), duration_s=motion['duration_s'])
    recipe['equipment_contact']['status'] = 'PARTIAL' if case['contact_pass'] else 'BLOCKED'
    recipe['equipment_contact']['evidence'].update(geometry=fingerprint(folder/'geometry.json'),
                                                  attachments=fingerprint(attachment))
    recipe['source_rights']['evidence'].update(attribution=fingerprint(folder/'ATTRIBUTION.md'),
        **{path.stem: fingerprint(path) for path in sorted((folder/'licenses').iterdir())})
    recipe['review'].update(engineering='PARTIAL' if all(
        case[key] for key in ('gait_pass', 'mount_pass', 'lower_shape_pass', 'upper_shape_pass', 'contact_pass')
    ) else 'BLOCKED', scope='One traveling stride with measured foot support and two mounted neutral grips.')
    recipe['review']['evidence'].update(
        **{name: fingerprint(folder/name) for name in records},
        camera_plan=fingerprint(folder/'capture-plan.json'), gait_control=fingerprint(folder/'control.glb'),
        grip_seed=fingerprint(GRIP/'poses.json'), grip_receipt=fingerprint(GRIP/'grip-review-receipt.json'),
        grip_validation=fingerprint(GRIP/'validation.json'))
    path = folder/'recipe.json'
    write_json(path, recipe)
    archive = package(path, VARIATION)
    browser_review(archive, digest(archive))
    with (folder/'review.zip').open('xb') as output:
        output.write(archive)
    receipt = dict(run=run, variation=VARIATION, archive_sha256=digest(archive), recipe_sha256=sha(path),
                   engineering=recipe['review']['engineering'], contact=recipe['equipment_contact']['status'],
                   public_ready=False)
    write_json(folder/'review-receipt.json', receipt)
    return receipt


def generate(run, seconds):
    print('Retargeting the neutral grip sources and checking the unchanged walking poses', flush=True)
    folder = build(run, seconds)
    env = dict(os.environ)
    ffmpeg = Path('C:/ffmpeg/bin')
    if not shutil.which('ffmpeg') and (ffmpeg/'ffmpeg.exe').is_file():
        env['PATH'] = str(ffmpeg) + os.pathsep + env.get('PATH', '')
    blender = ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
    commands = (
        ('Checking glTF', ['node', 'studio/validate_gltf.mjs', str((folder/'carry.glb').relative_to(ROOT))]),
        ('Checking matched control glTF', ['node', 'studio/validate_gltf.mjs', str((folder/'control.glb').relative_to(ROOT))]),
        ('Reopening in Blender', [str(blender), '-b', '--factory-startup', '--python-exit-code', '1',
                                  '-P', 'studio/carry_native.py', '--', run]),
        ('Recording front and side in Chromium', ['node', 'studio/carry_capture.mjs', run]),
    )
    with (folder/'tools.log').open('x', encoding='utf-8') as stream:
        for stage, command in commands:
            print(stage, flush=True)
            print(command, file=stream, flush=True)
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=600)
            if result.returncode:
                raise ValueError(f'{stage} failed. See {folder.relative_to(ROOT)}/tools.log')
    print('Verifying and packaging the stride and grip measurements', flush=True)
    return seal(run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--seconds', type=float, choices=DURATIONS, default=DURATIONS[0])
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--seal', action='store_true')
    action.add_argument('--generate', action='store_true')
    args = parser.parse_args()
    if args.generate or args.seal:
        result = generate(args.run, args.seconds) if args.generate else seal(args.run)
        print(json.dumps(result))
    else:
        build(args.run, args.seconds)
    raise SystemExit(2)


if __name__ == '__main__':
    main()
