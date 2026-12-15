"""Export and qualify the phase-shaped MPFB air squat beside its low-arm control."""
import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import tomllib
import uuid

from build import finish_media, run
from squat_arm_clearance import measure as arm_clearance
from squat_contact import OUT as CONTACT, ROOT, sha
from squat_contact_build import BLENDER, dump, export_motion, verify_camera_videos
from squat_contact_measure import compare
from squat_counterbalance import generate
from squat_counterbalance_measure import measure
from squat_timed_build import build_lock, inputs
from squat_timing import MODEL, PARENT_SHA

OUT = ROOT / 'outputs/bodyweight-counterbalance'
MOTION = 'squat-counterbalance.json'


def export(out, work, parent):
    export_motion(out, work, generate(parent['squat-contact.json']), MOTION, 'Air squat - synthetic counterbalance study')


def provenance(out, parent):
    source = json.loads((out / MOTION).read_bytes())
    base = json.loads(parent['provenance.json'])
    files = ['pipeline/build_exercise.py', 'pipeline/motion.py', 'pipeline/sheet_glb.py',
             'pipeline/qa_glb.py', 'pipeline/anatomy_qa.py', 'pipeline/validate_squat.py',
             'studio/build.py', 'studio/squat.json', 'studio/squat_contact.py', 'studio/squat_contact_build.py',
             'studio/squat_contact_measure.py', 'studio/squat_contact_native.py', 'studio/hand_contact_geometry.py',
             'studio/hand_capabilities_validate.py', 'studio/hand_grip_motion_native.py', 'studio/head_support_validate.py',
             'studio/squat_arm_clearance.py', 'studio/squat_hinge_crossings.py',
             'studio/squat_counterbalance.py', 'studio/squat_counterbalance_measure.py',
             'studio/squat_counterbalance_build.py', 'studio/validate_gltf.mjs', 'studio/capture.mjs',
             'studio/capture_evidence.mjs', 'studio/viewer.js',
             'reference-library/exercises/squat/air-squat.md', 'package-lock.json', 'motions/synthetic/squat.json']
    hashes = {name: sha(ROOT / name) for name in files}
    for name, expected in base['input_sha256'].items():
        if name.startswith('work/toolchain/'):
            hashes[name] = sha(ROOT / name)
            if hashes[name] != expected:
                raise ValueError('Changed MPFB source: ' + name)
    hashes.update({name: sha(out/name) for name in ('recipe.json', MOTION)})
    hashes['outputs/bodyweight-contact/squat-contact.json'] = hashlib.sha256(parent['squat-contact.json']).hexdigest()
    tools = dict(blender=next(line for line in (out/'export.log').read_text().splitlines() if line.startswith('Blender 4.')),
                 mpfb=tomllib.loads((ROOT/'work/toolchain/addons/mpfb/blender_manifest.toml').read_text())['version'],
                 python=sys.version, numpy=importlib.metadata.version('numpy'), scipy=importlib.metadata.version('scipy'),
                 browser=json.loads((out/'preview.json').read_bytes())['browser'],
                 three=json.loads((ROOT/'node_modules/three/package.json').read_bytes())['version'],
                 ffmpeg=subprocess.check_output(['ffmpeg', '-version'], text=True).splitlines()[0])
    dump(out / 'provenance.json', dict(upstream=base['upstream'], character=base['character'], equipment=None,
         reference=base['reference'], motion={key: source[key] for key in ('source', 'license', 'limitations', 'technical_preview')},
         tools=tools, input_sha256=hashes, parent_sha256=PARENT_SHA, glb_sha256=sha(out / MODEL), public_ready=False))
    for name, data in parent.items():
        if name.startswith('licenses/') or name == 'ATTRIBUTION.md':
            (out / name).parent.mkdir(exist_ok=True)
            (out / name).write_bytes(data)
    with (out/'ATTRIBUTION.md').open('a', encoding='utf-8') as stream:
        stream.write('\nThis internal derivative adds a synthetic forearm reach and shallow backswing. '
                     'Its evidence uses the four ACE side-view phase cues recorded in the air-squat packet. '
                     'Reference images are excluded. Movement, anatomy and public use await review.\n')


def check_stills(out, digest):
    directory = out/'comparison'
    frames = json.loads((directory/'frames.json').read_bytes())
    keys = dict(standing=1, shallow=16, lowered=30, bottom=46, rising=62, returning=76)
    for label, expected in [('before', PARENT_SHA), ('after', digest)]:
        record = frames[label]
        if record['sha256'] != expected:
            raise ValueError('Comparison stills identify a different model: ' + label)
        required = {f'{view}-{phase}-{px}.png': (view, phase, px, frame/30)
                    for view in ('side', 'front') for phase, frame in keys.items() for px in (320, 960)}
        for row in record['frames']:
            name = row['file']
            if (required.pop(name) != (row['view'], row['phase'], row['pixels'], row['seconds'])
                    or sha(directory/label/name) != row['sha256']):
                raise ValueError('Changed frame or sampling time: ' + name)
        if required:
            raise ValueError('Missing comparison stills: ' + label)


def qualify(out, work, parent):
    export(out, work, parent)
    model = out / MODEL
    run(['node', 'studio/validate_gltf.mjs', str(model)])
    run([sys.executable, 'pipeline/sheet_glb.py', str(model)])
    env = dict(os.environ, BLENDER_USER_RESOURCES=str(work/'blender-user'))
    for script, destination in [('squat_contact_native.py', 'blender-parity.json'),
                                ('squat_hinge_crossings.py', 'crossings')]:
        run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1', '-P', 'studio/' + script,
             '--', str(model), str(out/destination)], out/(script + '.log'), env=env)
    for name, sampler, field, expected in (
        ('arm-path.json', measure, 'status', 'PASS'),
        ('sole-motion.json', compare, 'status', 'PASS'),
        ('arm-clearance.json', arm_clearance, 'sampled_surfaces_separated', True)):
        report = sampler(model)
        dump(out/name, report)
        if report[field] != expected:
            raise ValueError('Failed exported geometry check: ' + name)
    run(['node', 'studio/capture.mjs', '--counterbalance', out.name], out/'capture.log')
    check_stills(out, sha(model))
    finish_media(out, work)
    verify_camera_videos(out, work)
    media = json.loads(parent['media.json'])
    before = CONTACT / 'side.mp4'
    if sha(before) != media['camera_previews']['side']['sha256']:
        raise ValueError('Control side recording differs from the verified contact export')
    comparison = out/'comparison/side-before-after.mp4'
    run(['ffmpeg','-y','-v','error','-i',str(before),'-i',str(out/'side.mp4'),
         '-filter_complex','[0:v][1:v]hstack=inputs=2','-c:v','libx264','-crf','18',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(comparison)])
    provenance(out, parent)
    run([sys.executable, 'pipeline/validate_squat.py', str(out)])
    verdict = json.loads((out/'validation.json').read_bytes())
    checks = {'crossings/report.json': ('status', 'NO_ADDED_CROSSINGS'), 'blender-parity.json': ('status', 'PASS'),
              'arm-path.json': ('status', 'PASS'), 'sole-motion.json': ('status', 'PASS'),
              'arm-clearance.json': ('sampled_surfaces_separated', True)}
    digest = sha(model)
    for name, (field, expected) in checks.items():
        data = json.loads((out/name).read_bytes())
        if data['glb_sha256'] != digest or data[field] != expected:
            raise ValueError('Geometry verdict or identity mismatch: ' + name)
    crossing = json.loads((out/'crossings/report.json').read_bytes())
    if crossing['pair_file_sha256'] != sha(out/'crossings/face-pairs.npz'):
        raise ValueError('Proximal face pairs changed')
    verdict.update(fixture='mpfb-counterbalance', comparison_sha256=sha(comparison),
                   comparison_frames_sha256=sha(out/'comparison/frames.json'),
                   geometry_sha256={name:sha(out/name) for name in checks},
                   inherited_proximal_crossings=not crossing['candidate_intersection_free'])
    dump(out/'validation.json', verdict)


def build(repeat_export=False):
    out = ROOT/'work/squat-builds'/uuid.uuid4().hex
    work = out.with_name(out.name + '-counterbalance-work')
    out.mkdir(parents=True)
    print('Private build directory', out, flush=True)
    parent, revision = inputs()
    if repeat_export:
        export(out, work, parent)
        files = {name: sha(out/name) for name in (MODEL, MOTION, 'recipe.json')}
        if files != {name: sha(OUT/name) for name in files}:
            raise ValueError('The repeated Blender export or its inputs differ')
        dump(out/'reproduction.json', dict(status='PASS', sha256=files))
        return out
    try:
        qualify(out, work, parent)
        if inputs()[1] != revision:
            raise ValueError('Parent inputs changed during qualification.')
    except Exception:
        dump(out/'validation.json', dict(technical_pass=False, public_ready=False, status='FAILED'))
        raise
    with build_lock('counterbalance-install'):
        previous = out.with_name(out.name + '-previous')
        if (OUT.resolve() != ROOT/'outputs/bodyweight-counterbalance' or previous.resolve() != previous
                or out.resolve() != out or previous.exists()):
            raise ValueError('Unexpected study destination')
        # Keep every previous revision, including damaged or incomplete evidence.
        if OUT.exists():
            OUT.rename(previous)
        try:
            OUT.parent.mkdir(exist_ok=True)
            out.rename(OUT)
        except OSError:
            if previous.exists():
                previous.rename(OUT)
            raise
    return OUT


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeat-export', action='store_true', help='Rebuild pose, recipe and GLB against the qualified study')
    print(build(parser.parse_args().repeat_export))
