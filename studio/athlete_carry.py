"""Build a relative-repeat two-dumbbell carry diagnostic from the CC0 Walk clip."""

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np

from animation_recipe import ROOT, SCHEMA, fingerprint, verify_file, verify_recipe
from animation_recipe_archive import digest, package
from carry_geometry import TOLERANCE_M, inspect
from carry_grip import attach_dumbbells, solve_mounts
from hand_capabilities_validate import Clip, body, sha
from hand_grip_study import EQUIPMENT, HANDHOLD, NOTICE, write_json
from heatsy_gltf import load, save
from locomotion import INTERVALS, StandingRig, WalkSource, cycle_tracks, write_tracks


VARIATION = 'farmers-carry-two-dumbbells'
OUTPUTS = ROOT/'outputs/animation-recipes'
SOURCE = ROOT/'motions/cc0/mesh2motion/human-base-animations.glb'
SOURCE_NOTICE = SOURCE.with_name('LICENSE-CC0.md')
SOURCE_CLIP = 'Walk'
ATHLETE = ROOT/'outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb'
GRIP_POSES = ROOT/'outputs/hand-capabilities/named-grip-cycle002-final/poses.json'
GRIP_RECEIPT = GRIP_POSES.with_name('grip-review-receipt.json')
PACKET = ROOT/'reference-library/packets'/f'{VARIATION}.md'
PROFILE = 'fms-carry-stride/1'
FPS = 25
STRIDE_M = 1.12
HIP_OFFSET_M = -.025
DURATIONS = (1.6, 2.)
PINS = {
    SOURCE: '406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c',
    SOURCE_NOTICE: '52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f',
    ATHLETE: '3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da',
    GRIP_POSES: '02f12caa474de83a95769ded3cfcb8bff1d3b114b03323613b7ad4c32dc6be70',
    GRIP_RECEIPT: '2dcfa360d3b67cf650ca129f13c118e7aa0dcfd09e02e3202e1dcf6bf59ad714',
    EQUIPMENT: 'eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d',
    NOTICE: 'f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563',
    ROOT/'studio/licenses/MPFB-ASSETS-CC0.md': 'f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c',
}
TOOLS = (
    'studio/athlete_carry.py', 'studio/locomotion.py', 'studio/carry_grip.py',
    'studio/carry_geometry.py', 'studio/animation_preview.js', 'studio/animation_authoring.html',
    'studio/carry_capture.mjs', 'studio/carry_native.py', 'studio/validate_gltf.mjs',
    'studio/animation_recipe.py', 'studio/animation_recipe_archive.py',
    'studio/hand_grip_rig.py', 'studio/hand_grip_study.py', 'studio/head_support_validate.py',
    'studio/hand_transverse_grip.py', 'pipeline/motion.py', 'pipeline/qa_glb.py', 'package-lock.json',
)


def read(path):
    return json.loads(path.read_bytes())


def run_folder(run):
    if not isinstance(run, str) or not re.fullmatch(r'carry-[a-z0-9]+(?:-[a-z0-9]+)*', run) or len(run) > 70:
        raise ValueError('Expected a fresh carry-* run name')
    return OUTPUTS/run


def check_seconds(seconds):
    if type(seconds) not in (int, float) or seconds not in DURATIONS:
        raise ValueError('Choose a 1.6- or 2-second stride')
    return float(seconds)


def build(run, seconds):
    seconds = check_seconds(seconds)
    inputs = [fingerprint(path) for path in (*PINS, PACKET, *(ROOT/path for path in TOOLS))]
    if any(row['sha256'] != PINS.get(ROOT/row['path'], row['sha256']) for row in inputs):
        raise ValueError('A carry model, grip pose, input motion or license pin changed')
    folder = run_folder(run)
    folder.mkdir(parents=True)
    raw = Clip(*load(ATHLETE))
    data = body(raw.gltf, raw.blob)
    implement = load(EQUIPMENT)
    base, mounts, parts = solve_mounts(raw, data, read(GRIP_POSES), implement)
    standing = StandingRig(Clip(base, raw.blob), data)
    binary = attach_dumbbells(base, raw.blob, *implement, mounts, raw.by_name)
    source = WalkSource.from_clip(SOURCE, SOURCE_CLIP, *load(SOURCE))
    write_json(folder/'source-walk.json', source.normalized)
    times = np.linspace(0., seconds, INTERVALS+1, dtype='<f4')
    cases, expected, reports = [], [], {}
    for locked, label in ((True, 'carry'), (False, 'control')):
        document, out = deepcopy(base), bytearray(binary)
        tracks, _ = cycle_tracks(standing, source, STRIDE_M, HIP_OFFSET_M, locked=locked)
        if locked:
            motion = dict(schema=PROFILE, variation=VARIATION, duration_s=seconds,
                          source_asset=fingerprint(SOURCE), source_clip=SOURCE_CLIP,
                          source_clip_duration_s=source.duration_s, source_license='CC0-1.0',
                          source_normalized=fingerprint(folder/'source-walk.json'), source_stride_estimate_m=source.stride_m,
                          derived_track='Mesh2Motion gait with native MPFB two-link support',
                          playback='relative-repeat', travel_per_stride_m=[0., 0., STRIDE_M],
                          stride_count=1, hip_offset_m=HIP_OFFSET_M, times_s=times.tolist(),
                          tracks=[dict(joint=document['nodes'][node]['name'], type=channel,
                                       values=np.asarray(values, '<f4').tolist())
                                  for (node, channel), values in tracks.items()],
                          mounts={item.rig.side: dict(wrist=item.rig.wrist, name=item.name,
                                     wrist_from_palm=item.attachment.wrist_from_palm.tolist(),
                                     palm_from_equipment=item.attachment.palm_from_equipment.tolist(), **item.setup)
                                  for item in mounts},
                          handhold_revision=HANDHOLD, inputs=inputs, public_ready=False)
            write_json(folder/'motion.json', motion)
        document['asset'].setdefault('extras', {})['diagnostic'] = dict(
            variation=VARIATION, playback='relative-repeat', stance_locked=locked,
            source_sha256=PINS[SOURCE], source_clip=SOURCE_CLIP, stride_m=STRIDE_M,
            motion_sha256=sha(folder/'motion.json') if locked else None, public_ready=False)
        write_tracks(document, out, times, tracks, 'Farmer’s carry stride ' + label)
        file = folder/f'{label}.glb'
        save(file, document, out)
        result, samples = inspect(folder, file, standing, mounts, parts, STRIDE_M, locked,
                                  (0, 25, 50, 75, 100, 125, 150, 175, 200) if locked else (0, 50, 125, 200))
        item = dict(id=label, glb=file.name, sha256=result['glb_sha256'])
        cases.append(item)
        expected.append({**item, 'samples': samples})
        reports[label] = result
        print(f'{run}/{label}: gait={result["gait_pass"]}, mount={result["mount_pass"]}, '
              f'lower shape={result["lower_shape_pass"]}, grip={result["contact_pass"]}', flush=True)
    write_json(folder/'geometry.json', dict(
        schema='fms-carry-geometry/1', variation=VARIATION, motion_sha256=sha(folder/'motion.json'),
        cases=reports, thresholds=dict(ground_m=.001, step_slip_m=.001, mount_m=TOLERANCE_M),
        human_movement='pending', appearance='pending', public_ready=False))
    source_record = dict(schema='fms-animation-capture/1', variation=VARIATION, cases=cases,
                         duration_s=seconds, fps=FPS, travel_m=STRIDE_M, root='root',
                         equipment={item.name: item.rig.wrist for item in mounts},
                         capture_times=[0., seconds/4, seconds/2, 3*seconds/4],
                         playback='relative-repeat')
    write_json(folder/'capture-plan.json', source_record)
    write_json(folder/'parity-samples.json', dict(plan_sha256=sha(folder/'capture-plan.json'), cases=expected))
    rights = dict(walk_cc0=SOURCE_NOTICE, mpfb=ROOT/'studio/licenses/MPFB-ASSETS-CC0.md',
                  handhold=NOTICE, project=ROOT/'LICENSE', equipment=EQUIPMENT.parent/'licenses/PROJECT-MIT.txt',
                  three=ROOT/'studio/licenses/THREE-LICENSE.txt')
    (folder/'licenses').mkdir()
    for name, source_path in rights.items():
        shutil.copyfile(source_path, folder/'licenses'/f'{name}.txt')
    (folder/'ATTRIBUTION.md').write_text(
        '# Two-dumbbell carry diagnostic\n\n'
        'The vendored CC0 Mesh2Motion Walk clip contributes the leg and torso trajectories. '
        'The Studio derives planted-foot root travel, two MPFB wrist mounts and a bounded neutral hand pose. '
        'The body is the existing CC0 MPFB athlete and the paired dumbbells instance the Studio MIT catalog mesh. '
        'The bounded hand seed uses the archived MIT Handhold candidate. The source motion and rig hashes are in motion.json. '
        'The reference packet supplied context only. This review package contains no reference images.\n',
        encoding='utf-8')
    for record in inputs:
        verify_file(record, ROOT)
    return folder


def checked_consumers(folder, plan):
    samples = read(folder/'parity-samples.json')
    plan_hash = sha(folder/'capture-plan.json')
    if samples['plan_sha256'] != plan_hash:
        raise ValueError('Stale consumer surface expectations')
    records = []
    for name in ('blender-parity.json', 'browser.json'):
        report = read(folder/name)
        if (report['status'] != 'PASS' or report['plan_sha256'] != plan_hash or
                report['samples_sha256'] != sha(folder/'parity-samples.json') or
                len(report['cases']) != len(plan['cases'])):
            raise ValueError(f'Missing or stale consumer report {name}')
        for result, expected in zip(report['cases'], samples['cases'], strict=True):
            if (result['id'] != expected['id'] or result['glb_sha256'] != expected['sha256'] or
                    len(result['samples']) != len(expected['samples'])):
                raise ValueError(f'Consumer case mismatch in {name}')
            for row, probe in zip(result['samples'], expected['samples'], strict=True):
                if (row['time'] != probe['time'] or not 0 <= row['skin_m'] < TOLERANCE_M or
                        not 0 <= row['joint_m'] < TOLERANCE_M or
                        row['equipment'].keys() != plan['equipment'].keys() or
                        any(not 0 <= error < TOLERANCE_M for error in row['equipment'].values())):
                    raise ValueError(f'Failed consumer sample in {name}')
                verify_file(dict(path=probe['surface'], sha256=probe['sha256']), folder)
                for item in probe['equipment_instances'].values():
                    verify_file(dict(path=item['surface'], sha256=item['sha256']), folder)
        records.append(name)
    for case in plan['cases']:
        verify_file(dict(path=case['glb'], sha256=case['sha256']), folder)
        file = case['glb'] + '.gltf.json'
        report = read(folder/file)
        if report['glb_sha256'] != case['sha256'] or report['status'] != 'PASS' or report['issues']['numErrors']:
            raise ValueError('Failed GLB schema: ' + case['glb'])
        records.append(file)
    return records


def seal(run):
    folder = run_folder(run)
    motion = read(folder/'motion.json')
    for item in motion['inputs']:
        verify_file(item, ROOT)
    plan = read(folder/'capture-plan.json')
    records = checked_consumers(folder, plan)
    geom = read(folder/'geometry.json')
    browser = read(folder/'browser.json')
    geometry = geom['cases']['carry']
    if (geom['motion_sha256'] != sha(folder/'motion.json') or
            geom['variation'] != VARIATION or plan['variation'] != VARIATION or
            any(geom['cases'][case['id']]['glb_sha256'] != case['sha256'] for case in plan['cases']) or
            motion['duration_s'] != plan['duration_s'] or geometry['samples'] != 2*INTERVALS+1):
        raise ValueError('Carry recipe identities disagree')
    verdict = 'PARTIAL' if all(geometry[key] for key in
                                ('gait_pass', 'mount_pass', 'lower_shape_pass', 'upper_shape_pass', 'contact_pass')) else 'BLOCKED'
    outputs = {'glb': fingerprint(folder/'carry.glb')}
    if set(browser['videos']) != {'side', 'front'}:
        raise ValueError('Expected side and front camera recordings')
    for key, item in browser['videos'].items():
        count = round(plan['duration_s']*plan['fps'])
        if item['frames'] != count or item['fps'] != plan['fps'] or item['duration_s'] != plan['duration_s']:
            raise ValueError('Recording clock differs from the exported GLB')
        verify_file(dict(path=item['file'], sha256=item['sha256']), folder)
        outputs['loop' if key == 'side' else 'front_loop'] = fingerprint(folder/item['file'])
    poster = browser['poster']
    verify_file(poster, folder)
    outputs['poster'] = fingerprint(folder/poster['path'])
    recipe = dict(schema=SCHEMA, variation_id=VARIATION,
                  rig=dict(id='mpfb-default-163', source=fingerprint(ATHLETE)),
                  motion=dict(kind='synthetic', source=fingerprint(folder/'motion.json'),
                              duration_s=motion['duration_s'], derivation='retargeted CC0 Walk'),
                  equipment_contact=dict(implements={'dumbbell': 2}, coverage='sampled stride',
                      surfaces=['left and right sole to floor', 'each palm, thumb and four fingers to its shaft',
                                'both implements to the athlete skin'],
                      status='PARTIAL' if geometry['contact_pass'] else 'BLOCKED',
                      evidence={'geometry': fingerprint(folder/'geometry.json'), 'implement': fingerprint(EQUIPMENT)}),
                  source_rights=dict(status='documented', motion_license='CC0-1.0 and MIT', evidence={
                      'walk_clip_pack': fingerprint(SOURCE), 'attribution': fingerprint(folder/'ATTRIBUTION.md'),
                      **{p.stem: fingerprint(p) for p in sorted((folder/'licenses').iterdir())}}),
                  outputs=outputs, review=dict(engineering=verdict, public_ready=False,
                      scope='One traveling stride. Gait, surface geometry, and wrist mounts are scoped engineering checks.',
                      movement='pending', appearance='pending',
                      evidence={**{file: fingerprint(folder/file) for file in records},
                                'camera_plan': fingerprint(folder/'capture-plan.json'),
                                'gait_control': fingerprint(folder/'control.glb'),
                                'normalized_walk': fingerprint(folder/'source-walk.json'),
                                'reference_packet': fingerprint(PACKET), 'grip_seed': fingerprint(GRIP_POSES),
                                'grip_receipt': fingerprint(GRIP_RECEIPT)}))
    verify_recipe(recipe, VARIATION)
    path = folder/'recipe.json'
    write_json(path, recipe)
    archive = package(path, VARIATION)
    with (folder/'review.zip').open('xb') as output:
        output.write(archive)
    receipt = dict(run=run, variation=VARIATION, archive_sha256=digest(archive), recipe_sha256=sha(path),
                   engineering=verdict, contact=recipe['equipment_contact']['status'], public_ready=False)
    write_json(folder/'review-receipt.json', receipt)
    return receipt


def generate(run, seconds, progress=None):
    notify = progress or (lambda text: print(text, flush=True))
    notify('Retargeting the stride and measuring the export')
    folder = build(run, seconds)
    command_env = dict(os.environ)
    if not shutil.which('ffmpeg') and (Path('C:/ffmpeg/bin/ffmpeg.exe')).is_file():
        command_env['PATH'] = str(Path('C:/ffmpeg/bin')) + os.pathsep + command_env.get('PATH', '')
    blender = ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
    commands = (
        ('Checking glTF', ['node', 'studio/validate_gltf.mjs', str((folder/'carry.glb').relative_to(ROOT))]),
        ('Checking control glTF', ['node', 'studio/validate_gltf.mjs', str((folder/'control.glb').relative_to(ROOT))]),
        ('Reopening in Blender', [str(blender), '-b', '--factory-startup', '--python-exit-code', '1',
                                  '-P', 'studio/carry_native.py', '--', run]),
        ('Recording front and side in Chromium', ['node', 'studio/carry_capture.mjs', run]),
    )
    with (folder/'tools.log').open('x', encoding='utf-8') as stream:
        for stage, command in commands:
            notify(stage)
            print(command, file=stream, flush=True)
            result = subprocess.run(command, cwd=ROOT, env=command_env, stdout=stream, stderr=subprocess.STDOUT, timeout=600)
            if result.returncode:
                raise ValueError(f'{stage} failed. See {folder.relative_to(ROOT)}/tools.log')
    notify('Verifying and packaging the review')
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
        raise SystemExit(2 if result['engineering'] != 'PASS' else 0)
    build(args.run, args.seconds)
    raise SystemExit(2)


if __name__ == '__main__':
    main()
