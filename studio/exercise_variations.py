"""Small, versioned authoring contract over the two existing local builders."""

from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import json
import re
import shutil
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from animation_recipe import ROOT, verify_file, verify_recipe
from animation_recipe_archive import MAX_BYTES, digest
import carry_review
import curl_review
from squat_portable import COMPONENT_NOTICES, encoded, fields, json_record, require, verify_archive
from squat_timing import ARM_PATHS, DURATIONS, LOW_ARM, MODEL, build_id, recipe_for

SQUAT = 'air-squat'
CARRY = carry_review.VARIATION
CURL = curl_review.VARIATION
HIGH_BAR = 'high-bar-barbell-back-squat'
CATALOG = 'fms-exercise-catalog/1'
REQUEST = 'fms-exercise-request/1'
RUN = 'fms-exercise-run/1'
REVIEW = 'fms-exercise-review/1'
SOURCES = 'fms-exercise-sources/1'
FORMATS = ['GLB', 'MP4', 'PNG', 'ZIP']
RIG = 'mpfb-default-163'
# The two qualified checkouts in squat_timing.source_digest (LF and CRLF).
SYNTHETIC = ('47ede241ae2d24036ac84dee42f6e3311ba3dd3d53216d27189ff6b7e0982b6d',
             '8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9')


def timing(label, choices, kind):
    return dict(label=label, choices=list(choices), unit='s', type=kind, minimum=min(choices), maximum=max(choices))


# These are supported operations, not assertions that a local build exists.
# Only the two qualified clocks have an executable carry adapter.
CARRY_STUDIES = carry_review.CARRY_STUDIES
# Ordered motion.inputs from both qualified v4 clocks. source_records also
# fingerprints tools for which the planted parent has no older pin.
CARRY_INPUTS_SHA256 = '142ea6a65fc90be9c20af4c84d4056545ba30636a179cde89306ce3293706b55'

VARIATIONS = {
    SQUAT: dict(display_name='Air squat', family='squat', equipment={}, action='generate',
                rig=RIG, source='Synthetic squat · Planted feet', status='Technical preview',
                motion_license='MIT', fps=30, cameras=['side', 'front'], camera_archives='separate',
                source_revision_sha256=digest(encoded([ARM_PATHS, SYNTHETIC, COMPONENT_NOTICES])),
                parameters=dict(arm_path=dict(label='Arm path', type='string', choices=list(ARM_PATHS)),
                                duration_s=timing('Time per rep', DURATIONS, 'integer')),
                formats=FORMATS, receipts=['validation.json', 'media.json', 'blender-parity.json', 'timeline.json',
                                           'viewer-parity.json', 'provenance.json', 'squat-technical.glb.gltf.json'],
                blocker='Hip and knee surfaces intersect at depth. Movement and anatomy await review.'),
    CARRY: dict(display_name='Farmer’s carry with two dumbbells', family='carry', equipment={'dumbbell': 2},
                action='generate', rig=RIG, source='Mesh2Motion Walk · CC0 retarget',
                motion_license='CC0-1.0 and MIT', fps=25, cameras=['side', 'front'], camera_archives='shared',
                source_revision_sha256=digest(encoded([CARRY_STUDIES, carry_review.LOADED_INPUTS])),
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


def request_record(raw):
    """Read either request shape without rounding a near miss into a supported stride."""
    record = json_record(raw)
    settings = record.get('parameters', record)
    if isinstance(settings, dict) and type(settings.get('duration_s')) is float:
        # json_record already rejected duplicate keys and non-JSON constants.
        # Inspect the original decimal only for this bounded build input.
        try:
            exact = json.loads(raw, parse_float=Decimal)
        except InvalidOperation as error:
            raise ValueError('Invalid exercise duration') from error
        require(exact.get('parameters', exact)['duration_s'] == Decimal(str(settings['duration_s'])),
                'Choose an exact supported duration_s')
    return record


def validate_request(data):
    require(isinstance(data, dict) and set(data) == {
        'schema', 'variation_id', 'equipment', 'parameters', 'capability_sha256'}, 'Unexpected exercise request fields')
    key = data['variation_id']
    row = capability(key)
    require(row['action'] == 'generate' and key in (SQUAT, CARRY), row['status'] + '. ' + row['blocker'])
    fields(data, schema=REQUEST, equipment=row['equipment'], capability_sha256=row['capability_sha256'])
    params = data['parameters']
    require(isinstance(params, dict) and params.keys() == row['parameters'].keys(), 'Unexpected exercise parameters')
    settings = {}
    for name, spec in row['parameters'].items():
        value = params[name]
        types = {'integer': (int,), 'number': (int, float), 'string': (str,)}
        require(type(value) in types[spec['type']] and value in spec['choices'], 'Invalid choice for ' + name)
        # The same stride can arrive as 2 or 2.0. Use the catalog's value
        # for a byte-stable request across Python and the browser.
        settings[name] = spec['choices'][spec['choices'].index(value)]
    if key == SQUAT:
        recipe_for(settings['duration_s'], settings['arm_path'])
    return dict(schema=REQUEST, variation_id=key, equipment=row['equipment'],
                parameters=settings, capability_sha256=row['capability_sha256'])


def request_for(key, parameters):
    """Compile trusted settings into the same executable input as the Studio form."""
    row = capability(key)
    return validate_request(dict(schema=REQUEST, variation_id=key, equipment=row['equipment'],
                                 parameters=parameters, capability_sha256=row['capability_sha256']))


def legacy_request(key, data):
    """The old URLs fix the variation and supply only their historical defaults."""
    require(isinstance(data, dict), 'Expected a build request')
    if key == CARRY and data.get('variation') == CURL:
        raise ValueError('Curl generation is blocked by arm deformation. Open a sealed curl review ZIP.')
    fields(data, variation=key)
    params = {k: v for k, v in data.items() if k != 'variation'}
    if key == SQUAT:
        params.setdefault('arm_path', LOW_ARM)
    return request_for(key, params)


UNAVAILABLE = (OSError, ImportError, ValueError, KeyError, TypeError, AttributeError,
               IndexError, RuntimeError, OverflowError, RecursionError)


class SourceProblem(ValueError):
    """A fixed group identifier, never a filename or exception from the installation."""
    def __init__(self, group):
        self.group = group
        super().__init__('Local inputs could not be verified (' + group + ').')


@contextmanager
def source_group(group):
    try:
        yield
    except SourceProblem:
        raise
    except UNAVAILABLE as error:
        raise SourceProblem(group) from error


def check_local_sources(key):
    """Check the installed motion and notices separately from a portable ZIP."""
    if key == SQUAT:
        with source_group('squat-motion'):
            require(digest((ROOT/'motions/synthetic/squat.json').read_bytes()) in SYNTHETIC,
                    'The synthetic squat motion changed')
    elif key == CARRY:
        # Keep the scientific builder dependencies out of catalog and ZIP reads.
        with source_group('builder'):
            from athlete_carry import ATHLETE, EQUIPMENT, GRIP_POSES, GRIP_RECEIPT, PINS, SOURCE
            verify_file(dict(path=carry_review.ARCHIVER, sha256=carry_review.ARCHIVER_SHA), ROOT)
            verify_file(dict(path=carry_review.GENERATOR, sha256=carry_review.GENERATOR_SHA), ROOT)
        groups = {SOURCE:'walk', ATHLETE:'athlete', EQUIPMENT:'dumbbell',
                  GRIP_POSES:'grip', GRIP_RECEIPT:'grip'}
        for path, expected in PINS.items():
            with source_group(groups.get(path, 'notices')):
                verify_file(dict(path=path.relative_to(ROOT).as_posix(), sha256=expected), ROOT)
    else:
        raise ValueError('No builder for this variation')
    with source_group('notices'):
        for name, expected in COMPONENT_NOTICES.items():
            path = 'LICENSE' if name == 'OPENGYM-MIT.txt' else 'studio/licenses/' + name
            verify_file(dict(path=path, sha256=expected), ROOT)


def carry_inputs():
    """Verify the planted parent, both grip studies and the actual tool set."""
    with source_group('builder'):
        from athlete_carry_loaded import GRIP, INPUT_PINS, PARENT, read, source_records, verify_grip, verify_recipe
        try:
            records = source_records()[2]
        except UNAVAILABLE:
            # Diagnose the failed gate using its own pins and readers. These
            # narrower checks can never qualify a failed source_records call.
            for path, expected in INPUT_PINS.items():
                with source_group('stride' if path.parent == PARENT else 'grip'):
                    verify_file(dict(path=path.relative_to(ROOT).as_posix(), sha256=expected), ROOT)
            with source_group('stride'):
                verify_recipe(read(PARENT/'recipe.json'), CARRY)
            with source_group('grip'):
                require(verify_grip(GRIP.name)['status'] == 'PARTIAL', 'Invalid neutral grip study')
            raise
        require(digest(encoded(records)) == CARRY_INPUTS_SHA256,
                'The loaded carry inputs differ from the reviewed generator')
    return records


def missing_tools(key):
    """Check for missing local executables without launching them or reading a ZIP."""
    require(key in (SQUAT, CARRY), 'No local builder')
    missing = []
    if not (ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe').is_file():
        missing.append('blender')
    if not shutil.which('node'):
        missing.append('node')
    if not (ROOT/'node_modules/three/build/three.module.js').is_file():
        missing.append('three')
    # athlete_carry_loaded.generate also tries the Windows FFmpeg folder
    # when ffmpeg is absent from PATH. The timed worker uses PATH alone.
    fallback = Path('C:/ffmpeg/bin')
    ffmpeg = shutil.which('ffmpeg')
    use_folder = key == CARRY and not ffmpeg and (fallback/'ffmpeg.exe').is_file()
    if not ffmpeg and not use_folder:
        missing.append('ffmpeg')
    if not shutil.which('ffprobe') and not (use_folder and (fallback/'ffprobe.exe').is_file()):
        missing.append('ffprobe')
    return missing


def local_sources(key):
    """Read-only snapshot. Never call prepare_variant, recover a file or create a job."""
    row = capability(key)
    require(key in (SQUAT, CARRY) and row['action'] == 'generate', 'No local builder')
    paths = list(ARM_PATHS) if key == SQUAT else [None]
    checks = []

    def record(path, state, inputs=None, **details):
        checks.append(dict(arm_path=path, state=state, input_count=len(inputs) if inputs else 0,
                           inputs_sha256=digest(encoded(inputs)) if inputs else None, **details))

    def prepare(path):
        # A cold parent needs the local exporter. Installing it or generating
        # the proof is never a side effect of opening the form.
        export = (not timed.CONTROL.is_file() or not timed.PARENT.exists() or
                  (path == timed.COUNTERBALANCE and not timed.COUNTER_PARENT.exists()))
        if export and not (ROOT/'work/toolchain/addons/mpfb/blender_manifest.toml').is_file():
            record(path, 'unavailable', problem='setup')
        else:
            record(path, 'prepare')

    # An unavailable generator must not take down the catalog, the other
    # variation, or ZIP review on a machine without build dependencies.
    try:
        check_local_sources(key)
        if key == CARRY:
            record(None, 'checked', carry_inputs())
        else:
            import squat_timed_build as timed
            # A missing parent can be built or recovered by the existing
            # worker. A changed parent is never treated as a cold start.
            with source_group('original'):
                if timed.CONTROL.parent.exists():
                    require(timed.sha(timed.CONTROL) == timed.CONTROL_SHA, 'Changed original squat')
            if not timed.CONTROL.is_file() or not (timed.PARENT / MODEL).exists():
                for path in paths:
                    prepare(path)
            else:
                with source_group('contact'):
                    contact, revision = timed.inputs()
                record(LOW_ARM, 'checked', revision)
                if timed.COUNTER_PARENT.exists():
                    with source_group('counterbalance'):
                        record(timed.COUNTERBALANCE, 'checked', timed.counterbalance_inputs(timed.COUNTER_PARENT, contact)[1])
                else:
                    prepare(timed.COUNTERBALANCE)
    except UNAVAILABLE as error:
        # Retain a verified low-arm path if only Counterbalance failed.
        for path in paths:
            if not any(entry['arm_path'] == path for entry in checks):
                record(path, 'unavailable', problem=error.group if isinstance(error, SourceProblem) else 'builder')
    return dict(schema=SOURCES, variation_id=key, capability_sha256=row['capability_sha256'],
                checks=checks, missing_tools=missing_tools(key))


def check_rebuild_inputs(request, expected):
    """A rebuild can constrain an ordinary request, never supply its build inputs."""
    require(isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected),
            'Invalid build input fingerprint.')
    sources = local_sources(request['variation_id'])
    path = request['parameters'].get('arm_path')
    require(not sources['missing_tools'] and any(
        item['arm_path'] == path and item['state'] == 'checked' and item['inputs_sha256'] == expected
        for item in sources['checks']), 'The original inputs or tools are unavailable. Check the local build inputs again.')


def check_recorded_inputs(records, expected):
    if expected is not None:
        require(digest(encoded(records)) == expected, 'The build inputs changed during the rebuild.')


def stage_progress(job):
    """Count files in this worker's isolated stage. Counts never qualify a result."""
    run = job['run']
    if job['state'] != 'building' or not re.fullmatch(r'[a-f0-9]{32}', run):
        return None
    key = job['request']['variation_id']
    stage = job.get('stage_code')
    if key not in (SQUAT, CARRY):
        return None
    if stage == 'parent' and key == SQUAT:
        # A first export can spend minutes on the original and contact proofs
        # before the timed camera frames exist. Count pinned models only in
        # their installed locations, never an unfinished staging folder.
        from squat_timed_build import CONTROL, CONTROL_SHA, COUNTER_PARENT, COUNTERBALANCE, PARENT, sha
        models = [(CONTROL, CONTROL_SHA), (PARENT/MODEL, ARM_PATHS[LOW_ARM]['parent'])]
        if job['request']['parameters']['arm_path'] == COUNTERBALANCE:
            models.append((COUNTER_PARENT/MODEL, ARM_PATHS[COUNTERBALANCE]['parent']))
        count = sum(path.is_file() and sha(path) == expected for path, expected in models)
        return dict(label='Base models on file', count=count, total=len(models))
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


def squat_delivery(run, params, result, inputs_sha256=None):
    key = build_id(recipe_for(params['duration_s'], params['arm_path']))
    fields(result, id=key, cached=False, run=run, **params)
    folder = ROOT/'outputs/squat-builds/runs'/run/key
    receipt = (folder/'receipt.json').read_bytes()
    fields(result, receipt_sha256=digest(receipt))
    sealed = json_record(receipt)
    # Reusing a finished job is a local-source claim. Recheck the selected
    # parent and tool bytes just as the builder does before publication.
    from squat_timed_build import MEDIA, confirm_inputs, payload_names
    check_recorded_inputs(sealed['inputs_sha256'], inputs_sha256)
    try:
        confirm_inputs(params['arm_path'], sealed['inputs_sha256'])
    except RuntimeError as error:
        raise ValueError('The squat inputs changed since generation. Build again.') from error
    hashes = sealed['files_sha256']
    # Recheck the actual local exports too. The two camera ZIPs can still be
    # intact after a loose model, recording, measurement or notice changed.
    # Open only builder-owned names, never paths from the receipt.
    for name in (*payload_names(timed=True, arm_path=params['arm_path']), *MEDIA):
        verify_file(dict(path=name, sha256=hashes[name]), folder)
    motion = ARM_PATHS[params['arm_path']]['motion']
    fields(json_record((folder/'provenance.json').read_bytes()),
           input_sha256={**sealed['inputs_sha256'], 'recipe.json':hashes['recipe.json'], motion:hashes[motion]})
    fields(json_record((folder/'media.json').read_bytes()),
           poster_sha256=hashes['squat-technical.png'], mp4_sha256=hashes['squat-technical.mp4'])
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
    side['poster'] = dict(url='/' + poster.relative_to(ROOT).as_posix(), sha256=poster_hash)
    return side


def delivery(run, request, result, *, inputs_sha256=None):
    """Resolve only server-created names, and verify actual builder receipts."""
    require(isinstance(run, str) and re.fullmatch(r'[a-f0-9]{32}', run), 'Invalid exercise run')
    request = validate_request(request)
    params = request['parameters']
    if request['variation_id'] == SQUAT:
        review = squat_delivery(run, params, result, inputs_sha256)
    elif request['variation_id'] == CARRY:
        name = 'carry-' + run
        fields(result, run=name, variation=CARRY, engineering='BLOCKED', contact='BLOCKED', public_ready=False)
        folder = ROOT/'outputs/animation-recipes'/name
        fields(json_record((folder/'review-receipt.json').read_bytes()), **result)
        path = folder/'review.zip'
        with path.open('rb') as stream:
            review = open_package(stream.read(MAX_BYTES + 1), result['archive_sha256'], CARRY,
                                  run=run, inputs_sha256=inputs_sha256)
        fields(review['members']['recipe'], sha256=result['recipe_sha256'])
        review['download'] = '/' + path.relative_to(ROOT).as_posix()
    else:
        raise ValueError('No builder for this variation')
    require(review['parameters'] == params, 'Generated ZIP differs from requested exercise settings')
    review['run'] = run
    return review


def open_package(data, expected, variation, *, run=None, receipt_files=None, inputs_sha256=None):
    """Return verified byte spans without extracting an uploaded file or trusting client paths."""
    require(isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected), 'Supply the review SHA-256')
    if variation == SQUAT:
        manifest, files, checksum = verify_archive(data, expected)
        if receipt_files is not None:
            for name, member in manifest['files'].items():
                require(receipt_files.get(name) == member['sha256'], 'Camera ZIP differs from build receipt: ' + name)
        identity = manifest['identity']
        params = dict(arm_path=identity.get('arm_path', LOW_ARM), duration_s=identity['duration_s'])
        camera = manifest['presentation']['camera']
        fps, travel = 30, 0
        names = dict(glb=MODEL, video=manifest['presentation']['preview'], evidence='validation.json',
                     recipe='recipe.json', provenance='provenance.json')
        checks = ['Timed model and normalized poses match', 'Sole contact and arm clearance checked',
                  'Blender and browser parity checked', 'Movement and anatomy unapproved']
    elif variation == CARRY:
        checked = carry_review.browser_review(data, expected, include_assets=False, loaded_only=True)
        checksum = checked['archive_sha256']
        fields(checked, engineering='BLOCKED')
        fps, travel, camera = checked['fps'], checked['travel_m'], 'side'
        params = dict(duration_s=checked['duration_s'])
        checks = checked['checks']
        with ZipFile(BytesIO(data)) as archive:
            recipe_bytes = archive.read('recipe.json')
            recipe = json_record(recipe_bytes)
            if run is not None:
                # The portable reader above has already verified every role
                # and path. Only a live, server-owned run needs local files.
                require(isinstance(run, str) and re.fullmatch('[0-9a-f]{32}', run), 'Invalid carry run')
                fields(recipe['motion']['source'], path=f'outputs/animation-recipes/carry-{run}/motion.json')
                motion = json_record(archive.read(recipe['motion']['source']['path']))
                fields(motion, schema='fms-carry-stride/4')
                check_recorded_inputs(motion['inputs'], inputs_sha256)
                verify_file(dict(path=f'outputs/animation-recipes/carry-{run}/recipe.json',
                                 sha256=digest(recipe_bytes)), ROOT)
                verify_recipe(recipe, CARRY, ROOT)
                for item in motion['inputs']:
                    verify_file(item, ROOT)
            outputs = recipe['outputs']
            names = dict(glb=outputs['glb']['path'], video=outputs['loop']['path'], front=outputs['front_loop']['path'],
                         poster=outputs['poster']['path'],
                         recipe='recipe.json', evidence=recipe['equipment_contact']['evidence']['geometry']['path'],
                         provenance=recipe['motion']['source']['path'])
            files = {name: archive.read(name) for name in names.values()}
    elif variation == CURL:
        raise ValueError('Use the dedicated receiver for a sealed curl. This variation cannot generate a review.')
    else:
        row = capability(variation)
        raise ValueError(f'{row["display_name"]} has no review ZIP reader. {row["blocker"]}')
    members = {}
    for role, name in names.items():
        content = files[name]
        start = data.find(content)
        require(content and start >= 0, 'Missing stored review asset')
        members[role] = dict(start=start, bytes=len(content), sha256=digest(content))
    row = capability(variation)
    checks.append('Packaged motion and notices verified · ' + row['motion_license'] +
                  ' · MPFB assets CC0-1.0 · Redistribution unreviewed')
    require(camera in row['cameras'] and fps == row['fps'], 'Unsupported review camera or frame clock')
    review = dict(schema=REVIEW, variation_id=variation, capability_sha256=row['capability_sha256'],
                  parameters=params, checks=checks, status=row['status'],
                  camera=camera, fps=fps, travel_m=travel, members=members, archive_sha256=checksum, public_ready=False)
    if variation == CARRY:
        review['alternate'] = dict(camera='front', video=members.pop('front'), archive_sha256=checksum)
    elif receipt_files is None:
        # Portable squat cameras arrive independently, without a live job
        # receipt. Bind every verified shared member, including both cameras'
        # media report, all measurements and notices. Equal settings or GLBs
        # alone cannot pair two different sets of evidence.
        common = {name: record for name, record in manifest['files'].items()
                  if name != manifest['presentation']['preview']}
        review['shared_files_sha256'] = digest(encoded(common))
    return review
