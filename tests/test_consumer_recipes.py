"""Source-only film authoring, batch preflight and selection controls."""

from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_bundle import KEY, fixture, timeline_fixture
import consumer_bundle as bundle
import consumer_inventory as inventory
import consumer_recipes as recipes
import consumer_source as source
from exercise_variations import CARRY, CURL, HIGH_BAR, SQUAT, VARIATIONS, catalog
from fns_crosswalk import (BODYWEIGHT, CANDIDATES, DUMBBELLS, FULL, MOVEMENTS_SHA256, SCHEMA,
                           SETUPS, candidate, profiles, select_preview)
from squat_portable import CONTROL_SHA, digest, encoded


def inputs():
    return dict(schema=SCHEMA, movements_sha256=MOVEMENTS_SHA256, profiles=profiles(),
                pairs=[select_preview(*KEY)], public_ready=False)


class FilmRecipes(unittest.TestCase):
    def setUp(self):
        self.binding = select_preview(*KEY)
        self.front, self.assets = fixture()
        self.enterContext(timeline_fixture(self.assets))
        self.side = deepcopy(self.front)
        self.side['presentation']['camera'] = 'side'
        self.side['review_sha256'] = digest(b'other camera')
        pins = {s['review_sha256']: digest(encoded(s)) for s in (self.front, self.side)}
        self.enterContext(patch.dict(source.STUDIES, {SQUAT: pins}))
        self.entries = [recipes.recipe_for(self.binding, s) for s in (self.front, self.side)]
        self.film = self.entries[0]['film_id']
        self.book = recipes.catalog_for(self.entries)
        self.raw = encoded(self.book)
        self.first = (*KEY, SQUAT, 'first.zip', self.front['review_sha256'], 'front.png')
        self.second = (*KEY, SQUAT, 'second.zip', self.side['review_sha256'], 'side.png')

    def test_canonical_multi_film_catalog_reuses_real_delivery_identity(self):
        self.assertEqual(encoded(recipes.catalog_for(self.entries[::-1])), self.raw)
        self.assertEqual(self.book['distinct_variations'], 1)
        self.assertEqual(len({r['film_id'] for r in self.entries}), 2)
        selected = recipes.select_recipe(self.raw, digest(self.raw), self.film, *KEY)
        self.assertEqual(selected['requirements']['required_surfaces'], list(source.PATCHES))
        self.assertEqual(selected['rights_sha256'], digest(encoded(self.front['rights'])))
        self.assertEqual(selected['technique_review'], 'pending')
        for model in (True, False):
            raw, index = bundle.package(self.binding, self.front, self.assets, model)
            manifest, _ = bundle.reopen(raw, index, digest(index), *KEY)
            self.assertEqual(self.film, manifest['film_id'])
            bundle.match_selection(selected, manifest)
            with self.assertRaisesRegex(ValueError, 'selected recipe'):
                bundle.match_selection(self.entries[1], manifest)

    def test_no_implicit_first_camera_or_fallback_to_matching_text(self):
        for key in (('Bodyweight Squat', BODYWEIGHT), ('Goblet Squat', FULL),
                    ('Goblet Squat ', BODYWEIGHT), ('Push-Up', FULL), ('Farmer Carry', DUMBBELLS)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                recipes.select_recipe(self.raw, digest(self.raw), self.film, *key)
        for value in (None, '', self.film[:16], self.front['review_sha256'], '0' * 64):
            with self.subTest(value=value), self.assertRaises(ValueError):
                recipes.select_recipe(self.raw, digest(self.raw), value, *KEY)

    def test_plan_counts_slots_once_and_does_not_promote_warmups_or_equipment_substitutions(self):
        ids = ['Goblet Squat', 'Pause Squat', 'Farmer Carry', 'Push-Up']
        report = dict(inputs(), movement_ids=ids, pairs=[])
        for name in ids:
            for setup in SETUPS:
                pair = (candidate(name, setup) if (name, setup) in CANDIDATES else
                        dict(movementId=name, equipment=setup, mapping='unmapped', variation_id=None))
                report['pairs'].append(pair)
        days = [dict(day=i, exercises=[]) for i in range(1, 366)]
        days[0].update(warmup=[['Goblet Squat', 'excluded']], title='Goblet Squat',
                       exercises=[['Goblet Squat', '1'], ['Pause Squat', 'Goblet Squat'], ['Goblet Squat', '2']])
        days[364]['exercises'] = [['Farmer Carry', '3'], ['Push-Up', '4']]
        raw = encoded(days)
        with patch.object(inventory, 'WORKOUTS_SHA256', digest(raw)):
            result = inventory.coverage_for(report, raw, self.raw, digest(self.raw))
            with self.assertRaisesRegex(ValueError, 'workouts_forged'):
                inventory.coverage_for(report, raw + b' ', self.raw, digest(self.raw))
            with self.assertRaisesRegex(ValueError, 'catalog'):
                inventory.coverage_for(report, raw, self.raw, '0' * 64)
        self.assertEqual(result['summary']['exercise_slots'], 5)
        totals = result['summary']['setups']
        self.assertEqual(totals[BODYWEIGHT], dict(with_films=2, candidate_without_film=1, unmapped=2, approved=0))
        self.assertEqual(totals[DUMBBELLS], dict(with_films=0, candidate_without_film=2, unmapped=3, approved=0))
        self.assertEqual(totals[FULL], dict(with_films=0, candidate_without_film=1, unmapped=4, approved=0))
        row, = [r for r in result['candidates'] if r['film_ids']]
        self.assertEqual(row['day_and_slot'], [[1, 1], [1, 3]])
        self.assertEqual(len(row['film_ids']), 2)
        self.assertFalse(row['public_ready'])

    def test_plan_rejects_unknown_ids_and_malformed_positions_including_after_last_good_day(self):
        days = [dict(day=i, exercises=[['Goblet Squat', 'reps']]) for i in range(1, 366)]
        for last in [[], [dict(day=364, exercises=[])], [dict(day=365, exercises=[['Bodyweight Squat', 'x']])],
                     [dict(day=365, exercises=[['Goblet Squat']])], [dict(day=365, exercises=[['Goblet Squat', 1]])]]:
            raw = encoded(days[:-1] + last)
            with patch.object(inventory, 'WORKOUTS_SHA256', digest(raw)), self.assertRaises(ValueError):
                inventory.plan_slots(raw, ['Goblet Squat'])

    def test_digest_and_size_checked_before_parsing(self):
        with patch.object(recipes, 'json_record', side_effect=AssertionError):
            for raw, expected in [(self.raw, '0' * 64), (b'', digest(b'')),
                                  (b'x' * (recipes.MAX_CATALOG + 1), None)]:
                with self.assertRaisesRegex(ValueError, 'size or SHA-256'):
                    recipes.read_catalog(raw, expected or digest(raw))

    def test_rehashed_unselected_film_cannot_claim_rights_contact_or_approval(self):
        changes = [
            (('schema',), 'future'), (('film_id',), '0' * 64), (('source_sha256',), '0' * 64),
            (('rights_sha256',), '1' * 64), (('status',), 'APPROVED'), (('public_ready',), True),
            (('technique_review',), 'approved'), (('binding', 'mapping'), 'confirmed'),
            (('requirements', 'family'), 'carry'), (('requirements', 'equipment'), {'barbell': 1}),
            (('requirements', 'required_surfaces'), ['L_heel']), (('requirements', 'contact_profile'), 'stance-flight'),
            (('source', 'motion', 'sha256'), 'f' * 64), (('source', 'presentation', 'camera'), 'fixed'),
            (('source', 'rights', 'motion_license'), 'CC0'), (('source', 'evidence', 'samples'), 240),
            (('source', 'request', 'parameters', 'duration_s'), 3), (('source', 'rights', 'notices_sha256'), {}),
            (('source', 'review_sha256'), '1' * 64), (('source', 'request', 'equipment'), {'dumbbell': 1}),
            (('source', 'evidence', 'contact'), 'BLOCKED'), (('source', 'poster'), 'C:/private.png'),
            *[(('review', k), True) for k in recipes.human_gates()],
        ]
        for path, value in changes:
            data = deepcopy(self.book)
            row, = (r for r in data['recipes'] if r['film_id'] != self.film)
            for key in path[:-1]:
                row = row[key]
            row[path[-1]] = value
            raw = encoded(data)
            with self.subTest(path=path), self.assertRaises(ValueError):
                recipes.select_recipe(raw, digest(raw), self.film, *KEY)

    def test_duplicate_empty_oversize_noncanonical_and_foreign_catalogs(self):
        for change in [dict(schema='future'), dict(movements_sha256='0' * 64),
                       dict(recipes=[*self.entries, self.entries[0]]), dict(recipes=[]), dict(recipes=[None]),
                       dict(recipes=self.book['recipes'][::-1]), dict(recipes=self.entries * 51),
                       dict(distinct_variations=2), dict(public_ready=True), dict(generate=True)]:
            raw = encoded(dict(self.book, **change))
            with self.assertRaises(ValueError):
                recipes.read_catalog(raw, digest(raw))
        for raw in (self.raw + b' ', b'{"schema":"duplicate",' + self.raw[1:]):
            with self.assertRaises(ValueError):
                recipes.read_catalog(raw, digest(raw))

    def test_unregistered_and_blocked_last_rows_abort_before_any_file_access(self):
        bad = [
            (self.first, 'Duplicate'), ((*KEY, SQUAT, 'p', '0' * 64, 's'), 'Unregistered'),
            (('Tempo Squat', BODYWEIGHT, SQUAT, 'p', '0' * 64, 's'), 'No candidate'),
            ((*KEY, 'chair-squat', 'p', '0' * 64, 's'), 'No consumer profile'),
            (('Farmer Carry', DUMBBELLS, CARRY, 'p', '0' * 64, 's'), 'grip'),
            (('Push-Up', FULL, 'push-up', 'p', '0' * 64, 's'), 'wrist'),
            (('Jumping Jack', FULL, 'jumping-jack', 'p', '0' * 64, 's'), 'Landing'),
            (('Back Squat', FULL, HIGH_BAR, 'p', '0' * 64, 's'), 'Upper-back'),
            (('Biceps Curl', FULL, CURL, 'p', '0' * 64, 's'), 'elbow'),
        ]
        with patch.object(recipes, 'read_limited', side_effect=AssertionError):
            for item, reason in bad:
                with self.subTest(item=item), self.assertRaisesRegex(ValueError, 'Film 2.*' + reason):
                    recipes.compile_catalog(inputs(), [self.first, item])
            for rows in ([], [self.first] * 101):
                with self.assertRaises(ValueError):
                    recipes.compile_catalog(inputs(), rows)

    def test_batch_projects_each_verified_camera_and_never_writes_a_partial_report(self):
        with patch.object(recipes, 'read_limited', return_value=b'blob'), \
                patch.object(recipes, 'verified_inputs') as check:
            check.side_effect = [(self.front, {}, {}), (self.side, {}, {})]
            rows = [self.first, self.second]
            self.assertEqual(recipes.compile_catalog(inputs(), rows), self.book)
            self.assertEqual(check.call_count, 2)
            for failure in (ValueError('wrong poster'), PermissionError('private filename')):
                check.side_effect = [(self.front, {}, {}), failure]
                with self.assertRaisesRegex(ValueError, 'Film 2') as raised:
                    recipes.compile_catalog(inputs(), rows)
                self.assertNotIn('private filename', str(raised.exception))

    def test_live_capability_adapter_and_policy_supersede_a_saved_book(self):
        for target, change in [(VARIATIONS[SQUAT], {'family': 'carry'}),
                               (source.STUDIES, {SQUAT: {}}), (source.ADAPTERS, {SQUAT: None}),
                               (recipes.POLICIES, {SQUAT: recipes.POLICIES[HIGH_BAR]})]:
            with patch.dict(target, change), self.assertRaises(ValueError):
                recipes.read_catalog(self.raw, digest(self.raw))

    def test_matching_contact_label_alone_cannot_admit_new_or_reduced_surface_sets(self):
        family, equipment, label, surfaces = recipes.POLICIES[SQUAT]
        for name, required in [('new-contact', surfaces), (label, surfaces[:-1]), (label, surfaces + ('extra',))]:
            changed = deepcopy(self.front)
            changed['evidence']['contact_profile'] = name
            with patch.dict(recipes.POLICIES, {SQUAT: (family, equipment, name, required)}), \
                    patch.dict(source.STUDIES[SQUAT], {changed['review_sha256']: digest(encoded(changed))}):
                with self.assertRaisesRegex(ValueError, 'evidence verifier'):
                    recipes.recipe_for(self.binding, changed)
                with self.assertRaisesRegex(ValueError, 'evidence verifier'):
                    recipes.preflight(inputs(), [self.first])

    def test_duplicate_cli_selectors_rejected_before_io(self):
        args = ['consumer_bundle.py', 'verify', 'film.zip', '--movement-id', KEY[0], '--equipment', KEY[1],
                '--selection', 'recipes.json', digest(self.raw), self.film, '--probe',
                '--catalog', 'catalog.json', '--catalog-sha256', '0' * 64]
        for extra in [['--movement-id', 'Push-Up'], ['--equipment=Full Gym'], ['--probe'],
                      ['--selection', 'other', digest(self.raw), self.entries[1]['film_id']],
                      ['--catalog', 'other.json'], ['--catalog-sha256', 'f' * 64]]:
            stream = StringIO()
            with self.subTest(extra=extra), patch.object(sys, 'argv', args + extra), \
                    patch.object(bundle, 'read_limited', side_effect=AssertionError), redirect_stdout(stream), \
                    self.assertRaises(SystemExit) as stopped:
                bundle.main()
            self.assertEqual(stopped.exception.code, 1)
            reply = json.loads(stream.getvalue())
            self.assertEqual(reply['integrity'], 'NOT VERIFIED')
            self.assertIn('Repeated option', reply['error'])

    def test_registered_projection_still_requires_complete_contacts_notices_and_clock(self):
        for path, value in [(('rights', 'motion_license'), None), (('rights', 'notices_sha256'), {}),
                            (('motion', 'license'), None), (('motion', 'sha256'), 'x'),
                            (('evidence', 'sha256'), {}), (('evidence', 'contact_profile'), 'other'),
                            (('evidence', 'samples'), True), (('presentation', 'fps'), 25),
                            (('presentation', 'duration_s'), 3), (('presentation', 'camera'), 'other')]:
            changed = deepcopy(self.front)
            changed[path[0]][path[1]] = value
            with self.subTest(path=path), patch.dict(source.STUDIES[SQUAT], {
                    changed['review_sha256']: digest(encoded(changed))}), self.assertRaises(ValueError):
                recipes.recipe_for(self.binding, changed)

    def test_even_a_newly_registered_source_cannot_supply_extra_review_decisions(self):
        for name in ('appearance', 'technique_review', 'safety', 'artwork', 'release', 'confirmed',
                     'approved', 'human_approved', *recipes.human_gates()):
            changed = deepcopy(self.front)
            changed['approval'][name] = 'approved'
            with self.subTest(name=name), patch.dict(source.STUDIES[SQUAT], {
                    changed['review_sha256']: digest(encoded(changed))}), self.assertRaisesRegex(ValueError, 'approval'):
                bundle.package(self.binding, changed, self.assets, False)


class ContactEvidence(unittest.TestCase):
    def test_passing_labels_do_not_replace_strict_joint_measurements(self):
        limits = [('planted_drift_foot.L', .020), ('planted_drift_foot.R', .020),
                  ('root_closure_m', .005), ('max_joint_loop_degrees', 2)]
        checks = [dict(check=k, status='PASS', value=v, limit=v) for k, v in limits]
        report = dict(checks=checks, samples=121, status='PASS', glb_sha256='a'*64)
        source.check_strict_motion(report, 120, 'a'*64)
        for index, (_, maximum) in enumerate(limits):
            for edit in [dict(value=maximum + 1e-12), dict(value=-1e-12), dict(value=False),
                         dict(value=float('nan')), dict(value=float('inf')), dict(value=None),
                         dict(limit=maximum * 2), dict(status='FAIL'), dict(check='alternate')]:
                modified = deepcopy(report)
                modified['checks'][index].update(edit)
                with self.subTest(index=index, edit=edit), self.assertRaises(ValueError):
                    source.check_strict_motion(modified, 120, 'a'*64)
        for edit in [dict(checks=checks[:-1]), dict(checks=checks[:3] + checks[:1]), dict(checks=None),
                     dict(samples=120), dict(status='FAIL'), dict(glb_sha256='0'*64)]:
            with self.assertRaises(ValueError):
                source.check_strict_motion(dict(report, **edit), 120, 'a'*64)

    def test_passing_flags_cannot_hide_missing_witnesses_or_numerical_failures(self):
        patch_data = dict(vertices=12, witnesses=3, min_gap_mm=-1, max_gap_mm=1, max_travel_mm=1)
        knees = {k: dict(standing_reversal_m_s=.049, peak_m_s=1.3) for k in 'LR'}
        after = dict(vertices=70325, duration_s=4., samples=241, min_skin_height_mm=-1,
                     max_skin_loop_error_mm=.1, knee_speeds=knees, patches={k: dict(patch_data) for k in source.PATCHES})
        names = (*source.PATCHES, 'floor', 'mesh_closure', 'eased_knee_L', 'eased_knee_R')
        sole = dict(status='PASS', glb_sha256='h', control_sha256=CONTROL_SHA, identical_topology=True,
                    checks={k: True for k in names}, after=after,
                    before=dict(knee_speeds={k: dict(peak_m_s=1.) for k in 'LR'}))
        source.check_planted(sole, 4, 'h')
        for row, changes in [
            (sole, dict(glb_sha256='other', identical_topology=1, control_sha256='old')),
            (after, dict(samples=240, vertices=0, min_skin_height_mm=-1.00001, max_skin_loop_error_mm=.100001)),
            (after['patches']['R_forefoot'], dict(witnesses=0, min_gap_mm=-1.01, max_gap_mm=1.01,
                                                 max_travel_mm=1.000001)),
            (after['patches']['L_heel'], dict(max_gap_mm=True, max_travel_mm=float('nan'))),
            (knees['R'], dict(standing_reversal_m_s=.05, peak_m_s=1.30001)),
        ]:
            for key, value in changes.items():
                with self.subTest(key=key), patch.dict(row, {key: value}), self.assertRaises(ValueError):
                    source.check_planted(sole, 4, 'h')


class Inventory(unittest.TestCase):
    def test_requirements_are_not_passes_and_never_register_builders(self):
        before = catalog()
        report = dict(inputs(), summary={})
        with patch.object(inventory, 'check_local_sources'), patch.object(inventory, 'local_sources', return_value={}), \
                patch.object(inventory, 'fingerprint', return_value={'sha256': '0' * 64}), \
                patch.object(inventory, 'clip_inputs', side_effect=OSError('C:/private')):
            result = inventory.inventory_for(report)
        self.assertEqual(catalog(), before)
        self.assertNotIn(b'private"', encoded(result))
        self.assertEqual(len(result['variations']), 6)
        self.assertEqual([r['variation_id'] for r in result['variations'] if 'registered_reviews' in r], [SQUAT])
        for row in result['variations']:
            self.assertFalse(row['public_ready'] or any(row['review'].values()))
            self.assertNotIn('action', row)
            if row['variation_id'] in ('push-up', 'jumping-jack'):
                self.assertEqual(row['scope'], 'NOT VERIFIED')
                self.assertEqual(row['private_export'], 'BLOCKED')
        self.assertEqual(len(recipes.requirements(CARRY)['required_surfaces']), 14)
        self.assertEqual(len(recipes.requirements(CURL)['required_surfaces']), 6)
        self.assertNotEqual(recipes.requirements(HIGH_BAR), recipes.requirements(SQUAT))

    def test_diagnostic_readers_stay_separate_from_the_consumer_adapter(self):
        first = (CARRY, 'a', '0' * 64)
        with patch.object(inventory, 'check_zip') as reader:
            for rows in ([first, first], [first, (SQUAT, 'b', '1' * 64)]):
                with self.assertRaises(ValueError):
                    inventory.diagnostics(rows)
            reader.assert_not_called()
            reader.return_value = dict(engineering='PASS', motion_license='CC0-1.0 and MIT')
            with self.assertRaises(ValueError):
                inventory.diagnostics([first])


if __name__ == '__main__':
    unittest.main()
