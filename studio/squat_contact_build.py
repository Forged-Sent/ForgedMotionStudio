"""Rebuild the local MPFB contact study. The historical bodyweight proof is input."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib

from build import finish_media, reserve_direct_build, run
from squat_contact import CONTROL, OUT, ROOT, SOURCE, WORK, generate, motion, sha
from squat_contact_measure import compare
from squat_review_archive import package

BLENDER = ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'


def dump(path, record):
    path.write_text(json.dumps(record, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def export(out=OUT, work=WORK):
    export_motion(out, work, generate(), 'squat-contact.json', 'Air squat - synthetic low-arm contact study')


def export_motion(out, work, normalized, filename, title):
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    motion.save(normalized, out/filename)
    recipe = json.loads((ROOT/'studio/squat.json').read_text())
    recipe.update(name=title, mocap=filename)
    dump(out/'recipe.json', recipe)
    env = dict(os.environ, FITX_ECORCHE='0', FMS_EXPORT_ONLY='1',
               FMS_ADDONS=str(ROOT/'work/toolchain/addons'), FITX_MOTIONS_DIR=str(out),
               BLENDER_USER_RESOURCES=str(work/'blender-user'))
    run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
         '-P', 'pipeline/build_exercise.py', '--', str(out/'recipe.json'), str(out)],
        out/'export.log', env=env)


def provenance(out=OUT):
    # Carry the exact component identities and license notices from the control,
    # but verify model sources and fingerprint the new generator and inputs.
    control = json.loads((CONTROL.parent/'provenance.json').read_text())
    if control['glb_sha256'] != sha(CONTROL):
        raise ValueError('Provenance does not identify the control')
    inputs = {str(p.relative_to(ROOT).as_posix()): sha(p) for p in (
        SOURCE, CONTROL, ROOT/'studio/squat_contact.py',
        ROOT/'pipeline/build_exercise.py', ROOT/'studio/squat_contact_build.py',
        ROOT/'studio/viewer.js', ROOT/'studio/capture.mjs', ROOT/'studio/capture_evidence.mjs', ROOT/'package-lock.json',
        ROOT/'studio/squat_contact_measure.py', ROOT/'studio/squat_arm_clearance.py',
        ROOT/'studio/squat_review_archive.py', ROOT/'studio/squat_archive.js', ROOT/'studio/squat_contact_native.py',
        ROOT/'reference-library/exercises/squat/air-squat.md')}
    for name in ('recipe.json', 'squat-contact.json'):
        inputs[(OUT/name).relative_to(ROOT).as_posix()] = sha(out/name)
    for path, digest in control['input_sha256'].items():
        if path.startswith('work/toolchain/'):
            if sha(ROOT/path) != digest:
                raise ValueError('MPFB model input changed: ' + path)
            inputs[path] = digest
    source = json.loads((out/'squat-contact.json').read_text())
    blender = next(line for line in (out/'export.log').read_text().splitlines() if line.startswith('Blender 4.'))
    addon = ROOT/'work/toolchain/addons/mpfb/blender_manifest.toml'
    tools = dict(blender=blender, mpfb=tomllib.loads(addon.read_text(encoding='utf-8'))['version'],
                 python=sys.version, three=json.loads((ROOT/'node_modules/three/package.json').read_text())['version'],
                 browser=json.loads((out/'preview.json').read_text())['browser'],
                 ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0])
    dump(out/'provenance.json', dict(
        upstream=control['upstream'], character=control['character'], equipment=None,
        motion={k:source[k] for k in ('source','license','limitations','technical_preview')},
        input_sha256=inputs, glb_sha256=sha(out/'squat-technical.glb'),
        tools=tools, public_ready=False,
        reference={'id':'air-squat','included_media':False,'rights_review':'unreviewed',
                   'phase_stills':['ref.b56cc79a96e0','ref.064f21329530','ref.2987be4c6784','ref.76fa559a9f5b'],
                   'conflict':'StrengthLog ref.99b4a042d3bc shows clasped hands. This fixture follows the low, open-arm ACE sequence.',
                   'limits':'No measured joint angles, timed return, exact frontal view or human signoff.'}))
    shutil.copytree(ROOT/'studio/licenses', out/'licenses', dirs_exist_ok=True)
    shutil.copy2(ROOT/'LICENSE', out/'licenses/OPENGYM-MIT.txt')
    shutil.copy2(ROOT/'studio/ATTRIBUTION.md', out/'ATTRIBUTION.md')
    with (out/'ATTRIBUTION.md').open('a',encoding='utf-8') as note:
        note.write('\nThe local squat derivative uses the original synthetic leg and torso directions. '
                   'studio/squat_contact.py calibrates both feet on the MPFB control and authors low arm motion '
                   'and a standing speed ramp. The air-squat research packet records ACE side-view cues '
                   'and a different StrengthLog arm position. No third-party reference images are bundled.\n')


def verify_camera_videos(out=OUT, frames_root=WORK):
    """Bind each encoded camera to the exact GLB frames used to render it."""
    path = out/'media.json'
    report = json.loads(path.read_text())
    previews = {}
    for view in ('front','side'):
        video = out/(view+'.mp4')
        stream = json.loads(subprocess.check_output([
            'ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(video)
        ]))['streams'][0]
        stats = subprocess.run([
            'ffmpeg','-i',str(video),'-framerate','30','-i',str(frames_root/('frames-'+view)/'%04d.png'),
            '-lavfi','[0:v][1:v]psnr','-frames:v',str(report['frames']),'-f','null','-'
        ], capture_output=True, text=True, check=True).stderr
        match = re.search(r'average:([\d.]+|inf)', stats)
        psnr = float(match.group(1)) if match else 0
        if not (int(stream['nb_frames']) == report['frames'] and stream['r_frame_rate'] == '30/1'
                and stream['width'] == stream['height'] == 512 and psnr > 35):
            raise ValueError('Encoded camera failed frame or pixel parity: ' + view)
        previews[view] = dict(status='PASS',sha256=sha(video),psnr_db=psnr)
    report['camera_previews'] = previews
    dump(path, report)


def comparison_loop(out=OUT):
    control_video = CONTROL.parent/'side.mp4'
    pins = json.loads((ROOT/'studio/review/setup-files.json').read_text())
    if sha(control_video) != pins['outputs/bodyweight/side.mp4']:
        raise ValueError('Comparison requires the reviewed side recording')
    run(['ffmpeg','-y','-v','error','-i',str(control_video),'-i',str(out/'side.mp4'),
         '-filter_complex','[0:v][1:v]hstack=inputs=2','-c:v','libx264','-crf','18',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(out/'comparison/side-before-after.mp4')])


def finalize(out=OUT):
    provenance(out)
    model_hash = sha(out/'squat-technical.glb')
    geometry = [('sole-motion.json','status','PASS'), ('blender-parity.json','status','PASS'),
                ('arm-clearance.json','sampled_surfaces_separated',True)]
    for filename, key, expected in geometry:
        evidence = json.loads((out/filename).read_text())
        if evidence.get('glb_sha256') != model_hash or evidence.get(key) != expected:
            raise ValueError('Missing current geometry gate: ' + filename)
    run([sys.executable,'pipeline/validate_squat.py',str(out)])
    verdict = json.loads((out/'validation.json').read_text())
    verdict.update(fixture='mpfb-low-arm-contact', geometry_sha256={
        filename:sha(out/filename) for filename, _, _ in geometry})
    dump(out/'validation.json', verdict)
    package(out)


def build_contact(out, work, progress, *, export_only=False):
    dump(out/'validation.json', dict(technical_pass=False, public_ready=False, status='BUILDING'))
    try:
        progress('Generating the contact motion and exporting the MPFB model in Blender')
        export(out, work)
        if export_only:
            return
        glb = out/'squat-technical.glb'
        progress('Checking contact geometry, sole motion and arm clearance')
        run(['node','studio/validate_gltf.mjs',str(glb)])
        run([sys.executable,'pipeline/sheet_glb.py',str(glb)])
        sole = compare(glb)
        dump(out/'sole-motion.json', sole)
        if sole['status'] != 'PASS':
            raise ValueError(f"Sole or knee checks failed: {sole['checks']}")
        run([sys.executable,'studio/squat_arm_clearance.py',str(glb),str(out/'arm-clearance.json')])
        progress('Checking the contact model in native Blender')
        run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code','1',
             '-P','studio/squat_contact_native.py','--', str(glb),str(out/'blender-parity.json')],
            out/'native.log', env=dict(os.environ,BLENDER_USER_RESOURCES=str(work/'blender-user')))
        progress('Capturing the original and regenerated contact model in Chromium')
        capture = ['--contact'] if out == OUT else ['--staged-contact', out.name]
        run(['node','studio/capture.mjs',*capture], out/'capture.log')
        progress('Encoding and checking the contact recordings')
        finish_media(out=out, frames_root=work)
        verify_camera_videos(out, work)
        comparison_loop(out)
        progress('Validating contact evidence and packaging both review cameras')
        finalize(out)
    except Exception:
        dump(out/'validation.json', dict(technical_pass=False, public_ready=False, status='BUILD_FAILED'))
        raise
    return out


def build_staged(out, progress=print):
    """Build a complete parent bundle in a fresh, caller-named staging directory."""
    out = Path(out).absolute()
    if (not re.fullmatch(r'[0-9a-f]{32}', out.name)
            or out.resolve() != ROOT/'work/squat-builds'/out.name):
        raise ValueError('Expected a fresh local 32-hex contact staging directory')
    out.mkdir(parents=True, exist_ok=False)
    work = out.with_name(out.name + '-contact-work')
    work.mkdir(exist_ok=False)
    return build_contact(out, work, progress)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-only', action='store_true')
    args = parser.parse_args()
    reserve_direct_build(OUT, WORK)
    build_contact(OUT, WORK, print, export_only=args.export_only)


if __name__ == '__main__':
    main()
