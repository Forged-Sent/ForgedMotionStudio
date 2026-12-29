"""Fast PR checks with standard Python and Node only. No Studio installs or private media."""

from pathlib import Path
import os
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def node_candidates():
    """An explicit override is authoritative; otherwise inspect installed Node executables."""
    override = os.environ.get('FMS_NODE')
    if override:
        yield Path(override)
        return
    name = 'node.exe' if os.name == 'nt' else 'node'
    first = shutil.which('node')
    if first:
        yield Path(first)
    if os.name == 'nt' and os.environ.get('ProgramFiles'):
        yield Path(os.environ['ProgramFiles']) / 'nodejs' / name
    for directory in os.environ.get('PATH', '').split(os.pathsep):
        if directory:
            yield Path(directory) / name


def select_node():
    """Match CI's Node 22 and prove the actual module flag works before Python tests."""
    inspected = []
    seen = set()
    for candidate in node_candidates():
        if not candidate.is_absolute() or not candidate.is_file():
            continue
        path = candidate.resolve()
        if path in seen:
            continue
        seen.add(path)
        try:
            version = subprocess.run([str(path), '--version'], capture_output=True,
                                     text=True, timeout=10, check=True).stdout.strip()
            if version.split('.')[0] != 'v22':
                inspected.append(f'{path}: {version}')
                continue
            subprocess.run([str(path), '--experimental-default-type=module', '-e',
                            'export {};'], capture_output=True, timeout=10, check=True)
        except (OSError, subprocess.SubprocessError) as error:
            inspected.append(f'{path}: {type(error).__name__}')
            continue
        return str(path)
    raise RuntimeError('Node.js 22 with ES module flag support is required by the source gate. '
                       'Set FMS_NODE to the absolute path to a supported node executable. '
                       'Inspected: ' + ('; '.join(inspected) or 'no executable found'))


def main():
    node = select_node()
    print(f'Source gate Node: {node}', flush=True)
    # Select spec checks by name to leave asset existence to the separate full suite.
    specs = ('exercises_exist', 'filename_matches_id', 'required_fields', 'every_muscle_is_paintable',
             'keyframes_are_a_full_normalised_rep', 'bone_transforms_are_well_formed',
             'camera_override_is_a_side', 'props_are_buildable', 'equipment_agrees_with_prop')
    subprocess.run([
        sys.executable, '-S', '-X', 'utf8', '-m', 'unittest', '-v',
        'tests.test_consumer_bundle', 'tests.test_consumer_recipes', 'tests.test_consumer_studio',
        'tests.test_fns_crosswalk', 'tests.test_consumer_library', 'tests.test_consumer_decode',
        'tests.test_consumer_batch', 'tests.test_consumer_cache', 'tests.test_consumer_download',
        'tests.test_consumer_session', 'tests.test_consumer_host', 'tests.test_consumer_day',
        'tests.test_consumer_authoring', 'tests.test_consumer_studio_batch', 'tests.test_consumer_builds',
        'tests.test_animation_recipe', 'tests.test_add_exercise_batch', 'tests.test_source_gate',
        *('tests.test_specs.TestSpecs.test_' + name for name in specs),
    ], cwd=ROOT, check=True)
    subprocess.run([
        node, '--experimental-default-type=module', '--test', 'tests/consumer_media.test.mjs',
        'tests/consumer_clock.test.mjs', 'tests/consumer_preview.test.mjs', 'tests/consumer_planes.test.mjs',
        'tests/consumer_inspection.test.mjs',
        'tests/consumer_lookup.test.mjs', 'tests/consumer_cache.test.mjs', 'tests/consumer_session.test.mjs',
        'tests/consumer_host.test.mjs',
        'tests/consumer_authoring.test.mjs', 'tests/consumer_builds.test.mjs', 'tests/exercise_export.test.mjs',
        'tests/exercise_downloads.test.mjs', 'tests/exercise_films.test.mjs',
        'tests/exercise_recording.test.mjs',
        'tests/exercise_runs.test.mjs', 'tests/exercise_sources.test.mjs',
    ], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
