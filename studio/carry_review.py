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


def browser_review(data, expected=None):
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
            checks = {key: report[key] for key in
                      ('gait_pass', 'lower_shape_pass', 'upper_shape_pass', 'mount_pass', 'contact_pass')}
            if any(type(flag) is not bool for flag in checks.values()):
                raise ValueError('Invalid carry gate result')
            engineering = 'PARTIAL' if all(checks.values()) else 'BLOCKED'
            contact = 'PARTIAL' if checks['contact_pass'] else 'BLOCKED'
            if recipe['review']['engineering'] != engineering or recipe['equipment_contact']['status'] != contact:
                raise ValueError('Recipe verdict differs from the measured gates')
            names = dict(glb=outputs['glb'], side=outputs['loop'], front=outputs['front_loop'],
                         poster=outputs['poster'], geometry=geometry_ref)
            assets = {key: b64encode(archive.read(ref['path'])).decode('ascii') for key, ref in names.items()}
    except (BadZipFile, KeyError, TypeError, AttributeError, RuntimeError) as error:
        raise ValueError('Could not verify the carry ZIP and its required evidence') from error
    status = lambda passed: 'PASS' if passed else 'BLOCKED'
    return dict(variation=VARIATION, archive_sha256=digest(data), engineering=engineering,
                duration_s=plan['duration_s'], fps=plan['fps'], travel_m=plan['travel_m'], assets=assets,
                checks=[
                    f'Alternating sole support and {plan["travel_m"]:.2f} m travel · {status(checks["gait_pass"])}',
                    f'Left and right wrist mounts · {status(checks["mount_pass"])}',
                    f'Two complete grips · {contact}',
                    f'Lower-body skin deformation · {status(checks["lower_shape_pass"])}',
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
