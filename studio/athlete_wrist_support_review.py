"""Seal the corrected athlete and its matched local review assets."""

import argparse
import json

from animation_recipe import ROOT, SCHEMA as RECIPE_SCHEMA, fingerprint, verify_file, verify_recipe
from animation_recipe_archive import package
from athlete_wrist_support_build import TARGET, directory, verify_build
from athlete_wrist_support_validate import SCHEMA as GEOMETRY_SCHEMA
from hand_skin_basis import json_file


VARIATION = 'air-squat'
SCHEMA = 'fms-athlete-wrist-support-review/1'
MEDIA_SCHEMA = 'fms-athlete-wrist-support-media/1'
FPS = 24
SECONDS = 4.


def read(path):
    return json.loads(path.read_bytes())


def geometry_pass(geometry, model):
    return (geometry['schema'] == GEOMETRY_SCHEMA and geometry['asset'] == model and geometry['status'] == 'PASS'
            and geometry['samples'] == 204 and len(geometry['sample_times_s']) == geometry['samples']
            and geometry['checks'] and all(flag is True for flag in geometry['checks'].values())
            and geometry['public_ready'] is False and geometry['human_review'] == 'pending')


def media_matches(media, model):
    return (media['schema'] == MEDIA_SCHEMA and media['model'] == model
            and media['duration_s'] == SECONDS and media['fps'] == FPS and set(media['cameras']) == {'front', 'side'}
            and all(camera['width'] == camera['height'] == 512 and camera['fps'] == FPS
                    and camera['frames'] == SECONDS * FPS and camera['duration_s'] == SECONDS
                    and 35. < camera['psnr_db'] < 100. for camera in media['cameras'].values()))


def read_consumers(out, build):
    record = read(out/'consumer-readback.json')
    if (record['schema'] != 'fms-athlete-relaxed-consumers/1' or record['status'] != 'PASS'
            or set(record['comparisons']) != {'saved', 'relaxed'}):
        raise ValueError('Both independent comparison readbacks are required')
    for key, comparison in record['comparisons'].items():
        expected = build['inputs']['athlete' if key == 'saved' else 'control']
        verify_file(comparison['job'], ROOT)
        job = read(ROOT/comparison['job']['path'])
        for role, model in (('control', expected), ('candidate', build['asset'])):
            case = comparison['cases'][role]
            if (case['asset'] != model or job['cases'][role] != dict(model=model['path'], sha256=model['sha256'])
                    or [sample['seconds'] for sample in case['samples']] != job['times'] or len(job['times']) < 9
                    or not all(0. <= sample[consumer]['surface_m'] < 1e-5
                               and 0. <= sample[consumer]['joint_position_m'] < 1e-5
                               and 0. <= sample[consumer]['joint_rotation_deg'] < .001
                               for sample in case['samples'] for consumer in ('native', 'browser'))):
                raise ValueError(f'Blender or browser parity does not match {key} {role}')
        stills = {(row['file'], row['seconds'], row['pixels_per_panel']) for row in comparison['captures']}
        if not all((f'{name}-{kind}-{size}.png', view['seconds'], size) in stills
                   for name, view in job['views'].items() for kind in view['kinds'] for size in (320, 960)):
            raise ValueError(f'Missing matched 320/960 px captures for {key}')
        for row in comparison['captures']:
            verify_file(row['asset'], ROOT)
        expected_loops = {'side-loop', 'wrist-loop'} if key == 'saved' else {'wrist-loop'}
        if (set(comparison['recordings']) != expected_loops
                or any(not (int(item['stream']['nb_frames']) == FPS * SECONDS
                            and float(item['stream']['duration']) == SECONDS and item['psnr_db'] > 35.)
                       for item in comparison['recordings'].values())):
            raise ValueError(f'Missing complete verified comparison recordings for {key}')
        for item in comparison['recordings'].values():
            verify_file(item['asset'], ROOT)
    return record


def seal(run):
    out = directory(run)
    build = verify_build(out)
    model = build['asset']
    geometry, clearance, gltf, qa, media = (read(out/name) for name in (
        'geometry.json', 'arm-clearance.json', TARGET+'.gltf.json', TARGET+'.qa.json', 'media.json'))
    if (not geometry_pass(geometry, model) or geometry['controls'] != build['inputs']
            or clearance['glb_sha256'] != model['sha256'] or clearance['sampled_surfaces_separated'] is not True
            or clearance['samples'] != 181 or gltf['glb_sha256'] != model['sha256']
            or gltf['issues']['numErrors'] != 0 or qa['summary']['pass'] is not True or qa['duration'] != SECONDS
            or not media_matches(media, model)):
        raise ValueError('Geometry, arm clearance, glTF, OpenGym QA or media did not verify')
    consumers = read_consumers(out, build)
    for camera in media['cameras'].values():
        verify_file(camera['raw_frames'], ROOT)
    saved = consumers['comparisons']['saved']
    body_source = ROOT/build['inputs']['rig_clip']['path']
    sole, parent = (body_source.with_name(name) for name in ('sole-motion.json', 'validation.json'))
    sole_ref = fingerprint(sole)
    proof, validation = read(sole), read(parent)
    if (proof['status'] != 'PASS' or proof['glb_sha256'] != build['inputs']['rig_clip']['sha256']
            or validation['glb_sha256'] != proof['glb_sha256'] or validation['technical_pass'] is not True
            or validation['geometry_sha256'][sole.name] != sole_ref['sha256']
            or geometry['maximum']['outside_changed_rows_m'] != 0.):
        raise ValueError('The inherited sole receipt does not match the preserved squat body')

    measurements = {key: fingerprint(out/name) for key, name in (
        ('build','build.json'), ('geometry','geometry.json'), ('clearance','arm-clearance.json'),
        ('consumers','consumer-readback.json'), ('gltf',TARGET+'.gltf.json'), ('qa',TARGET+'.qa.json'), ('media','media.json'))}
    stills = {row['file']: row['asset'] for row in saved['captures']}
    recipe = dict(schema=RECIPE_SCHEMA, variation_id=VARIATION,
        rig=dict(id='mpfb-default-163', source=build['inputs']['control']),
        motion=dict(kind='synthetic', source=build['inputs']['normalized_motion'], duration_s=SECONDS),
        equipment_contact=dict(implements={}, surfaces=['left sole to floor', 'right sole to floor'],
            coverage='full-cycle', status='PASS', evidence=dict(sole=sole_ref, source_validation=fingerprint(parent))),
        source_rights=dict(status='documented', motion_license='MIT', evidence={
            ref['path'].rsplit('/',1)[-1]: ref for ref in build['notices']}),
        outputs=dict(glb=model, loop=media['cameras']['side']['asset'], front_loop=media['cameras']['front']['asset'],
            poster=media['poster'], comparison_side=saved['recordings']['side-loop']['asset'],
            comparison_wrist=saved['recordings']['wrist-loop']['asset'],
            wrist_960=stills['return-R-wrist-close-960.png'], wrist_320=stills['return-R-wrist-close-320.png'],
            palm_960=stills['bottom-L-palm-close-960.png'], palm_320=stills['bottom-L-palm-close-320.png']),
        review=dict(engineering='PARTIAL', scope='Unloaded Wrist support and full-cycle playback. Human appearance and movement pending.',
            appearance='pending', movement='pending', public_ready=False, evidence=dict(**measurements, saved=build['inputs']['athlete'])))
    verify_recipe(recipe, VARIATION)
    recipe_path = out/'animation-recipe.json'
    json_file(recipe_path, recipe)
    archive = out/'review.zip'
    with archive.open('xb') as stream:
        stream.write(package(recipe_path, VARIATION))
    refs = [*build['inputs'].values(), *build['notices'], *measurements.values(),
            sole_ref, fingerprint(parent), fingerprint(recipe_path), model]
    review_path = out/'review.json'
    json_file(review_path, dict(schema=SCHEMA, variation=VARIATION, duration_s=SECONDS, model=model,
        wrist_geometry='PASS', engineering='PARTIAL', appearance='pending', movement='pending',
        human_review='pending', public_ready=False, references=refs, archive=fingerprint(archive)))
    return fingerprint(review_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    print(json.dumps(seal(parser.parse_args().run)))
