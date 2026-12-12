"""Small, versioned authoring contract over the two existing local builders."""

from copy import deepcopy
import json
import re
from io import BytesIO
from zipfile import ZipFile

from animation_recipe import ROOT
from animation_recipe_archive import MAX_BYTES, digest
import carry_review
import curl_review
from squat_portable import NOTICES, encoded, fields, json_record, require, verify_archive
from squat_timing import ARM_PATHS, DURATIONS, LOW_ARM, MODEL, build_id, recipe_for

SQUAT = 'air-squat'
CARRY = carry_review.VARIATION
CURL = curl_review.VARIATION
HIGH_BAR = 'high-bar-barbell-back-squat'
CATALOG = 'fms-exercise-catalog/1'
REQUEST = 'fms-exercise-request/1'
RUN = 'fms-exercise-run/1'
REVIEW = 'fms-exercise-review/1'
FORMATS = ['GLB', 'MP4', 'PNG', 'ZIP']
RIG = 'mpfb-default-163'


def timing(label, choices, kind):
    return dict(label=label, choices=list(choices), unit='s', type=kind, minimum=min(choices), maximum=max(choices))


# These are supported operations, not assertions that a local build exists.
# Only the two qualified clocks have an executable carry adapter.
CARRY_STUDIES = {
    1.6: '032c779bda72c785b0b6b3cd3f6cce5ac738d09db1741b7bbd6ed1c43d38d8df',
    2: '47f11fcf75b75a1d5e3f043dcc8b8e33f93950bd7ede1a5f2b4fb36428a1b5a0',
}

# Exercise Studio accepts the four measured timed exports. The first
# fingerprint covers evidence shared by both cameras and the earlier ZIPs.
# The second also checks the per-frame recording report when present.
# See ASTRA63-EXERCISE-CAMERAS.md for the independent export comparisons.
SQUAT_STUDIES = {
    ('low-arm', 3): ('6be2551be7dc3f9b30a0641949a0397ba92241dafe3a6717fff84cf51c2b187f',
                     '639a770dabe4eb07fc8a7db8055a2f1690a0d5127dfcde4248fe6f1f7e1a0ae4'),
    ('low-arm', 4): ('e340dd266878eaa9a1eb9e88ceeea2ff9d2207450cc4aac859fbe26a08373936',
                     'ade7de6bbb9b09857278151627c4c929ae317e8241ee5501a319b466573b0644'),
    ('counterbalance', 3): ('f248eeacf3769e5fc3513111507d4a734baed0ca9fc049537526e288f226de2a',
                            '424aae84d7179862a942ed13b59ff367f529ff9fb5b78c23fb972c4135f889d1'),
    ('counterbalance', 4): ('b6c17e5f2d36f684aa766e6ce1d5c09c980ec36cc126a8542405426fc6ebba77',
                            'c2a718be94744290f53d4d3bba9ccc1ef213b93af2ac17717e82615aa5fecfbe'),
}
VARIATIONS = {
    SQUAT: dict(display_name='Air squat', family='squat', equipment={}, action='generate',
                rig=RIG, source='Synthetic squat · Planted feet', status='Technical preview',
                motion_license='MIT', fps=30, cameras=['side', 'front'], camera_archives='separate',
                source_revision_sha256=digest(encoded(ARM_PATHS)),
                parameters=dict(arm_path=dict(label='Arm path', type='string', choices=list(ARM_PATHS)),
                                duration_s=timing('Time per rep', DURATIONS, 'integer')),
                formats=FORMATS, receipts=['validation.json', 'media.json', 'blender-parity.json', 'timeline.json',
                                           'viewer-parity.json', 'provenance.json', 'squat-technical.glb.gltf.json'],
                blocker='Hip and knee surfaces intersect at depth. Movement and anatomy await review.'),
    CARRY: dict(display_name='Farmer’s carry with two dumbbells', family='carry', equipment={'dumbbell': 2},
                action='generate', rig=RIG, source='Mesh2Motion Walk · CC0 retarget',
                motion_license='CC0-1.0 and MIT', fps=25, cameras=['side', 'front'], camera_archives='shared',
                source_revision_sha256=digest(encoded(CARRY_STUDIES)),
                status='Engineering BLOCKED',
                parameters=dict(duration_s=timing('Time per stride', CARRY_STUDIES, 'number')),
                formats=FORMATS, receipts=['geometry.json', 'grip-transport.json', 'browser.json', 'blender-parity.json',
                                           'capture-plan.json', 'carry.glb.gltf.json', 'control.glb.gltf.json'],
                blocker='Diagnostic only. Complete bilateral grip, hip and knee shape, and gait quality remain blocked.'),
    CURL: dict(display_name='Standing single-arm dumbbell supinated biceps curl', family='biceps-curl',
               equipment={'dumbbell': 1}, action='review_only', rig=RIG,
               motion_license=None, fps=24, cameras=['fixed'],
               source_revision_sha256=digest(encoded(curl_review.TRUSTED_CURL_STUDIES)),
               source='Synthetic right-arm diagnostic', status='Generation BLOCKED', parameters={},
               formats=FORMATS, receipts=['geometry.json', 'motion.json', 'capture/browser.json', 'blender-parity.json'],
               blocker='The peak elbow has a deep inner pocket and an outer bulge. Open a sealed review with its supplied SHA-256.'),
    HIGH_BAR: dict(display_name='High-bar barbell back squat', family='squat', equipment={'barbell': 1},
                   action='planned', rig=None, source='Reference packet only', status='PENDING',
                   motion_license=None, fps=None, cameras=[], source_revision_sha256=None,
                   parameters={}, formats=[], receipts=[],
                   blocker='No complete motion. Upper-back support, both hands and the loaded squat need evidence.'),
}


def capability(key):
    """Return an isolated snapshot. Bind identity, gates and input revision as well as the form."""
    require(isinstance(key, str) and key in VARIATIONS, 'Unknown exercise variation')
    row = dict(deepcopy(VARIATIONS[key]), variation_id=key, public_ready=False,
               movement_approved=False, appearance_approved=False)
    # Match the browser's sorted JSON over this bounded string/number vocabulary.
    raw = json.dumps([CATALOG, REQUEST, row], ensure_ascii=False, allow_nan=False,
                     sort_keys=True, separators=(',', ':')).encode()
    return dict(row, capability_sha256=digest(raw))


def catalog():
    return dict(schema=CATALOG, request_schema=REQUEST, run_schema=RUN, review_schema=REVIEW,
                variations=[capability(key) for key in VARIATIONS])


def validate_request(data):
    require(isinstance(data, dict) and set(data) == {
        'schema', 'variation_id', 'equipment', 'parameters', 'capability_sha256'}, 'Unexpected exercise request fields')
    key = data['variation_id']
    row = capability(key)
    require(row['action'] == 'generate' and key in (SQUAT, CARRY), row['status'] + '. ' + row['blocker'])
    fields(data, schema=REQUEST, equipment=row['equipment'], capability_sha256=row['capability_sha256'])
    params = data['parameters']
    require(isinstance(params, dict) and params.keys() == row['parameters'].keys(), 'Unexpected exercise parameters')
    for name, spec in row['parameters'].items():
        value = params[name]
        types = {'integer': (int,), 'number': (int, float), 'string': (str,)}
        require(type(value) in types[spec['type']] and value in spec['choices'], 'Invalid choice for ' + name)
    if key == SQUAT:
        recipe_for(params['duration_s'], params['arm_path'])
    return deepcopy(data)


def stage_progress(job):
    """Count files in this worker's isolated stage. Counts never qualify a result."""
    run = job['run']
    if job['state'] != 'building' or not re.fullmatch(r'[a-f0-9]{32}', run):
        return None
    key = job['request']['variation_id']
    stage = job.get('stage_code')
    if key not in (SQUAT, CARRY):
        return None
    folder = ROOT/'outputs/animation-recipes'/('carry-' + run) if key == CARRY else ROOT/'outputs/squat-builds/runs'/run
    if stage == 'geometry' and key == CARRY:
        # carry_geometry.expected_pose writes the body and two tool surfaces
        # for each of the same 9 + 5 probes checked by check_stride_readback.
        probes = [(case, i) for case, count in (('carry', 9), ('control', 5)) for i in range(count)]
        parts = ('surface', 'l-equipment', 'r-equipment')
        present = {p.name for p in folder.glob('*.f32') if p.is_file() and p.stat().st_size}
        count = sum(all(f'{case}-{i}-{part}.f32' in present for part in parts) for case, i in probes)
        return dict(label='Comparison poses', count=count, total=len(probes))
    if stage == 'render':
        frames = round(job['request']['parameters']['duration_s'] * VARIATIONS[key]['fps'])
        # The timed producer also renders its three-quarter poster sequence.
        cameras = VARIATIONS[key]['cameras'] + (['three'] if key == SQUAT else [])
        root = folder/'capture' if key == CARRY else folder
        names = {f'{i:04}.png' for i in range(frames)}
        count = sum(1 for camera in cameras for p in (root/('frames-' + camera)).glob('*.png')
                    if p.name in names and p.is_file() and p.stat().st_size)
        return dict(label='Camera frames', count=count, total=len(names) * len(cameras))
    return None


def squat_delivery(run, params, result):
    key = build_id(recipe_for(params['duration_s'], params['arm_path']))
    fields(result, id=key, cached=False, run=run, **params)
    folder = ROOT/'outputs/squat-builds/runs'/run/key
    receipt = (folder/'receipt.json').read_bytes()
    fields(result, receipt_sha256=digest(receipt))
    hashes = json_record(receipt)['files_sha256']
    index_bytes = (folder/'review-archives.json').read_bytes()
    require(hashes['review-archives.json'] == digest(index_bytes), 'Changed camera index')
    index = json_record(index_bytes)
    fields(index, schema='fms-squat-archives/1', glb_sha256=result['glb_sha256'],
           validation_sha256=hashes['validation.json'])
    require(index['archives'].keys() == set(VARIATIONS[SQUAT]['cameras']), 'Incomplete squat camera index')

    # Both archives must contain the same sealed model, recipe and evidence.
    # Only the recording and its manifest differ. Never derive a sibling URL
    # from the name of a ZIP supplied by a reviewer.
    def camera_review(camera):
        entry = index['archives'][camera]
        checksum = entry['sha256']
        require(isinstance(checksum, str) and re.fullmatch('[0-9a-f]{64}', checksum), 'Invalid camera digest')
        fields(entry, file=f'air-squat-{camera}-{checksum[:16]}.zip', preview_sha256=hashes[camera + '.mp4'])
        require(hashes[entry['file']] == checksum, 'ZIP differs from the generated receipt')
        path = folder/entry['file']
        with path.open('rb') as stream:
            review = open_package(stream.read(MAX_BYTES + 1), checksum, SQUAT, receipt_files=hashes)
        fields(review, camera=camera, parameters=params)
        fields(review['members']['glb'], sha256=result['glb_sha256'])
        review['download'] = '/' + path.relative_to(ROOT).as_posix()
        return review

    side, front = camera_review('side'), camera_review('front')
    side['alternate'] = dict(camera='front', video=front['members']['video'],
                             archive_sha256=front['archive_sha256'], download=front['download'])
    poster = folder/'squat-technical.png'
    poster_hash = hashes[poster.name]
    require(digest(poster.read_bytes()) == poster_hash, 'Changed squat poster')
    side['poster'] = dict(url='/' + poster.relative_to(ROOT).as_posix(), sha256=poster_hash)
    return side


def delivery(run, request, result):
    """Resolve only server-created names, and verify actual builder receipts."""
    require(isinstance(run, str) and re.fullmatch(r'[a-f0-9]{32}', run), 'Invalid exercise run')
    validate_request(request)
    params = request['parameters']
    if request['variation_id'] == SQUAT:
        review = squat_delivery(run, params, result)
    elif request['variation_id'] == CARRY:
        name = 'carry-' + run
        fields(result, run=name, variation=CARRY, engineering='BLOCKED', contact='BLOCKED', public_ready=False)
        folder = ROOT/'outputs/animation-recipes'/name
        fields(json_record((folder/'review-receipt.json').read_bytes()), **result)
        path = folder/'review.zip'
        with path.open('rb') as stream:
            review = open_package(stream.read(MAX_BYTES + 1), result['archive_sha256'], CARRY, run=run)
        fields(review['members']['recipe'], sha256=result['recipe_sha256'])
        review['download'] = '/' + path.relative_to(ROOT).as_posix()
    else:
        raise ValueError('No builder for this variation')
    require(review['parameters'] == params, 'Generated ZIP differs from requested exercise settings')
    review['run'] = run
    return review


def open_package(data, expected, variation, *, run=None, receipt_files=None):
    """Return verified byte spans without extracting an uploaded file or trusting client paths."""
    require(isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected), 'Supply the review SHA-256')
    if variation == SQUAT:
        manifest, files, checksum = verify_archive(data, expected)
        if receipt_files is not None:
            for name, member in manifest['files'].items():
                require(receipt_files.get(name) == member['sha256'], 'Camera ZIP differs from build receipt: ' + name)
        provenance = json_record(files['provenance.json'])
        fields(provenance, equipment=None)
        fields(provenance['character'], name='MPFB 2.0.16 core MakeHuman mesh, targets, default rig and weights',
               asset_license='CC0-1.0', addon_license='GPL-3.0-or-later', third_party_assets=[])
        fields(provenance['upstream'], license='MIT')
        # Same component notices as the pinned inputs of the curl
        # receiver. The ZIP's own provenance cannot authorize a replacement.
        for name in NOTICES:
            if name.startswith('licenses/'):
                expected_notice = curl_review.NOTICES[name.removeprefix('licenses/')]
                require(digest(files[name]) == expected_notice, 'Changed component notice: ' + name)
        identity = manifest['identity']
        params = dict(arm_path=identity.get('arm_path', LOW_ARM), duration_s=identity['duration_s'])
        camera = manifest['presentation']['camera']
        check_squat_readback(files, params)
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
            if run is not None:
                fields(recipe['motion']['source'], path=f'outputs/animation-recipes/carry-{run}/motion.json')
            verify_loaded_carry(archive, recipe)
            outputs = recipe['outputs']
            names = dict(glb=outputs['glb']['path'], video=outputs['loop']['path'], front=outputs['front_loop']['path'],
                         poster=outputs['poster']['path'],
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
    row = capability(variation)
    require(camera in row['cameras'] and fps == row['fps'], 'Unsupported review camera or frame clock')
    review = dict(schema=REVIEW, variation_id=variation, capability_sha256=row['capability_sha256'],
                  parameters=params, checks=checks, status=row['status'],
                  camera=camera, fps=fps, travel_m=travel, members=members, archive_sha256=checksum, public_ready=False)
    if variation == CARRY:
        review['alternate'] = dict(camera='front', video=members.pop('front'), archive_sha256=checksum)
    return review


def check_squat_readback(files, params):
    """Check actual measurements before the shared page describes parity as checked."""
    native = json_record(files['blender-parity.json'])
    viewer = json_record(files['viewer-parity.json'])
    media = json_record(files['media.json'])
    seconds = params['duration_s']
    # squat_contact_native samples eight poses of the 91-key MPFB clip.
    # capture.mjs records the 17 watched joints every 15 frames at 30 fps.
    fields(native, tolerance_m=1e-5)
    errors = []
    for sample, key in zip(native['samples'], (0, .5, 10.5, 22, 45, 67.5, 89.5, 90), strict=True):
        fields(sample, vertices=70325, joints=17)
        require(type(sample['time_s']) in (int, float) and abs(sample['time_s'] - key * seconds / 90) < 1e-6,
                'Unexpected native squat sample time')
        errors.extend((sample['symmetric_vertex_set_m'], sample['max_joint_error_m']))
    require(all(type(e) in (int, float) and 0 <= e < 1e-5 for e in errors), 'Native squat parity exceeds tolerance')
    fields(native, maximum_m=max(errors))
    fields(viewer, comparisons=seconds * 2 * 17)
    require(type(viewer['max_joint_error_m']) in (int, float) and 0 <= viewer['max_joint_error_m'] < 1e-5,
            'Browser squat parity exceeds tolerance')
    fields(media, frames=seconds * 30, fps='30/1', duration=float(seconds))
    previews = media['camera_previews']
    for camera in ('side', 'front'):
        fields(previews[camera], status='PASS')
        psnr = previews[camera]['psnr_db']
        require(type(psnr) in (int, float) and psnr > 35, 'Failed squat camera pixel comparison')
    require(previews['front']['sha256'] != previews['side']['sha256'], 'Squat cameras repeat the same recording')

    # verify_archive already binds each report to the pinned model, checks
    # the geometry hashes and hashes the selected MP4 itself. Bind those
    # witnesses to the measured study, independent of a reissued manifest.
    evidence, recording = SQUAT_STUDIES[params['arm_path'], seconds]
    geometry = json_record(files['validation.json'])['geometry_sha256']
    measured = dict(blender=native, viewer=viewer, cameras=previews, geometry=geometry)
    require(digest(encoded(measured)) == evidence, 'Squat geometry, parity or recordings differ from the reviewed study')
    if 'recorded_body' in media:
        require(digest(encoded(media['recorded_body'])) == recording,
                'Squat frame measurements differ from the reviewed recording')


def carry_study(archive, recipe):
    """The producer embeds the run-specific motion digest in the GLB metadata."""
    source = recipe['motion']['source']
    motion = json_record(archive.read(source['path']))
    outputs = recipe['outputs']
    model = archive.read(outputs['glb']['path'])
    geometry = json_record(archive.read(recipe['equipment_contact']['evidence']['geometry']['path']))
    fields(motion, schema='fms-carry-stride/3', variation=CARRY, source_clip='Walk', source_license='CC0-1.0',
           duration_s=recipe['motion']['duration_s'], public_ready=False)
    fields(recipe['rig'], id=RIG)
    fields(recipe['motion'], kind='synthetic', derivation='retargeted CC0 Walk')
    fields(recipe['source_rights'], status='documented', motion_license=VARIATIONS[CARRY]['motion_license'])
    fields(recipe['review'], engineering='BLOCKED',
           scope='One traveling stride with measured foot support and two mounted neutral grips.')
    fields(recipe['equipment_contact'], implements=VARIATIONS[CARRY]['equipment'], status='BLOCKED',
           coverage='sampled stride', surfaces=['left and right sole to floor',
           'each palm, thumb and four fingers to its shaft', 'both implements to the athlete skin'])
    check_stride_readback(archive, recipe, geometry)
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
    folder = recipe['motion']['source']['path'].removesuffix('motion.json')
    for camera, role in (('side', 'loop'), ('front', 'front_loop')):
        fields(recipe['outputs'][role], path=folder + camera + '.mp4', sha256=browser['videos'][camera]['sha256'])
    return dict(poster=browser['poster'], videos=browser['videos'])


def check_stride_readback(archive, recipe, geometry):
    """Replay the loaded builder's 9 + 5 consumer probes against the pinned geometry rows."""
    evidence = recipe['review']['evidence']
    plan = json_record(archive.read(evidence['camera_plan']['path']))
    seconds = recipe['motion']['duration_s']
    tools = {'Dumbbell.L': 'wrist.L', 'Dumbbell.R': 'wrist.R'}
    fields(plan, schema='fms-animation-capture/1', equipment=tools, root='root',
           capture_times=[i * seconds / 4 for i in range(4)])
    for name in ('carry', 'control'):
        report = json_record(archive.read(evidence[name + '.glb.gltf.json']['path']))
        fields(report, status='PASS')
        fields(report['issues'], numErrors=0)
    for name in ('blender-parity.json', 'browser.json'):
        report = json_record(archive.read(evidence[name]['path']))
        if name == 'browser.json':
            fields(report, errors=[])
        for case, key, step in zip(report['cases'], ('carry', 'control'), (25, 50), strict=True):
            poses = geometry['cases'][key]
            fields(case, id=key, glb_sha256=poses['glb_sha256'])
            require(len(poses['rows']) == 201, 'Incomplete carry pose sequence')
            for sample, pose in zip(case['samples'], poses['rows'][::step], strict=True):
                errors = [sample['skin_m'], sample['joint_m'], *sample['equipment'].values()]
                require(type(sample['time']) in (int, float) and sample['time'] == pose['time_s'] and
                        sample['equipment'].keys() == tools.keys() and
                        all(type(v) in (int, float) and 0 <= v < 1e-5 for v in errors),
                        'Carry consumer probe differs from the measured pose or exceeds tolerance')


def verify_loaded_carry(archive, recipe):
    seconds = recipe['motion']['duration_s']
    require(seconds in CARRY_STUDIES and carry_study(archive, recipe) == CARRY_STUDIES[seconds],
            'The loaded carry differs from the reviewed stride, equipment or capture')
