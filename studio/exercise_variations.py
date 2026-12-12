"""Small, versioned authoring contract over the two existing local builders."""

import re
from io import BytesIO
from zipfile import ZipFile

from animation_recipe import ROOT
from animation_recipe_archive import MAX_BYTES, digest
import carry_review
import curl_review
from squat_portable import encoded, fields, json_record, require, verify_archive
from squat_timing import ARM_PATHS, DURATIONS, LOW_ARM, MODEL, build_id, recipe_for

SQUAT = 'air-squat'
CARRY = carry_review.VARIATION
CURL = curl_review.VARIATION
HIGH_BAR = 'high-bar-barbell-back-squat'
REQUEST = 'fms-exercise-request/1'
RUN = 'fms-exercise-run/1'
FORMATS = ['GLB', 'MP4', 'PNG', 'ZIP']
VARIATIONS = {
    SQUAT: dict(display_name='Air squat', family='squat', equipment={}, action='generate',
                rig='MPFB', source='Synthetic squat · Planted feet', status='Technical preview',
                parameters=dict(arm_path=dict(label='Arm path', choices=list(ARM_PATHS)),
                                duration_s=dict(label='Time per rep', choices=list(DURATIONS), unit='s')),
                formats=FORMATS, receipts=['validation.json', 'media.json', 'blender-parity.json', 'timeline.json'],
                blocker='Hip and knee surfaces intersect at depth. Movement and anatomy await review.'),
    CARRY: dict(display_name='Farmer’s carry with two dumbbells', family='carry', equipment={'dumbbell': 2},
                action='generate', rig='mpfb-default-163', source='Mesh2Motion Walk · CC0 retarget',
                status='Engineering BLOCKED',
                parameters=dict(duration_s=dict(label='Time per stride', choices=[1.6, 2], unit='s')),
                formats=FORMATS, receipts=['geometry.json', 'grip-transport.json', 'browser.json', 'blender-parity.json'],
                blocker='Diagnostic only. Complete bilateral grip, hip and knee shape, and gait quality remain blocked.'),
    CURL: dict(display_name='Standing single-arm dumbbell supinated biceps curl', family='biceps-curl',
               equipment={'dumbbell': 1}, action='review_only', rig='mpfb-default-163',
               source='Synthetic right-arm diagnostic', status='Generation BLOCKED', parameters={},
               formats=FORMATS, receipts=['geometry.json', 'motion.json', 'capture/browser.json', 'blender-parity.json'],
               blocker='The peak elbow has a deep inner pocket and an outer bulge. Open a sealed review with its supplied SHA-256.'),
    HIGH_BAR: dict(display_name='High-bar barbell back squat', family='squat', equipment={'barbell': 1},
                   action='planned', rig=None, source='Reference packet only', status='PENDING',
                   parameters={}, formats=[], receipts=[],
                   blocker='No complete motion. Upper-back support, both hands and the loaded squat need evidence.'),
}


def catalog():
    return dict(schema='fms-exercise-catalog/1', request_schema=REQUEST, variations=[
        dict(row, variation_id=key, capability_sha256=digest(encoded(row)), public_ready=False)
        for key, row in VARIATIONS.items()])


def validate_request(data):
    require(isinstance(data, dict) and set(data) == {
        'schema', 'variation_id', 'equipment', 'parameters', 'capability_sha256'}, 'Unexpected exercise request fields')
    key = data['variation_id']
    require(isinstance(key, str) and key in VARIATIONS, 'Unknown exercise variation')
    row = VARIATIONS[key]
    require(row['action'] == 'generate', row['status'] + '. ' + row['blocker'])
    fields(data, schema=REQUEST, equipment=row['equipment'], capability_sha256=digest(encoded(row)))
    params = data['parameters']
    require(isinstance(params, dict) and params.keys() == row['parameters'].keys(), 'Unexpected exercise parameters')
    for name, spec in row['parameters'].items():
        value = params[name]
        require(type(value) in (int, float, str) and value in spec['choices'], 'Invalid choice for ' + name)
    if key == SQUAT:
        recipe_for(params['duration_s'], params['arm_path'])
    return data


def delivery(run, request, result):
    """Resolve only server-created names, and verify actual builder receipts."""
    require(re.fullmatch(r'[a-f0-9]{32}', run), 'Invalid exercise run')
    params = request['parameters']
    if request['variation_id'] == SQUAT:
        key = build_id(recipe_for(params['duration_s'], params['arm_path']))
        fields(result, id=key, cached=False, **params)
        folder = ROOT/'outputs/squat-builds/runs'/run/key
        index = json_record((folder/'review-archives.json').read_bytes())
        entry = index['archives']['side']
        checksum = entry['sha256']
        require(re.fullmatch('[0-9a-f]{64}', checksum), 'Invalid camera digest')
        fields(entry, file=f'air-squat-side-{checksum[:16]}.zip')
        fields(index, glb_sha256=result['glb_sha256'])
        path = folder/entry['file']
        poster = folder/'squat-technical.png'
        poster_hash = json_record((folder/'receipt.json').read_bytes())['files_sha256'][poster.name]
        require(digest(poster.read_bytes()) == poster_hash, 'Changed squat poster')
    elif request['variation_id'] == CARRY:
        name = 'carry-' + run
        fields(result, run=name, variation=CARRY, engineering='BLOCKED', public_ready=False)
        folder = ROOT/'outputs/animation-recipes'/name
        fields(json_record((folder/'review-receipt.json').read_bytes()), **result)
        path = folder/'review.zip'
        checksum = result['archive_sha256']
    else:
        raise ValueError('No builder for this variation')
    with path.open('rb') as stream:
        review = open_package(stream.read(MAX_BYTES + 1), checksum, request['variation_id'])
    require(review['parameters'] == params, 'Generated ZIP differs from requested exercise settings')
    if request['variation_id'] == SQUAT:
        fields(review['members']['glb'], sha256=result['glb_sha256'])
        review['poster'] = dict(url='/' + poster.relative_to(ROOT).as_posix(), sha256=poster_hash)
    review['download'] = '/' + path.relative_to(ROOT).as_posix()
    return review


def open_package(data, expected, variation):
    """Return verified byte spans without extracting an uploaded file or trusting client paths."""
    require(isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected), 'Supply the review SHA-256')
    if variation == SQUAT:
        manifest, files, checksum = verify_archive(data, expected)
        identity = manifest['identity']
        params = dict(arm_path=identity.get('arm_path', LOW_ARM), duration_s=identity['duration_s'])
        camera = manifest['presentation']['camera']
        fps, travel = 30, 0
        names = dict(glb=MODEL, video=manifest['presentation']['preview'], evidence='validation.json',
                     recipe='recipe.json', provenance='provenance.json')
        checks = ['Timed model and normalized poses match', 'Sole contact and arm clearance checked',
                  'Blender and browser parity checked', 'Movement and anatomy unapproved']
    elif variation == CARRY:
        checked = carry_review.browser_review(data, expected, include_assets=False)
        checksum = checked['archive_sha256']
        fields(checked, engineering='BLOCKED')
        fps, travel, camera = checked['fps'], checked['travel_m'], 'side'
        params = dict(duration_s=checked['duration_s'])
        checks = checked['checks']
        with ZipFile(BytesIO(data)) as archive:
            recipe = json_record(archive.read('recipe.json'))
            verify_loaded_carry(archive, recipe)
            outputs = recipe['outputs']
            names = dict(glb=outputs['glb']['path'], video=outputs['loop']['path'], poster=outputs['poster']['path'],
                         recipe='recipe.json', evidence=recipe['equipment_contact']['evidence']['geometry']['path'],
                         provenance=recipe['motion']['source']['path'])
            files = {name: archive.read(name) for name in names.values()}
    else:
        raise ValueError('Use the dedicated receiver for a sealed curl. This variation cannot generate a review.')
    members = {}
    for role, name in names.items():
        content = files[name]
        start = data.find(content)
        require(content and start >= 0, 'Missing stored review asset')
        members[role] = dict(start=start, bytes=len(content), sha256=digest(content))
    return dict(variation_id=variation, parameters=params, checks=checks, status=VARIATIONS[variation]['status'],
                camera=camera, fps=fps, travel_m=travel, members=members, archive_sha256=checksum, public_ready=False)


def carry_study(archive, recipe):
    """The producer embeds the run-specific motion digest in the GLB metadata."""
    source = recipe['motion']['source']
    motion = json_record(archive.read(source['path']))
    outputs = recipe['outputs']
    model = archive.read(outputs['glb']['path'])
    geometry = json_record(archive.read(recipe['equipment_contact']['evidence']['geometry']['path']))
    fields(motion, schema='fms-carry-stride/3', variation=CARRY, source_clip='Walk', source_license='CC0-1.0',
           duration_s=recipe['motion']['duration_s'], public_ready=False)
    fields(recipe['rig'], id='mpfb-default-163')
    fields(recipe['source_rights'], status='documented', motion_license='CC0-1.0 and MIT')
    # Only the run directory in this single file reference may vary. The
    # transport digest itself and every input remain part of the comparison.
    transport = motion['grip_transport']
    require(transport['path'] == source['path'].removesuffix('motion.json') + 'grip-transport.json',
            'Carry transport belongs to a different run')
    transport['path'] = 'grip-transport.json'
    needle = source['sha256'].encode()
    require(model.count(needle) == 1, 'Carry model does not bind its motion')
    geometry['motion_sha256'] = None
    geometry['cases']['carry']['glb_sha256'] = None
    return digest(encoded(dict(motion=motion, model=digest(model.replace(needle, b'0'*64)), geometry=geometry,
                               recordings=archive_capture(archive, recipe), rig=recipe['rig'],
                               equipment=recipe['equipment_contact']['evidence']['implement'],
                               rights={k: v['sha256'] for k, v in recipe['source_rights']['evidence'].items()})))


def archive_capture(archive, recipe):
    browser = json_record(archive.read(recipe['review']['evidence']['browser.json']['path']))
    fields(browser['poster'], sha256=recipe['outputs']['poster']['sha256'])
    return dict(poster=browser['poster'], videos=browser['videos'])


# Independent local receipts for the two loaded stride clocks.
CARRY_STUDIES = {
    1.6: '032c779bda72c785b0b6b3cd3f6cce5ac738d09db1741b7bbd6ed1c43d38d8df',
    2: '47f11fcf75b75a1d5e3f043dcc8b8e33f93950bd7ede1a5f2b4fb36428a1b5a0',
}


def verify_loaded_carry(archive, recipe):
    seconds = recipe['motion']['duration_s']
    require(seconds in CARRY_STUDIES and carry_study(archive, recipe) == CARRY_STUDIES[seconds],
            'The loaded carry differs from the reviewed stride, equipment or capture')
