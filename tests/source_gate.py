"""Fast PR checks with standard Python and Node only. No Studio installs or private media."""

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def main():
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
        'tests.test_animation_recipe', 'tests.test_add_exercise_batch',
        *('tests.test_specs.TestSpecs.test_' + name for name in specs),
    ], cwd=ROOT, check=True)
    subprocess.run([
        'node', '--experimental-default-type=module', '--test', 'tests/consumer_media.test.mjs',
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
