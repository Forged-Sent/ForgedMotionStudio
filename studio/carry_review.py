"""Read a sealed carry review with the existing animation recipe ZIP verifier."""

from base64 import b64encode
from copy import deepcopy
from io import BytesIO
import re
from zipfile import BadZipFile, ZipFile

from animation_recipe import ROOT, recipe_references, verify_file, verify_recipe
from animation_recipe_archive import MAX_BYTES, digest, reopen
from squat_portable import encoded, fields, json_record, require


VARIATION = 'farmers-carry-two-dumbbells'
RUN = re.compile(r'carry-[a-z0-9]+(?:-[a-z0-9]+)*')
SOURCE_RECORDS = {'walk_clip_pack', 'attribution', 'equipment', 'handhold', 'mpfb', 'project', 'three', 'walk_cc0'}
ARCHIVER = 'studio/animation_recipe_archive.py'
PARENT_ARCHIVER_SHA = '0f2a0c72a9aa775c9676d0f0f4b6437ab8a9f22e5122c8e3ec2a61dd0b589cdd'
ARCHIVER_SHA = '18c9cb7b1d8985baa90d7242ec095cff0417ccb67f3aac7673a793cc52be4dd1'
GENERATOR = 'studio/athlete_carry_loaded.py'
GENERATOR_SHA = '7df020d66df0693a2ebcd543641eed2f43a8b48a03d469545c9e0e601caa633e'
HISTORICAL_GENERATORS = {
    'fms-carry-stride/3': 'f644fc838644a197f4d4689afb6dc7f2b29e3ce3d06fecd3c922ad82acff757e',
    'fms-carry-stride/4': '98f8f78721216d19154d7e47d1bb7b13b0e730965d4e4482b79a6f1c2c2e69ee',
}

PREVIOUS_STUDIES = {
    1.6: '032c779bda72c785b0b6b3cd3f6cce5ac738d09db1741b7bbd6ed1c43d38d8df',
    2: '47f11fcf75b75a1d5e3f043dcc8b8e33f93950bd7ede1a5f2b4fb36428a1b5a0',
}

EARLIER_V4_STUDIES = {
    1.6: '2245532aaefda6101c2f62fc5250b461ce3c82ccf2d541afa83191777c8da8ee',
    2: '681c425138580a9ba0d49e02902b99a482ef212d96b6b11e6b8388130b048ec0',
}

CARRY_STUDIES = {
    1.6: '07de1e5af97c9aae98777d112bb0f55f7b1c62c7b007767cdb6529425a550bc5',
    2: '63384c0163d4cb80c859846c96c7074496e0ce0c2992b3c46fc46a878e157beb',
}

# The same external inputs, named evidence, notices and review limits apply
# to the v3 and v4 strides. Only the dedicated receiver accepts v1 and v2.
EARLY_INPUTS = {
    ('fms-carry-stride/1', 1.6): '007bd7546b93ec2337a6a856c8c7ecee0b538e434fc431be39cb1b45c96c17e1',
    ('fms-carry-stride/1', 2): 'fb90085dc82f827544729f7d410dbc0a001b9051e7c8bb5e785df77734d2d700',
    ('fms-carry-stride/2', 1.6): 'dba76b542537bc96c3cd8c260474e71cd6a834a5dcbee385243c0173a351f08f',
}
# The early recipes bind file roles and notices, but their generated motion,
# geometry and recordings need independent identities just like the loaded studies.
EARLY_STUDIES = {
    ('fms-carry-stride/1', 1.6): ('dea98a00dabf51df9439162a8682c67097cb504aa6dd18fc597df00458654fca',
                                 '433fe5c1fc728a847416ce956b1a6a66bfd88daa4cdebca0ac1392f74f7522ed'),
    ('fms-carry-stride/1', 2): ('9d9aee2130a0d6bde01b4ca14a68013381cf79d47f821a2a3105b4857f871571',
                               'b7e7f3d26011b7a677d65d7dd5c22c3cd9c040355d042362c97b25556e10ce72'),
    ('fms-carry-stride/2', 1.6): ('60300a6a52f45a7dd80d9ab443db2c481962007df7582bb251e8be6478288e4c',),
}
LOADED_INPUTS = {
    1.6: '291e0d0eb5574526f9cae30e13c5cd95351456ada79ffacee5d7add0a9641a50',
    2: '3f6da09ee29a5763191387153e50d7902c8785b3e1f1610f7e7ead26ba6e9a13',
}


def check_recipe_inputs(recipe, profile):
    """Bind the complete role map, including the path and bytes of every notice."""
    frozen = deepcopy(recipe)
    folder = frozen['motion']['source']['path'].removesuffix('motion.json')
    require(re.fullmatch(r'outputs/animation-recipes/carry-[a-z0-9]+(?:-[a-z0-9]+)*/', folder),
            'Unknown carry recipe path')
    for path, ref in recipe_references(frozen, VARIATION).items():
        if path.startswith(folder):
            ref['path'] = './' + path[len(folder):]
            # Generated reports and exports are checked separately. Keep
            # the original hashes of all external inputs and rights files.
            if not (ref['path'].startswith('./licenses/') or ref['path'] == './ATTRIBUTION.md'):
                ref['sha256'] = None
    seconds = recipe['motion']['duration_s']
    expected = (LOADED_INPUTS.get(seconds) if profile in ('fms-carry-stride/3', 'fms-carry-stride/4')
                else EARLY_INPUTS.get((profile, seconds)))
    require(digest(encoded(frozen)) == expected,
            'Carry recipe paths, sources, rights or review limits differ from the reviewed stride')


def carry_study(archive, recipe, motion, geometry):
    """Compare the exact tracks, consumer evidence, model, recordings and inputs."""
    source = recipe['motion']['source']
    profile = motion['schema']
    outputs = recipe['outputs']
    model = archive.read(outputs['glb']['path'])
    fields(motion, variation=VARIATION, source_clip='Walk', source_license='CC0-1.0',
           source_asset=recipe['source_rights']['evidence']['walk_clip_pack'],
           source_normalized=recipe['review']['evidence']['normalized_walk'],
           duration_s=recipe['motion']['duration_s'], public_ready=False)
    fields(recipe['rig'], id='mpfb-default-163')
    fields(recipe['motion'], kind='synthetic', derivation='retargeted CC0 Walk')
    fields(recipe['source_rights'], status='documented', motion_license='CC0-1.0 and MIT')
    scope = ('One traveling stride. Gait, surface geometry, and wrist mounts are scoped engineering checks.'
             if profile == 'fms-carry-stride/1' else
             'One traveling stride with measured foot support and two mounted neutral grips.')
    fields(recipe['review'], engineering='BLOCKED', scope=scope)
    fields(recipe['equipment_contact'], implements={'dumbbell': 2}, status='BLOCKED',
           coverage='sampled stride', surfaces=['left and right sole to floor',
           'each palm, thumb and four fingers to its shaft', 'both implements to the athlete skin'])
    needle = source['sha256'].encode()
    require(model.count(needle) == 1, 'Carry model does not bind its motion')
    if profile in ('fms-carry-stride/1', 'fms-carry-stride/2', 'fms-carry-stride/3'):
        # v1 embeds the normalized Walk's directory. v2 and v3 embed the grip
        # directory. Validate each reference against the recipe before removing
        # just its run prefix. Keep the hashes, including every tool revision.
        key, name = (('source_normalized', 'source-walk.json') if profile == 'fms-carry-stride/1'
                     else ('grip_transport', 'grip-transport.json'))
        fields(motion[key], path=source['path'].removesuffix('motion.json') + name)
        motion = {**motion, key: dict(motion[key], path=name)}
        cases = geometry['cases']
        geometry = dict(geometry, motion_sha256=None, cases=dict(cases, carry=dict(cases['carry'], glb_sha256=None)))
        model_id = digest(model.replace(needle, b'0'*64))
    else:
        # v4 is reproducible. Compare all three complete file digests, with
        # no substitutions. reopen() verified each against the member bytes.
        motion = source['sha256']
        model_id = outputs['glb']['sha256']
        geometry = recipe['equipment_contact']['evidence']['geometry']['sha256']
    return digest(encoded(dict(motion=motion, model=model_id, geometry=geometry,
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


def check_stride_readback(readback, geometry, profile):
    """The first stride had a four-pose control. All later controls have five."""
    tools = {'Dumbbell.L': 'wrist.L', 'Dumbbell.R': 'wrist.R'}
    control = (0, 50, 125, 200) if profile == 'fms-carry-stride/1' else range(0, 201, 50)
    schedule = {'carry': range(0, 201, 25), 'control': control}
    for case, key in zip(readback['cases'], schedule, strict=True):
        poses = geometry['cases'][key]
        fields(case, id=key, glb_sha256=poses['glb_sha256'])
        require(len(poses['rows']) == 201, 'Incomplete carry pose sequence')
        for sample, index in zip(case['samples'], schedule[key], strict=True):
            errors = [sample['skin_m'], sample['joint_m'], *sample['equipment'].values()]
            require(type(sample['time']) in (int, float) and sample['time'] == poses['rows'][index]['time_s'] and
                    sample['equipment'].keys() == tools.keys() and
                    all(type(v) in (int, float) and 0 <= v < 1e-5 for v in errors),
                    'Carry consumer probe differs from the measured pose or exceeds tolerance')


def grip_transport_checks(geometry, provenance, report):
    transport = geometry['grip_transport']
    sides = transport['sides']
    contacts = {'palm', 'thumb', 'little'}
    support = 'skin_outside_thumb_identical'
    label_contacts = 'palm, thumb and little-finger contact'
    if provenance['schema'] == 'fms-neutral-grip-transport/2':
        contacts.add('ring')
        support = 'skin_outside_grip_identical'
        label_contacts = 'palm, thumb, ring and little-finger contact'
    elif provenance['schema'] != 'fms-neutral-grip-transport/1':
        raise ValueError('Unknown grip transport profile')
    if (set(sides) != {'L', 'R'} or set(provenance['sides']) != set(sides) or
            transport['samples'] != report['samples'] or
            transport['body_and_wrist_matrices_identical'] is not True or
            transport[support] is not True):
        raise ValueError('The grip transfer and matched stride evidence disagree')
    messages, unreached = [], {}
    for side, label in (('L', 'Left'), ('R', 'Right')):
        record = sides[side]
        source = provenance['sides'][side]
        if (source['hand'] != side or source['wrist'] != 'wrist.' + side or
                set(record['faces']) != contacts or source['source_patch_faces'] != record['faces'] or
                type(record['passed']) is not bool or report['contact_pass'] and not record['passed']):
            raise ValueError('The grip evidence has a different set of anatomical contacts')
        verdict = 'PASS' if record['passed'] else 'BLOCKED'
        messages.append(f'{label} {label_contacts} · {verdict}')
        if provenance['schema'] == 'fms-neutral-grip-transport/2':
            missing = record['unreached']
            if (not isinstance(missing, list) or any(name not in contacts | {'index', 'middle'} for name in missing) or
                    (missing and report['contact_pass'])):
                raise ValueError('Invalid unresolved carry pad evidence')
            if missing:
                unreached[label] = ', '.join(missing)
    if unreached:
        if len(unreached) == 2 and unreached['Left'] == unreached['Right']:
            messages.append('Pads missing both shafts · ' + unreached['Left'])
        else:
            messages.extend(f'{label} pads missing the shaft · {names}' for label, names in unreached.items())
    return messages


def verify_archived_checks(archive, recipe, plan, plan_ref, geometry, profile):
    if not SOURCE_RECORDS <= recipe['source_rights']['evidence'].keys():
        raise ValueError('The carry ZIP is missing required source and attribution records')

    evidence = recipe['review']['evidence']

    def report(name):
        return json_record(archive.read(evidence[name]['path']))

    outputs = recipe['outputs']
    expected = {'carry': outputs['glb']['sha256'], 'control': evidence['gait_control']['sha256']}
    fields(plan, schema='fms-animation-capture/1', root='root',
           equipment={'Dumbbell.L': 'wrist.L', 'Dumbbell.R': 'wrist.R'},
           capture_times=[i * recipe['motion']['duration_s'] / 4 for i in range(4)],
           cases=[dict(id=k, glb=k + '.glb', sha256=v) for k, v in expected.items()])
    for case, model_hash in expected.items():
        gltf = report(case + '.glb.gltf.json')
        fields(gltf, status='PASS', glb_sha256=model_hash)
        fields(gltf['issues'], numErrors=0)

    native, browser = report('blender-parity.json'), report('browser.json')
    fields(browser, errors=[])
    for readback in (native, browser):
        models = {row['id']: row['glb_sha256'] for row in readback['cases']}
        if (models != expected or readback['status'] != 'PASS' or readback['plan_sha256'] != plan_ref['sha256']
                or not re.fullmatch(r'[a-f0-9]{64}', readback['samples_sha256'])):
            raise ValueError('The carry ZIP has stale or failed consumer readback')
        check_stride_readback(readback, geometry, profile)
    if (native['samples_sha256'] != browser['samples_sha256']
            or browser['videos']['side']['sha256'] != outputs['loop']['sha256']
            or browser['videos']['front']['sha256'] != outputs['front_loop']['sha256']):
        raise ValueError('The carry ZIP recordings and consumer readbacks disagree')


def browser_review(data, expected=None, *, include_assets=True, loaded_only=False):
    if expected is not None and not re.fullmatch(r'[a-f0-9]{64}', expected):
        raise ValueError('Expected SHA-256 must contain 64 hexadecimal characters')
    try:
        recipe = reopen(data, VARIATION, expected)
        with ZipFile(BytesIO(data)) as archive:
            outputs = recipe['outputs']
            geometry_ref = recipe['equipment_contact']['evidence']['geometry']
            plan_ref = recipe['review']['evidence']['camera_plan']
            geom = json_record(archive.read(geometry_ref['path']))
            plan = json_record(archive.read(plan_ref['path']))
            motion = json_record(archive.read(recipe['motion']['source']['path']))
            profile = motion['schema']
            check_recipe_inputs(recipe, profile)
            if loaded_only and profile not in ('fms-carry-stride/3', 'fms-carry-stride/4'):
                raise ValueError('Choose a reviewed loaded carry stride')
            report = geom['cases']['carry']
            if (geom['schema'] != 'fms-carry-geometry/1' or geom['variation'] != VARIATION or
                    geom['motion_sha256'] != recipe['motion']['source']['sha256'] or
                    report['glb_sha256'] != outputs['glb']['sha256'] or plan['variation'] != VARIATION or
                    plan['duration_s'] != recipe['motion']['duration_s'] or plan['fps'] != 25 or
                    plan['playback'] != 'relative-repeat' or plan['travel_m'] != motion['travel_per_stride_m'][2] or
                    recipe['equipment_contact']['implements'] != {'dumbbell': 2} or report['samples'] != 201):
                raise ValueError('The carry reports disagree with their recipe')
            verify_archived_checks(archive, recipe, plan, plan_ref, geom, profile)
            checks = {key: report[key] for key in
                      ('gait_pass', 'lower_shape_pass', 'upper_shape_pass', 'mount_pass', 'contact_pass')}
            if any(type(flag) is not bool for flag in checks.values()):
                raise ValueError('Invalid carry gate result')
            engineering = 'PARTIAL' if all(checks.values()) else 'BLOCKED'
            contact = 'PARTIAL' if checks['contact_pass'] else 'BLOCKED'
            if recipe['review']['engineering'] != engineering or recipe['equipment_contact']['status'] != contact:
                raise ValueError('Recipe verdict differs from the measured gates')
            grip_checks = []
            if profile in ('fms-carry-stride/2', 'fms-carry-stride/3', 'fms-carry-stride/4'):
                transport = recipe['equipment_contact']['evidence']['attachments']
                local = dict(transport, path='grip-transport.json') if profile == 'fms-carry-stride/4' else transport
                if geom['profile'] != profile or motion['grip_transport'] != local:
                    raise ValueError('The carry recipe has different grip transport evidence')
                source = json_record(archive.read(transport['path']))
                expected_profile = 'fms-neutral-grip-transport/' + ('1' if profile == 'fms-carry-stride/2' else '2')
                if (source['schema'] != expected_profile or
                        source['handhold_revision'] != motion['handhold_revision']):
                    raise ValueError('The grip proof differs from the stride’s inputs')
                grip_checks = grip_transport_checks(geom, source, report)
            elif motion['schema'] != 'fms-carry-stride/1' or 'grip_transport' in geom:
                raise ValueError('Unknown carry motion or geometry profile')
            study = carry_study(archive, recipe, motion, geom)
            if profile in ('fms-carry-stride/3', 'fms-carry-stride/4'):
                studies = PREVIOUS_STUDIES
                if profile == 'fms-carry-stride/4':
                    # Both tool revisions bind the complete model, motion,
                    # geometry and media. Never normalize a changed source.
                    old = dict(path=ARCHIVER, sha256=PARENT_ARCHIVER_SHA) in motion['inputs']
                    studies = EARLIER_V4_STUDIES if old else CARRY_STUDIES
                require(study == studies[plan['duration_s']],
                        'The loaded carry differs from the reviewed stride, equipment or capture')
            else:
                require(study in EARLY_STUDIES.get((profile, plan['duration_s']), ()),
                        'The early carry differs from the reviewed stride, equipment or capture')
            names = dict(glb=outputs['glb'], side=outputs['loop'], front=outputs['front_loop'],
                         poster=outputs['poster'], geometry=geometry_ref)
            assets = {key: b64encode(archive.read(ref['path'])).decode('ascii')
                      for key, ref in names.items()} if include_assets else {}
    except (BadZipFile, KeyError, TypeError, AttributeError, RuntimeError) as error:
        raise ValueError('Could not verify the carry ZIP and its required evidence') from error
    status = lambda passed: 'PASS' if passed else 'BLOCKED'
    return dict(variation=VARIATION, archive_sha256=digest(data), engineering=engineering,
                duration_s=plan['duration_s'], fps=plan['fps'], travel_m=plan['travel_m'], assets=assets,
                checks=[
                    f'Alternating sole support and {plan["travel_m"]:.2f} m travel in {plan["duration_s"]:g} s'
                    f' · {status(checks["gait_pass"])}',
                    f'Left and right wrist mounts · {status(checks["mount_pass"])}',
                    *grip_checks,
                    f'Two complete grips · {contact}',
                    f'Lower-body skin deformation · {status(checks["lower_shape_pass"])}',
                    f'Decoded hand and forearm shape · {status(checks["upper_shape_pass"])}',
                    'The preview replays a measured two-step stride. Appearance and movement reviews are pending.',
                ])


def open_run(run):
    if not RUN.fullmatch(run) or len(run) > 70:
        raise ValueError('Invalid carry review name')
    folder = ROOT/'outputs/animation-recipes'/run
    receipt = json_record((folder/'review-receipt.json').read_bytes())
    recipe_bytes = (folder/'recipe.json').read_bytes()
    if (receipt['variation'] != VARIATION or receipt['run'] != run or
            receipt['recipe_sha256'] != digest(recipe_bytes) or receipt['public_ready'] is not False):
        raise ValueError('Local recipe differs from its sealed receipt')
    recipe = json_record(recipe_bytes)
    fields(recipe['motion']['source'], path=f'outputs/animation-recipes/{run}/motion.json')
    fields(receipt, contact=recipe['equipment_contact']['status'], engineering=recipe['review']['engineering'])
    with (folder/'review.zip').open('rb') as stream:
        data = stream.read(MAX_BYTES+1)
    selection = browser_review(data, receipt['archive_sha256'])
    with ZipFile(BytesIO(data)) as archive:
        require(archive.read('recipe.json') == recipe_bytes, 'The ZIP belongs to a different carry recipe')
    verify_recipe(recipe, VARIATION)
    motion = json_record((folder/'motion.json').read_bytes())
    for item in motion['inputs']:
        # Only allow the specific tool transition represented by a sealed
        # historical study, and still require the installed tool to match.
        if item == dict(path=ARCHIVER, sha256=PARENT_ARCHIVER_SHA):
            verify_file(dict(item, sha256=ARCHIVER_SHA), ROOT)
            selection['checks'].append('Historical stride · Current archive tool match NOT VERIFIED')
        elif item == dict(path=GENERATOR, sha256=HISTORICAL_GENERATORS.get(motion['schema'])):
            verify_file(dict(item, sha256=GENERATOR_SHA), ROOT)
            selection['checks'].append('Historical stride · Current generator match NOT VERIFIED')
        else:
            verify_file(item, ROOT)
    selection['download'] = '/' + (folder/'review.zip').relative_to(ROOT).as_posix()
    return selection
