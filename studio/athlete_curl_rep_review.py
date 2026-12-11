"""Seal the blocked curl for portable review with independent contact evidence."""

import argparse
from pathlib import Path
import subprocess

import numpy as np

from animation_recipe import ROOT, SCHEMA, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import (ATHLETE, DURATION_S, FPS, PACKET, VARIATION,
                                      arc_weights, consumer_evidence, read, run_folder, write_receipt)
from athlete_curl_rep import STATION
from athlete_grip_reference import EQUIPMENT, verify as verify_station
from curl_review import (FOLD_RECORDER, FOLD_RECORDING, check_fold_recording, fold_recording_binding,
                         sampled_deformation)
from hand_capabilities_validate import sha
from hand_grip_study import write_json
from hand_grip_trajectory import SEATED_LIMIT
from heatsy_gltf import load
from squat_portable import fields


def check_recording(video, geometry_sha256, recorder_sha256):
    if (video['file'] != 'quick-peek.mp4' or video['duration'] != DURATION_S or video['fps'] != FPS or
            video['frames'] != DURATION_S * FPS or video['pixels'] != 320 or
            video['endpoint_images_equal'] is not True or video['decoded_endpoints_equal'] is not True or
            video['distinct_decoded_frames'] < 4 or video['diagnostic_only'] is not True or
            video['watermark'] != 'wrist-mounted · REJECTED ARM GEOMETRY · DIAGNOSTIC' or
            video['geometry_sha256'] != geometry_sha256 or video['recorder_sha256'] != recorder_sha256):
        raise ValueError('The recording is not the measured, watermarked curl diagnostic')


def check_digit_coverage(motion, geometry):
    keys = np.asarray(motion['times_s'], dtype=float)
    rows = geometry['measurements']
    sampled = [row['time_s'] for row in rows]
    required = set(keys) | set((keys[1:] + keys[:-1]) / 2.)
    expected = np.interp(sampled, keys, SEATED_LIMIT * arc_weights(keys))
    actual = [row['finger_signal'] for row in rows]
    if (len(rows) != geometry['samples'] or sorted(set(sampled)) != sampled or
            not required < set(sampled) or keys[0] != 0. or keys[-1] != DURATION_S or
            not np.allclose(actual, expected, atol=.0001, rtol=0.)):
        raise ValueError('The digit trajectory receipt differs from the sampled lift and return')


def capture_fold(run):
    """Capture a fresh fold study and bind the recording before it can be sealed."""
    folder = run_folder(run)
    model, manifest_path, geometry_path, motion_path = (folder / name for name in
        ('wrist-mounted.glb', 'manifest.json', 'geometry.json', 'motion.json'))
    manifest, geometry, motion = (read(path) for path in (manifest_path, geometry_path, motion_path))
    candidate, = [row for row in manifest['cases'] if row['id'] == 'wrist-mounted']
    if (not sampled_deformation(geometry, motion) or candidate['animation']['geometryPassed'] is not True
            or manifest['geometry_sha256'] != sha(geometry_path) or geometry['motion_sha256'] != sha(motion_path)
            or candidate['sha256'] != geometry['glb_sha256'] or candidate['sha256'] != sha(model)):
        raise ValueError('Expected a measured fold study with its exact geometry and motion')
    source = [fingerprint(path) for path in (manifest_path, geometry_path, motion_path, model, ROOT / FOLD_RECORDER)]
    if source[-1] not in motion['inputs']:
        raise ValueError('The fold capture recorder differs from the pinned source')
    if (folder / 'capture').exists():
        raise FileExistsError('Use a fresh capture directory for a fold recording')
    subprocess.run(['node', FOLD_RECORDER, run], cwd=ROOT, check=True)
    for record in source:
        verify_file(record, ROOT)
    browser_path = folder / 'capture/browser.json'
    browser = read(browser_path)
    video = browser['video']
    check_fold_recording(video, DURATION_S)
    verify_file(dict(path=video['file'], sha256=video['sha256']), folder)
    for index, digest in enumerate(video['frames_sha256']):
        verify_file(dict(path=f'capture/frames/{index:04d}.png', sha256=digest), folder)
    binding = fold_recording_binding(video, motion, source[1]['sha256'], source[0]['sha256'],
                                     candidate['sha256'], sha(browser_path))
    write_json(folder / FOLD_RECORDING, binding)
    return 0


def seal(run):
    folder = run_folder(run)
    manifest_path, geometry_path, motion_path = (folder / key for key in ('manifest.json', 'geometry.json', 'motion.json'))
    manifest, geometry, motion = (read(path) for path in (manifest_path, geometry_path, motion_path))
    for record in motion['inputs']:
        verify_file(record, ROOT)
    if verify_station(STATION) != 0:
        raise ValueError('Expected the sealed loaded hand reference')
    cases = manifest['cases']
    control, candidate = cases
    document, _ = load(folder / 'wrist-mounted.glb')
    model = document['asset']['extras']['diagnostic']
    deformation = sampled_deformation(geometry, motion)
    if ((control['id'], control['glb'], candidate['id'], candidate['glb']) !=
            ('control', 'control.glb', 'wrist-mounted', 'wrist-mounted.glb') or
            manifest['geometry_sha256'] != sha(geometry_path) or geometry['glb_sha256'] != candidate['sha256'] or
            geometry['motion_sha256'] != sha(motion_path) or model['motion_sha256'] != geometry['motion_sha256'] or
            model.get('shoulder_transport_deg') != motion.get('shoulder_transport', {}).get('degrees') or
            geometry['variation'] != VARIATION or motion['variation'] != VARIATION or
            geometry['status'] != 'BLOCKED' or not all(row['public_ready'] is False for row in (geometry, model)) or
            geometry['wrist_mount_pass'] is not True or candidate['animation']['geometryPassed'] is not deformation):
        raise ValueError('The geometry, motion, manifest and diagnostic veto disagree')
    check_digit_coverage(motion, geometry)
    evidence = {name: fingerprint(folder / name) for name in consumer_evidence(folder, cases)}
    browser = read(folder / 'capture/browser.json')
    recorder = ROOT / 'studio/hand_grip_diagnostic_video.mjs'
    video = browser['video']
    if deformation:
        check_fold_recording(video, DURATION_S)
        fields(read(folder / FOLD_RECORDING), **fold_recording_binding(
            video, motion, sha(geometry_path), sha(manifest_path), candidate['sha256'], sha(folder / 'capture/browser.json')))
    else:
        check_recording(video, manifest['geometry_sha256'], sha(recorder))
    verify_file(dict(path=video['file'], sha256=video['sha256']), folder)
    poster, = [row for row in browser['screenshots'] if row['id'] == candidate['id'] and row['time'] == 1.
               and row['view'] == 'front' and row['pixels'] == 960]
    verify_file(dict(path=poster['file'], sha256=poster['sha256']), folder / 'capture')

    rights = {}
    for name, digest in read(STATION / 'manifest.json')['rights_files'].items():
        verify_file(dict(path=name, sha256=digest), folder)
        rights[Path(name).stem] = fingerprint(folder / name)
    rights['packet'] = fingerprint(PACKET)
    verdict = 'PASS' if geometry['all_six_patches_pass'] is True and geometry['equipment_clearance_pass'] is True else 'BLOCKED'
    receipt = folder / 'validation.json'
    write_receipt(receipt, dict(
        schema='hand-capabilities-validation/1', status='BLOCKED', public_ready=False,
        manifest_sha256=sha(manifest_path), evidence={name: row['sha256'] for name, row in evidence.items()},
        cases=[dict(id=case['id'], glb_sha256=case['sha256'], technical_pass=deformation and case is candidate,
                    status='PASS' if deformation and case is candidate else 'BLOCKED') for case in cases],
    ))
    recipe = dict(
        schema=SCHEMA, variation_id=VARIATION, rig=dict(id='mpfb-default-163', source=fingerprint(ATHLETE)),
        motion=dict(kind='synthetic', source=fingerprint(motion_path), duration_s=DURATION_S),
        equipment_contact=dict(implements={'dumbbell': 1}, status=verdict, coverage='full-cycle',
                               surfaces=['six right hand pads to the exposed shaft', 'both heads and shaft to the body'],
                               evidence={'geometry': fingerprint(geometry_path), 'implement': fingerprint(EQUIPMENT)}),
        source_rights=dict(status='pending', motion_license=None, evidence=rights),
        outputs={'glb': fingerprint(folder / candidate['glb']), 'loop': fingerprint(folder / video['file']),
                 'poster': fingerprint(folder / 'capture' / poster['file'])},
        review=dict(engineering='BLOCKED', scope='Sampled full-range curl for internal diagnostic review.',
                    appearance='pending', movement='pending', public_ready=False,
                    evidence={**evidence, 'viewer_receipt': fingerprint(receipt),
                              'viewer_manifest': fingerprint(manifest_path)}),
    )
    if deformation:
        recipe['review']['evidence'][FOLD_RECORDING] = fingerprint(folder / FOLD_RECORDING)
    verify_recipe(recipe, VARIATION)
    write_receipt(folder / 'recipe.json', recipe)
    print('BLOCKED engineering diagnostic; sampled shaft contact and equipment clearance: ' + verdict)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--capture-fold', action='store_true', help='Capture and bind the measured fold study video')
    args = parser.parse_args()
    return capture_fold(args.run) if args.capture_fold else seal(args.run)


if __name__ == '__main__':
    raise SystemExit(main())
