"""Seal the measured relaxed-athlete review for the local Studio viewer."""
import argparse
import json
from pathlib import Path

from animation_recipe import ROOT, SCHEMA as RECIPE_SCHEMA, fingerprint, verify_file, verify_recipe
from athlete_relaxed_build import verify_build
from athlete_wrist_build import directory
from hand_skin_basis import json_file


SCHEMA = 'fms-athlete-relaxed-review/1'


def measured_review(out, build):
    refs = {name: fingerprint(out/name) for name in (
        'build.json', 'geometry.json', 'arm-clearance.json', 'consumer-readback.json',
        'relaxed.glb.gltf.json', 'relaxed.glb.qa.json')}
    geometry, clearance, consumers, gltf, qa = (json.loads((out/name).read_bytes()) for name in (
        'geometry.json', 'arm-clearance.json', 'consumer-readback.json',
        'relaxed.glb.gltf.json', 'relaxed.glb.qa.json'))
    model = build['models']['relaxed']['asset']
    digest = model['sha256']
    if (geometry['schema'] != 'fms-athlete-relaxed-geometry/1' or geometry['status'] != 'PASS'
            or geometry['build'] != refs['build.json'] or geometry['cases']['relaxed']['sha256'] != digest
            or geometry['samples'] != 181 or not geometry['checks'] or not all(geometry['checks'].values())
            or not any(side['thumb_web'] for side in geometry['cases']['rotation-only']['failed_samples'].values())
            or clearance['glb_sha256'] != digest or clearance['sampled_surfaces_separated'] is not True
            or clearance['samples'] != geometry['samples'] or gltf['glb_sha256'] != digest
            or gltf['issues']['numErrors'] != 0 or qa['summary']['pass'] is not True or qa['duration'] != 4.):
        raise ValueError('The relaxed geometry, control or validation receipts do not match')
    if (consumers['schema'] != 'fms-athlete-relaxed-consumers/1' or consumers['status'] != 'PASS'
            or set(consumers['comparisons']) != {'saved', 'neutral'}):
        raise ValueError('Both athlete comparisons need independent consumer readbacks')
    for control, source in (('saved', 'athlete'), ('neutral', 'neutral_clip')):
        result = consumers['comparisons'][control]
        for role, asset in (('candidate', model), ('control', build['inputs'][source])):
            case = result['cases'][role]
            if case['asset'] != asset or len(case['samples']) < 9 or not all(
                    0 <= sample[reader]['surface_m'] < 1e-5 and 0 <= sample[reader]['joint_position_m'] < 1e-5
                    and 0 <= sample[reader]['joint_rotation_deg'] < .001
                    for sample in case['samples'] for reader in ('native', 'browser')):
                raise ValueError(f'Consumer parity failed for {control} {role}')
        for item in result['captures']:
            verify_file(item['asset'], ROOT)
    recordings = consumers['comparisons']['saved']['recordings']
    if set(recordings) != {'side-loop', 'wrist-loop'}:
        raise ValueError('Expected both decoded comparison recordings')
    for recording in recordings.values():
        verify_file(recording['asset'], ROOT)
        if (int(recording['stream']['nb_frames']) != 96 or float(recording['stream']['duration']) != 4.
                or recording['psnr_db'] < 35.):
            raise ValueError('Comparison recording verification failed')
    references = [*build['inputs'].values(), *build['notices'], *refs.values(), model,
                  build['models']['rotation-only']['asset']]
    for entry in references:
        verify_file(entry, ROOT)
    return dict(schema=SCHEMA, variation='air-squat', duration_s=4., model=model,
        engineering='PASS', scope='Sampled wrist, thumb and distal arm geometry, and consumer playback',
        appearance='pending', movement='pending', human_review='pending', public_ready=False,
        references=references)


def seal(run):
    out = directory(run)
    path = out/'review.json'
    json_file(path, measured_review(out, verify_build(out)))
    return fingerprint(path)


def write_recipe(run):
    """Bind the corrected export and both comparisons for the review ZIP."""
    out = directory(run)
    build = verify_build(out)
    inputs = build['inputs']
    review_path = out/'review.json'
    review = json.loads(review_path.read_bytes())
    if review != measured_review(out, build):
        raise ValueError('Expected the sealed relaxed athlete review')
    measurements = json.loads((out/'geometry.json').read_bytes())
    source = ROOT/inputs['rig_clip']['path']
    sole_path = source.with_name('sole-motion.json')
    validation_path = source.with_name('validation.json')
    sole, prior = (json.loads(path.read_bytes()) for path in (sole_path,validation_path))
    sole_ref = fingerprint(sole_path)
    if (measurements['maximum']['outside_hand_elbow_m'] != 0. or measurements['maximum']['body_joint_delta'] != 0.
            or sole['glb_sha256'] != inputs['rig_clip']['sha256'] or sole['status'] != 'PASS'
            or prior['glb_sha256'] != inputs['rig_clip']['sha256'] or prior['technical_pass'] is not True
            or prior['geometry_sha256'][sole_path.name] != sole_ref['sha256']):
        raise ValueError('Inherited sole measurements do not match the unchanged lower body')

    captures = out/'comparison/saved'
    # The rotation-only failure stays available in the local review lane. The
    # portable review carries its measured result and the two display models.
    rotation_control = build['models']['rotation-only']['asset']
    evidence = {ref['path']:ref for ref in review['references'] if ref != rotation_control}
    recipe = dict(schema=RECIPE_SCHEMA, variation_id='air-squat',
        rig=dict(id='mpfb-default-163', source=inputs['neutral_clip']),
        motion=dict(kind='synthetic', source=inputs['normalized_motion'], duration_s=4.),
        equipment_contact=dict(implements={}, surfaces=['left sole to floor', 'right sole to floor'],
            coverage='full-cycle', status='PASS', evidence=dict(sole=sole_ref, source_validation=fingerprint(validation_path))),
        source_rights=dict(status='documented', motion_license='MIT', evidence={
            Path(row['path']).name:row for row in build['notices']}),
        outputs=dict(glb=review['model'], loop=fingerprint(captures/'side-loop.mp4'),
            wrist_loop=fingerprint(captures/'wrist-loop.mp4'), poster=fingerprint(captures/'bottom-three-context-960.png'),
            wrist_detail=fingerprint(captures/'bottom-R-wrist-close-960.png'), palm_detail=fingerprint(captures/'bottom-R-palm-close-960.png')),
        review=dict(engineering='PARTIAL', scope='Sampled unloaded hand and wrist. Appearance and lower-body skin review pending.',
            appearance='pending', movement='pending', public_ready=False, evidence=evidence))
    verify_recipe(recipe, 'air-squat')
    path = out/'animation-recipe.json'
    json_file(path, recipe)
    return fingerprint(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--recipe', action='store_true', help='Bind the sealed outputs as a portable animation recipe')
    args = parser.parse_args()
    print(json.dumps((write_recipe if args.recipe else seal)(args.run)))
