"""Package the verified local squat as a portable, content-addressed review ZIP."""
import hashlib
import io
import json
from zipfile import ZipFile, ZipInfo

from squat_contact import CONTROL_SHA, sha
from squat_timing import ARM_PATHS, COUNTERBALANCE, LOW_ARM, recipe_arm_path
from validate_squat import aggregate

SCHEMA = 'fms-squat-review/1'


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive_bytes(files):
    stream = io.BytesIO()
    with ZipFile(stream, 'w') as archive:
        for name, data in sorted(files.items()):
            # Stable timestamps, permissions, member order and compression mode.
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return stream.getvalue()


def payload_names(timed=False, arm_path=LOW_ARM):
    names = [
        'squat-technical.glb', 'recipe.json', ARM_PATHS[arm_path]['motion'], 'provenance.json', 'validation.json',
        'sole-motion.json', 'arm-clearance.json', 'blender-parity.json', 'strict-motion.json', 'viewer-parity.json',
        'squat-technical.glb.gltf.json', 'squat-technical.glb.qa.json', 'media.json',
        'ATTRIBUTION.md', 'licenses/MPFB-ASSETS-CC0.md', 'licenses/MPFB-LICENSE.md',
        'licenses/MPFB-CODE-GPL3.md', 'licenses/OPENGYM-MIT.txt', 'licenses/THREE-LICENSE.txt',
    ]
    if timed:
        names += ['build.json', 'timeline.json']
    elif arm_path == COUNTERBALANCE:
        names += ['arm-path.json', 'crossings/report.json']
    return names


def review_payload(out, timed=False, arm_path=LOW_ARM):
    model = 'squat-technical.glb'
    if timed:
        arm_path = recipe_arm_path(json.loads((out/'recipe.json').read_bytes()))
    source = ARM_PATHS[arm_path]
    motion = source['motion']
    files = {name:(out/name).read_bytes() for name in payload_names(timed, arm_path)}
    def record(name):
        return json.loads(files[name])
    model_hash = digest(files[model])
    reports = [key for key in files if key.endswith('.json')
               and key not in ('recipe.json', motion)]
    if any(record(name).get('glb_sha256') != model_hash for name in reports):
        raise ValueError('Evidence belongs to a different export')
    verdict = record('validation.json')
    fixture = f'mpfb-{arm_path}-timed' if timed else source['fixture']
    if (verdict.get('fixture') != fixture or not aggregate(out)['technical_pass']
            or verdict.get('technical_pass') is not True or verdict.get('movement_approved') is not False
            or verdict.get('appearance_approved') is not False or verdict.get('public_ready') is not False):
        raise ValueError('Requires passing local engineering checks and the unapproved review state')
    geometry = ('sole-motion.json','arm-clearance.json','blender-parity.json')
    if not timed and arm_path == COUNTERBALANCE:
        geometry += ('arm-path.json', 'crossings/report.json')
        crossings = record('crossings/report.json')
        if (record('arm-path.json')['status'] != 'PASS' or crossings['status'] != 'NO_ADDED_CROSSINGS'
                or crossings['parent_sha256'] != ARM_PATHS[LOW_ARM]['parent']
                or crossings['pair_file_sha256'] != sha(out/'crossings/face-pairs.npz')
                or verdict['inherited_proximal_crossings'] is not True):
            raise ValueError('Counterbalance parent lacks qualified arm path and inherited collision evidence')
    if verdict.get('geometry_sha256') != {name:digest(files[name]) for name in geometry}:
        raise ValueError('Contact evidence changed since validation')
    if (record('sole-motion.json')['status'] != 'PASS' or record('blender-parity.json')['status'] != 'PASS'
            or record('sole-motion.json')['control_sha256'] != CONTROL_SHA
            or record('arm-clearance.json')['sampled_surfaces_separated'] is not True):
        raise ValueError('Missing measured sole or arm clearance')
    provenance = record('provenance.json')
    for name in ('recipe.json', motion):
        input_path = 'outputs/bodyweight-contact/' + name if not timed and arm_path == LOW_ARM else name
        if digest(files[name]) != provenance['input_sha256'][input_path]:
            raise ValueError('Changed authored input: ' + name)
    identity = {'variation':'air-squat', 'fixture':fixture,
                'model_sha256':model_hash, 'motion_sha256':digest(files[motion])}
    if timed:
        recipe, build, timeline = (record(n) for n in ('recipe.json','build.json','timeline.json'))
        build_id = digest(encoded(recipe))
        duration = recipe['duration_s']
        if (any(r.get('build_id') != build_id or r.get('duration_s') != duration for r in (build,verdict,timeline))
                or timeline.get('status') != 'PASS' or verdict.get('timeline_sha256') != digest(files['timeline.json'])
                or model_hash != source['timed'][duration] or timeline.get('parent_glb_sha256') != source['parent']
                or build.get('arm_path') != arm_path or build.get('parent_glb_sha256') != source['parent']):
            raise ValueError('Timed build evidence does not identify the selected recipe')
        identity.update(build_id=build_id, duration_s=duration, arm_path=arm_path, parent_glb_sha256=source['parent'])
    return files, identity


def package(out, timed=False):
    files, identity = review_payload(out, timed)
    model = 'squat-technical.glb'
    media = json.loads(files['media.json'])
    index = dict(schema='fms-squat-archives/1', glb_sha256=identity['model_sha256'],
                 validation_sha256=digest(files['validation.json']), archives={})
    for view in ('front','side'):
        preview = view + '.mp4'
        members = {**files, preview:(out/preview).read_bytes()}
        video = media['camera_previews'][view]
        if video['status'] != 'PASS' or video['sha256'] != digest(members[preview]):
            raise ValueError('Changed or unverified recording: ' + preview)
        manifest = dict(schema='fms-squat-review/2' if timed else SCHEMA, asset_id=digest(encoded(identity)), identity=identity,
                        presentation={'camera':view,'preview':preview,'playback_rate':1},
                        model=model, recipe='recipe.json', motion=ARM_PATHS[identity.get('arm_path', LOW_ARM)]['motion'],
                        approval={'technical':'PASS','movement':'unapproved','anatomy':'unapproved',
                                  'redistribution':'unreviewed','public_ready':False},
                        files={n:{'sha256':digest(data),'bytes':len(data)} for n,data in members.items()})
        members['manifest.json'] = encoded(manifest)
        blob = archive_bytes(members)
        fingerprint = digest(blob)
        filename = f'air-squat-{view}-{fingerprint[:16]}.zip'
        path = out/filename
        path.write_bytes(blob)
        if sha(path) != fingerprint:
            raise OSError('Archive write verification failed')
        index['archives'][view] = dict(file=filename,sha256=fingerprint,preview_sha256=video['sha256'])
    # Existing revisioned archives may still be referenced by a saved setup.
    index_path = out/'review-archives.json'
    temp = index_path.with_suffix('.building')
    temp.write_bytes(encoded(index))
    temp.replace(index_path)
    return index
