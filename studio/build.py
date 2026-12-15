"""One local bodyweight build. Required failures return nonzero; never publishes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from validate_squat import sha
from synthetic_squat import generate, motion

ORIGINAL = ROOT/'outputs/bodyweight'
H264_OUTPUT = ('-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart')


def run(args, log=None, check=True, **kwargs):
    print(' '.join(str(a) for a in args), flush=True)
    if log:
        with Path(log).open('w', encoding='utf-8') as stream:
            return subprocess.run(args, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                  check=check, **kwargs)
    return subprocess.run(args, cwd=ROOT, check=check, **kwargs)


def encode_recording(frames, dest, fps, count):
    run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(fps), '-i',
         str(frames / '%04d.png'), '-frames:v', str(count), *H264_OUTPUT, str(dest)])


def finish_media(out=ROOT / 'outputs/bodyweight', frames_root=ROOT / 'work', *, views=('front', 'side', 'three')):
    preview = json.loads((out / 'preview.json').read_text())
    n, fps = preview['frame_count'], preview['fps']
    for view in views:
        dest = out / ('squat-technical.mp4' if view == 'three' else f'{view}.mp4')
        encode_recording(frames_root / f'frames-{view}', dest, fps, n)
        # Decode actual MP4 for review (not merely the pre-encode source frames).
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(dest), '-vf',
             rf'select=not(mod(n\,{max(1, n//6)})),scale=256:256,tile=6x1',
             '-frames:v', '1', str(out / f'{view}-mp4-strip.png')])
        if view in ('front', 'side'):
            run(['ffmpeg','-y','-v','error','-i',str(dest),'-vf',
                 f'scale=160:160,tile=10x{(n+9)//10}', '-frames:v','1',str(out/f'{view}-all-frames.png')])
    metadata = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
                        '-show_format', '-of', 'json', str(out / 'squat-technical.mp4')]))
    stream = metadata['streams'][0]
    mp4_duration = float(metadata['format']['duration'])
    # PSNR checks the encoded video against the exact viewer frames, every frame.
    stats = subprocess.run(['ffmpeg', '-v', 'info', '-i', str(out / 'squat-technical.mp4'),
        '-framerate', str(fps), '-i', str(frames_root / 'frames-three/%04d.png'), '-lavfi',
        '[0:v][1:v]psnr', '-frames:v', str(n), '-f', 'null', '-'], cwd=ROOT,
        capture_output=True, text=True, check=True).stderr
    import re
    match = re.search(r'average:([\d.]+|inf)', stats)
    psnr = float(match.group(1)) if match else 0
    ok = (abs(mp4_duration - preview['duration']) <= 1/fps and int(stream['nb_frames']) == n
          and psnr > 35 and stream['pix_fmt'] == 'yuv420p')
    report = dict(status='PASS' if ok else 'FAIL', glb_sha256=sha(out/'squat-technical.glb'),
                  mp4_sha256=sha(out/'squat-technical.mp4'), poster_sha256=sha(out/'squat-technical.png'),
                  duration=mp4_duration, frames=int(stream['nb_frames']), fps=stream['r_frame_rate'],
                  psnr_db=psnr, format=metadata, source='same final GLB rendered by studio/viewer.js')
    (out/'media.json').write_text(json.dumps(report, indent=2))


def provenance(out=ORIGINAL):
    motion = json.loads((ROOT/'motions/synthetic/squat.json').read_text())
    sources = ['pipeline/synthetic_squat.py', 'pipeline/build_exercise.py', 'studio/squat.json',
               'studio/viewer.js', 'studio/capture.mjs', 'studio/capture_evidence.mjs',
               'package-lock.json', 'motions/synthetic/squat.json']
    files = {p: sha(ROOT/p) for p in sources}
    character = ROOT/'work/toolchain/addons/mpfb/data'
    for p in [character/'3dobjs/base.obj', character/'rigs/standard/rig.default.json',
              character/'rigs/standard/weights.default.json']:
        files[str(p.relative_to(ROOT)).replace('\\', '/')] = sha(p)
    report = dict(upstream={'url':'https://github.com/AssiamahS/opengym3d',
        'commit':'ea3a60130fdcfb3c4771e44d09f84ebab4ee9bae','license':'MIT'},
        motion={k:motion[k] for k in ('source','license','technical_preview','limitations')},
        character={'name':'MPFB 2.0.16 core MakeHuman mesh, targets, default rig and weights',
        'asset_license':'CC0-1.0','addon_license':'GPL-3.0-or-later',
        'license_files':['licenses/MPFB-LICENSE.md','licenses/MPFB-ASSETS-CC0.md'],
        'third_party_assets':[]}, equipment=None, textures=None,
        input_sha256=files, glb_sha256=sha(out/'squat-technical.glb'),
        toolchain={'blender':'4.5.11','mpfb':'2.0.16','three':'0.170.0','python':sys.version,
                   'ffmpeg':subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]},
        public_ready=False, note='Synthetic engineering fixture; no capture accuracy or human approval claimed')
    (out/'provenance.json').write_text(json.dumps(report,indent=2))
    shutil.copytree(ROOT/'studio/licenses',out/'licenses',dirs_exist_ok=True)
    shutil.copy2(ROOT/'LICENSE',out/'licenses/OPENGYM-MIT.txt')
    shutil.copy2(ROOT/'studio/ATTRIBUTION.md',out/'ATTRIBUTION.md')


def build_original(out, work, progress=print):
    """Run every original proof stage, including discovery, against this output."""
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    # Invalidate any previous successful verdict before starting another build.
    (out/'validation.json').write_text(json.dumps({'technical_pass':False,'public_ready':False,'status':'BUILDING'}))
    progress('Running regression tests before building the original MPFB squat')
    run([sys.executable,'-m','unittest','discover','-s','tests','-v'],out/'tests.log')
    progress('Regenerating the original synthetic motion and exporting it in Blender')
    # A build must not overwrite the tracked authoring source. Compare the
    # freshly generated input, allowing Git's two checkout line endings.
    normalized = work/'motions/synthetic/squat.json'
    normalized.parent.mkdir(parents=True, exist_ok=True)
    motion.save(generate(), normalized)
    tracked = ROOT/'motions/synthetic/squat.json'
    if normalized.read_text() != tracked.read_text():
        raise ValueError('Generated motion differs from motions/synthetic/squat.json.')
    # Export the checkout's exact line endings as identified by provenance.
    shutil.copyfile(tracked, normalized)
    env=dict(os.environ,FITX_ECORCHE='0',FMS_EXPORT_ONLY='1',
             FITX_MOTIONS_DIR=str(work/'motions'), FMS_ADDONS=str(ROOT/'work/toolchain/addons'),
             BLENDER_USER_RESOURCES=str(work/'blender-user'))
    run([str(ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'),'-b','--factory-startup',
         '--python-exit-code','1','-P','pipeline/build_exercise.py','--','studio/squat.json',str(out)],
         out/'export.log',env=env)
    run(['node','studio/validate_gltf.mjs',str(out/'squat-technical.glb')])
    run([sys.executable,'pipeline/sheet_glb.py',str(out/'squat-technical.glb')])
    progress('Recording the original squat in three Chromium camera views')
    capture = [] if out == ORIGINAL else ['--staged-original', out.name]
    run(['node','studio/capture.mjs',*capture],out/'capture.log')
    progress('Checking decoded original media, provenance and exported motion')
    finish_media(out, work)
    provenance(out)
    run([sys.executable,'pipeline/validate_squat.py',str(out)])
    files = {str(p.relative_to(out)).replace('\\','/'):{'bytes':p.stat().st_size,'sha256':sha(p)}
             for p in out.rglob('*') if p.is_file() and p.name != 'bundle.json'}
    (out/'bundle.json').write_text(json.dumps({'local_only':True,'files':files},indent=2))
    print('Local technical preview complete; movement/appearance approval remains pending.')


def reserve_direct_build(out, work):
    """Protect legacy CLI paths before the first verdict, log or model write."""
    for view in ('front', 'side', 'three'):
        frames = work/('frames-' + view)
        if os.path.lexists(frames):
            raise FileExistsError(f'Capture evidence already exists at {frames}. Use a fresh workspace.')
    # Also arbitrates two simultaneous starts. Studio's private staging
    # folders have their own reservation in the timed builder.
    try:
        out.mkdir(parents=True)
    except FileExistsError as error:
        raise FileExistsError(f'Existing study at {out}. Use Exercise Studio for a new timed run.') from error


def main():
    reserve_direct_build(ORIGINAL, ROOT/'work')
    build_original(ORIGINAL, ROOT/'work')


if __name__ == '__main__':
    main()
