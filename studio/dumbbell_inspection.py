"""Prepare the fixed standalone dumbbell for local 3D inspection."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'work/dumbbell-inspection'
OUTPUT = ROOT / 'outputs/equipment-inspection/dumbbell'
MODEL = 'dumbbell.glb'
NOTICE = 'licenses/PROJECT-MIT.txt'
GENERATOR = 'pipeline/build_exercise.py'
REFERENCE = 'reference-library/equipment/dumbbell.md'
BLENDER = ROOT / 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(record):
    return (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def read_json(path):
    return json.loads(path.read_bytes())


def compiled_inputs():
    pins = read_json(ROOT / 'studio/review/reviewed-files.json')
    reviewed_notices = read_json(ROOT / 'studio/review/setup-files.json')
    source_paths = [GENERATOR, REFERENCE, 'LICENSE', 'studio/dumbbell_inspection.py',
                    'studio/equipment_catalog.py', 'studio/equipment_catalog_validate.py',
                    'studio/heatsy_gltf.py', 'pipeline/qa_glb.py', 'studio/validate_gltf.mjs',
                    'node_modules/gltf-validator/package.json']
    inputs = {path: digest((ROOT / path).read_bytes()) for path in source_paths}
    for path, expected in [(GENERATOR, pins[GENERATOR]),
                           ('LICENSE', reviewed_notices['outputs/equipment-library/' + NOTICE])]:
        # The historical review fingerprints Windows checkouts. Git also supports LF.
        windows = (ROOT / path).read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        if digest(windows) != expected:
            raise ValueError(f'{path} differs from the reviewed procedural equipment source or license.')
    return inputs, pins['outputs/equipment-library/' + MODEL]


def export_in_blender(path):
    import bpy
    sys.path[:0] = [str(ROOT / 'studio'), str(ROOT / 'pipeline')]
    from equipment_catalog import definitions, export_geometry
    import build_exercise
    if bpy.app.version != (4, 5, 11):
        raise ValueError('Expected Blender 4.5.11 for this equipment fixture.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    item = next(item for item in definitions() if item['id'] == 'dumbbell')
    export_geometry(build_exercise, item, path)


def measure_delivery(folder, inputs, expected, build_id):
    from equipment_catalog import definitions
    from equipment_catalog_validate import measure_geometry
    model = folder / MODEL
    if digest(model.read_bytes()) != expected:
        raise ValueError('The generated dumbbell GLB differs from the reviewed model.')
    if digest((folder / NOTICE).read_bytes()) != inputs['LICENSE']:
        raise ValueError('The equipment notice differs from the project MIT license.')
    completed = subprocess.run(['node', 'studio/validate_gltf.mjs', str(model)], cwd=ROOT,
                               capture_output=True, text=True, timeout=60)
    if completed.returncode:
        raise ValueError('The local glTF validator failed: ' + (completed.stderr or completed.stdout)[-500:])
    validation = read_json(folder / (MODEL + '.gltf.json'))
    issues = validation['issues']
    if (validation['glb_sha256'] != expected or validation['status'] != 'PASS'
            or issues['numErrors'] or issues['numWarnings'] or issues['truncated']):
        raise ValueError('Standalone dumbbell failed its zero-error, zero-warning geometry gate.')
    item = next(item for item in definitions() if item['id'] == 'dumbbell')
    measurements = measure_geometry(model, item)
    item.pop('thumbnail')
    item['bounds'] = measurements['bounds']
    item['sha256'] = expected
    item['provenance']['generatorSha256'] = inputs[GENERATOR]
    return dict(schema='equipment-inspection/1', id=build_id, equipment=item, inputs=inputs,
                files={MODEL: expected, NOTICE: inputs['LICENSE']},
                reference=REFERENCE, geometry=measurements, blender='4.5.11',
                gltf=dict(validator=validation['validatorVersion'], exporter=validation['info']['generator'],
                          triangles=validation['info']['totalTriangleCount'], issues=issues),
                technical='PASS', visual='unreviewed', human='unapproved',
                redistribution='unreviewed', public_ready=False)


def prepare():
    inputs, expected = compiled_inputs()
    build_id = digest(encoded(dict(inputs=inputs, model_sha256=expected)))
    destination = OUTPUT / build_id
    for path in (WORK, destination):
        if path.resolve() != path:
            raise ValueError('The equipment build requires its own local output and work directories.')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix='run-') as scratch_name:
        scratch = Path(scratch_name)
        staging = scratch / 'delivery'
        (staging / 'licenses').mkdir(parents=True)
        cached = destination.exists()
        if cached:
            for name in (MODEL, NOTICE, 'manifest.json'):
                path = destination / name
                if path.resolve() != path or not path.is_file():
                    raise ValueError(f'Incomplete equipment inspection at {destination}. Restore {name} and retry.')
            shutil.copyfile(destination / MODEL, staging / MODEL)
            shutil.copyfile(destination / NOTICE, staging / NOTICE)
        else:
            if not BLENDER.is_file():
                raise ValueError('Preparing this dumbbell requires the Blender 4.5.11 installation in studio/README.md.')
            result = subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
                                     '-P', str(Path(__file__).resolve()), '--', str(staging / MODEL)],
                                    cwd=ROOT, env=dict(os.environ, BLENDER_USER_RESOURCES=str(scratch / 'blender')),
                                    capture_output=True, text=True, errors='replace', timeout=180)
            if result.returncode:
                raise ValueError('Blender could not export the dumbbell: ' + result.stdout[-600:])
            shutil.copyfile(ROOT / 'LICENSE', staging / NOTICE)
        manifest = encoded(measure_delivery(staging, inputs, expected, build_id))
        if compiled_inputs() != (inputs, expected):
            raise ValueError('Equipment build inputs changed during verification. Retry the build.')
        (staging / 'manifest.json').write_bytes(manifest)
        # The raw tool report contains the private scratch path and a run timestamp.
        (staging / (MODEL + '.gltf.json')).unlink()
        if not cached:
            try:
                staging.rename(destination)
            except OSError:
                if not destination.is_dir():
                    raise
        for name, wanted in {MODEL: expected, NOTICE: inputs['LICENSE'], 'manifest.json': digest(manifest)}.items():
            path = destination / name
            if path.resolve() != path or digest(path.read_bytes()) != wanted:
                raise ValueError(f'{path.relative_to(ROOT)} differs from the verified equipment build. Restore it and retry.')
    return dict(id=build_id, manifest_sha256=digest(manifest), model_sha256=expected, cached=cached)


if __name__ == '__main__':
    if '--' in sys.argv:
        export_in_blender(Path(sys.argv[sys.argv.index('--')+1]))
    else:
        try:
            print(json.dumps(prepare()))
        except ModuleNotFoundError as error:
            sys.exit(f'{error}. Check the dependencies in studio/README.md for {sys.executable}.')
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            sys.exit(str(error))
