"""Read a sealed carry review with the existing animation recipe ZIP verifier."""

from base64 import b64encode
from io import BytesIO
import json
import re
from zipfile import BadZipFile, ZipFile

from animation_recipe import ROOT, verify_file, verify_recipe
from animation_recipe_archive import MAX_BYTES, digest, reopen


VARIATION = 'farmers-carry-two-dumbbells'
RUN = re.compile(r'carry-[a-z0-9]+(?:-[a-z0-9]+)*')
SOURCE_RECORDS = {'walk_clip_pack', 'attribution', 'equipment', 'handhold', 'mpfb', 'project', 'three', 'walk_cc0'}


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


def verify_archived_checks(archive, recipe, plan, plan_ref):
    if not SOURCE_RECORDS <= recipe['source_rights']['evidence'].keys():
        raise ValueError('The carry ZIP is missing required source and attribution records')

    evidence = recipe['review']['evidence']

    def report(name):
        return json.loads(archive.read(evidence[name]['path']))

    outputs = recipe['outputs']
    expected = {'carry': outputs['glb']['sha256'], 'control': evidence['gait_control']['sha256']}
    if {row['id']: row['sha256'] for row in plan['cases']} != expected:
        raise ValueError('The carry capture plan identifies different models')
    for case, model_hash in expected.items():
        gltf = report(case + '.glb.gltf.json')
        if gltf['glb_sha256'] != model_hash or gltf['issues']['numErrors'] != 0:
            raise ValueError('The carry ZIP has missing or failed glTF validation')

    native, browser = report('blender-parity.json'), report('browser.json')
    for readback in (native, browser):
        models = {row['id']: row['glb_sha256'] for row in readback['cases']}
        if (models != expected or readback['status'] != 'PASS' or readback['plan_sha256'] != plan_ref['sha256']
                or not re.fullmatch(r'[a-f0-9]{64}', readback['samples_sha256'])):
            raise ValueError('The carry ZIP has stale or failed consumer readback')
    if (native['samples_sha256'] != browser['samples_sha256']
            or browser['videos']['side']['sha256'] != outputs['loop']['sha256']
            or browser['videos']['front']['sha256'] != outputs['front_loop']['sha256']):
        raise ValueError('The carry ZIP recordings and consumer readbacks disagree')


def browser_review(data, expected=None, *, include_assets=True):
    if expected is not None and not re.fullmatch(r'[a-f0-9]{64}', expected):
        raise ValueError('Expected SHA-256 must contain 64 hexadecimal characters')
    try:
        recipe = reopen(data, VARIATION, expected)
        with ZipFile(BytesIO(data)) as archive:
            outputs = recipe['outputs']
            geometry_ref = recipe['equipment_contact']['evidence']['geometry']
            plan_ref = recipe['review']['evidence']['camera_plan']
            geom = json.loads(archive.read(geometry_ref['path']))
            plan = json.loads(archive.read(plan_ref['path']))
            motion = json.loads(archive.read(recipe['motion']['source']['path']))
            report = geom['cases']['carry']
            if (geom['schema'] != 'fms-carry-geometry/1' or geom['variation'] != VARIATION or
                    geom['motion_sha256'] != recipe['motion']['source']['sha256'] or
                    report['glb_sha256'] != outputs['glb']['sha256'] or plan['variation'] != VARIATION or
                    plan['duration_s'] != recipe['motion']['duration_s'] or plan['fps'] != 25 or
                    plan['playback'] != 'relative-repeat' or plan['travel_m'] != motion['travel_per_stride_m'][2] or
                    recipe['equipment_contact']['implements'] != {'dumbbell': 2} or report['samples'] != 201):
                raise ValueError('The carry reports disagree with their recipe')
            verify_archived_checks(archive, recipe, plan, plan_ref)
            checks = {key: report[key] for key in
                      ('gait_pass', 'lower_shape_pass', 'upper_shape_pass', 'mount_pass', 'contact_pass')}
            if any(type(flag) is not bool for flag in checks.values()):
                raise ValueError('Invalid carry gate result')
            engineering = 'PARTIAL' if all(checks.values()) else 'BLOCKED'
            contact = 'PARTIAL' if checks['contact_pass'] else 'BLOCKED'
            if recipe['review']['engineering'] != engineering or recipe['equipment_contact']['status'] != contact:
                raise ValueError('Recipe verdict differs from the measured gates')
            grip_checks = []
            if motion['schema'] in ('fms-carry-stride/2', 'fms-carry-stride/3'):
                transport = recipe['equipment_contact']['evidence']['attachments']
                if geom['profile'] != motion['schema'] or motion['grip_transport'] != transport:
                    raise ValueError('The carry recipe has different grip transport evidence')
                source = json.loads(archive.read(transport['path']))
                expected_profile = 'fms-neutral-grip-transport/' + ('2' if motion['schema'].endswith('/3') else '1')
                if (source['schema'] != expected_profile or
                        source['handhold_revision'] != motion['handhold_revision']):
                    raise ValueError('The grip proof differs from the stride’s inputs')
                grip_checks = grip_transport_checks(geom, source, report)
            elif motion['schema'] != 'fms-carry-stride/1' or 'grip_transport' in geom:
                raise ValueError('Unknown carry motion or geometry profile')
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
    receipt = json.loads((folder/'review-receipt.json').read_bytes())
    recipe_bytes = (folder/'recipe.json').read_bytes()
    if (receipt['variation'] != VARIATION or receipt['run'] != run or
            receipt['recipe_sha256'] != digest(recipe_bytes) or receipt['public_ready'] is not False):
        raise ValueError('Local recipe differs from its sealed receipt')
    recipe = json.loads(recipe_bytes)
    verify_recipe(recipe, VARIATION)
    motion = json.loads((ROOT/recipe['motion']['source']['path']).read_bytes())
    for item in motion['inputs']:
        verify_file(item, ROOT)
    with (folder/'review.zip').open('rb') as stream:
        selection = browser_review(stream.read(MAX_BYTES+1), receipt['archive_sha256'])
    if selection['engineering'] != receipt['engineering']:
        raise ValueError('Local and portable review verdicts differ')
    selection['download'] = '/' + (folder/'review.zip').relative_to(ROOT).as_posix()
    return selection
