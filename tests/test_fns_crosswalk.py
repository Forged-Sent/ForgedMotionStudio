"""Source-only contract checks. No FNS checkout or movement inventory is bundled."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import fns_crosswalk as fns
from exercise_variations import catalog
from squat_portable import digest, encoded


def records():
    """A deliberately ambiguous fixture. Repeated labels cannot create mappings."""
    keys = {key for key, _ in fns.CANDIDATES} | {'Tempo Squat', 'Pause Squat', 'Back Squat'}
    keys.update('Test slot ' + str(i) for i in range(218 - len(keys)))
    data = {key: dict(byEquipment={setup: 'Bodyweight Squat' for setup in fns.SETUPS},
                      weightByEquipment={setup: 'none' for setup in fns.SETUPS}) for key in keys}
    for (key, setup), (_, title, weight) in fns.CANDIDATES.items():
        data[key]['byEquipment'][setup] = title
        data[key]['weightByEquipment'][setup] = weight
    data['Farmer Carry']['byEquipment'][fns.BODYWEIGHT] = 'Loaded Backpack Carry'
    return data


def audit_fixture(raw):
    # Isolate shape validation after the production fingerprint boundary.
    with patch.object(fns, 'MOVEMENTS_SHA256', digest(raw)):
        return fns.crosswalk(raw)


class CrosswalkTests(unittest.TestCase):
    def test_distinct_setup_pairs_and_no_new_builder(self):
        before = catalog()
        report = audit_fixture(encoded(records()))
        self.assertEqual(report['schema'], 'fms-fns-crosswalk/1')
        self.assertEqual(report['movement_ids'], sorted(records()))
        self.assertEqual(report['summary'], dict(
            movement_ids=218, mapped_ids=4, unmapped_ids=214, pairs=872, mapped_pairs=11,
            mappings=dict(unmapped=861, candidate=11, confirmed=0), private_preview_candidates=1,
            blocked_candidates=10, release_blocked_pairs=872, approved_pairs=0))
        by_key = {(r['movementId'], r['equipment']): r for r in report['pairs']}
        self.assertEqual(len(by_key), 872)
        self.assertEqual(by_key['Goblet Squat', fns.BODYWEIGHT], dict(
            movementId='Goblet Squat', equipment='Bodyweight Only', displayName='Bodyweight Squat',
            weightMode='none', variation_id='air-squat', mapping='candidate'))
        for setup in fns.SETUPS:
            for key, variation in [('Jumping Jack', 'jumping-jack'), ('Push-Up', 'push-up')]:
                self.assertEqual(by_key[key, setup]['variation_id'], variation)
                self.assertEqual(by_key[key, setup]['mapping'], 'candidate')
        self.assertEqual(by_key['Farmer Carry', fns.DUMBBELLS]['variation_id'], fns.CARRY)
        self.assertIsNone(by_key['Farmer Carry', fns.BODYWEIGHT]['variation_id'])
        self.assertEqual(by_key['Farmer Carry', fns.BODYWEIGHT]['displayName'], 'Loaded Backpack Carry')
        self.assertEqual(by_key['Tempo Squat', fns.BODYWEIGHT]['mapping'], 'unmapped')
        self.assertEqual(catalog(), before)
        self.assertEqual(len(before['variations']), 4)
        self.assertEqual({p['status'] for p in report['profiles'].values()}, set(fns.STATUSES) - {'APPROVED'})
        self.assertTrue(all(p['public_ready'] is False for p in report['profiles'].values()))

    def test_only_the_exact_preview_pair_can_select_media(self):
        for row in audit_fixture(encoded(records()))['pairs']:
            key = row['movementId'], row['equipment']
            if key == ('Goblet Squat', 'Bodyweight Only'):
                self.assertEqual(fns.select_preview(*key), row)
            else:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    fns.select_preview(*key)
        for key in [('Goblet Squat', 'bodyweight only'), ('Goblet Squat', 'Moon Base'),
                    ('Goblet Squat ', fns.BODYWEIGHT), ('Bodyweight Squat', fns.BODYWEIGHT),
                    ('air-squat', fns.BODYWEIGHT), ('goblet squat', fns.BODYWEIGHT)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                fns.select_preview(*key)

    def test_unknown_source_duplicate_id_and_invalid_setups(self):
        original = records()
        raw = encoded(original)
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            fns.crosswalk(raw)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            audit_fixture(b'{"Push-Up":{},' + raw[1:])
        for change in [lambda r: r.pop('Test slot 0'), lambda r: r.pop('Jumping Jack'),
                       lambda r: r['Push-Up']['byEquipment'].pop(fns.FULL),
                       lambda r: r['Goblet Squat']['byEquipment'].update({fns.BODYWEIGHT: 'Pause Squat'}),
                       lambda r: r['Farmer Carry']['weightByEquipment'].update({fns.HOME: 'none'}),
                       lambda r: r['Test slot 0']['byEquipment'].update({'Other': 'Push-Up'}),
                       lambda r: r['Test slot 1']['weightByEquipment'].update({fns.FULL: 'maybe'})]:
            changed = deepcopy(original)
            change(changed)
            with self.assertRaises(ValueError):
                audit_fixture(encoded(changed))

    def test_exact_diagnostic_keys_keep_specific_blockers(self):
        for movement_id, setup, reason in [('Push-Up', fns.FULL, 'wrist'),
                                           ('Jumping Jack', fns.HOME, 'Landing'),
                                           ('Farmer Carry', fns.DUMBBELLS, 'grip')]:
            with self.assertRaisesRegex(ValueError, reason):
                fns.select_preview(movement_id, setup)


if __name__ == '__main__':
    unittest.main()
