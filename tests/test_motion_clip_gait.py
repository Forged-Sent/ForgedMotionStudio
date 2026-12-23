"""Alternating support must stay independent of exercise registration."""

from hashlib import sha256
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_gait import (ACTION_SHA, BAKE_SHA, CONTROL, CONTROL_SHA, FLOOR_BAND_M,
                              MOTION_SHA, RATE, SLIP_LIMIT_M, SOLES, check_take,
                              compare_contacts, constant_velocity_bound, sole_trace,
                              stride_phases, swing, translation_bound)
from motion_clip_holdout import source
from motion_clip_events import patch_reader
from motion_clip_geometry import anatomy, patches
from motion_clip_rig import ATHLETE_SHA
from motion_clip_sampled import check_study
from motion_clips import BASIC, NOTICE_SHA, PROFILES, candidate, encoded


class GaitTests(unittest.TestCase):
    def test_native_control_is_bound_to_the_unfitted_model_and_blocked_receipt(self):
        source_record = dict(asset='motion/cc0/jog', index=30, clip='Jog', license='CC0-1.0',
                             animation_sha256=ACTION_SHA, generation_state='research-only',
                             movement_approved=False, public_ready=False, notice=dict(sha256=NOTICE_SHA),
                             source=dict(sha256=BASIC.sha256))
        common = dict(variation=CONTROL, athlete_sha256=ATHLETE_SHA, motion_sha256=MOTION_SHA,
                      contacts='unqualified', public_ready=False, movement_approved=False)
        meta = dict(**common, generation_state='research-only', source_sha256=BASIC.sha256, source_clip='Jog',
                    source_receipt_sha256=sha256(encoded(source_record) + b'\n').hexdigest())
        record = dict(**common, schema='fms-gait-study/1', source=source_record, glb_sha256=CONTROL_SHA,
                      bake_sha256=BAKE_SHA, engineering='BLOCKED', contact_pass=False, playback='single-play',
                      appearance_approved=False, safety_approved=False, eligible_for_assessment=False)
        check_study(record, meta, CONTROL, CONTROL_SHA)
        for change in (dict(eligible_for_assessment=True), dict(public_ready=0), dict(safety_approved=True),
                       dict(contact_pass=True), dict(source=dict(source_record, index=80)),
                       dict(contacts='qualified'), dict(bake_sha256='0'*64), dict(playback='loop')):
            with self.assertRaises(ValueError):
                check_study(dict(record, **change), meta, CONTROL, CONTROL_SHA)
        with self.assertRaises(ValueError):
            check_study(record, dict(meta, source_receipt_sha256='f'*64), CONTROL, CONTROL_SHA)
        with self.assertRaises(ValueError):
            check_study(dict(record, glb_sha256='a'*64), meta, CONTROL, 'a'*64)

    def test_one_stance_per_foot_with_flight_even_if_right_leads(self):
        values = np.full((2, 8), .02)
        values[0, 1:3] = FLOOR_BAND_M
        values[1, 4:7] = -FLOOR_BAND_M
        for clock in (values, values[::-1]):
            result = stride_phases(dict(zip(SOLES, clock)))
            self.assertTrue(result['passed'])
            self.assertEqual(result['airborne_ticks'], [[0, 0], [3, 3], [7, 7]])
        for side, tick, height in [(0, 0, 0), (0, 3, 0), (0, 5, 0), (1, 7, 0),
                                   (0, 1, -.00101), (1, 5, .00101)]:
            bad = values.copy()
            bad[side, tick] = height
            self.assertFalse(stride_phases(dict(zip(SOLES, bad)))['passed'])
        for bad in [values[:1], np.full_like(values, np.nan), values.astype(bool)]:
            with self.assertRaises(ValueError):
                stride_phases(dict(zip(SOLES, bad)))

    def test_penetration_does_not_grant_support_or_reset_drift(self):
        ids = {'sole.L': np.array([5, 8]), 'sole.R': np.array([2])}
        points = np.zeros((7, 3, 3))
        points[:, :, 1] = .02
        points[1:4, :2, 1] = 0
        points[5, 2, 1] = 0
        self.assertTrue(sole_trace(ids, points, RATE)['passed'])
        points[2, 0, 1] = -.003
        points[2, :2, 0] = .0008
        points[3, :2, 0] = .0016
        result = sole_trace(ids, points, RATE)
        left = result['phases']['patches']['sole.L']
        self.assertEqual(left['supported_ticks'], [[1, 1], [3, 3]])
        self.assertEqual(left['penetration_ticks'], [[2, 2]])
        self.assertEqual(left['non_clear_ticks'], [[1, 3]])
        self.assertEqual(result['whole_stance']['sole.L']['max_drift_m'], .0016)
        self.assertEqual(result['patches']['sole.L']['vertex'], 8)
        self.assertFalse(result['passed'])

    def test_stationary_lowest_point_cannot_hide_material_slip(self):
        ids = {'sole.L': np.array([7, 9]), 'sole.R': np.array([1])}
        positions = np.zeros((6, 3, 3))
        positions[:, :, 1] = .02
        positions[1:3, :2, 1] = [0., .0005]
        positions[4, 2, 1] = 0.
        positions[2, 1, 2] = SLIP_LIMIT_M
        self.assertTrue(sole_trace(ids, positions, RATE)['passed'])
        positions[2, 1, 2] = .00101
        result = sole_trace(ids, positions, RATE)
        self.assertTrue(result['phases']['passed'])
        self.assertEqual(result['whole_stance']['sole.L']['max_drift_m'], 0.)
        self.assertEqual(result['patches']['sole.L']['vertex'], 9)
        self.assertFalse(result['passed'])
        with self.assertRaises(ValueError):
            sole_trace(ids, positions[:, :2], RATE)

    def test_bound_survives_common_translation_and_is_tight_for_two_witnesses(self):
        anchor = np.array([[0., 0., 0.], [.2, .0001, .2]])
        end = np.array([[.003, .0001, .004], [.197, 0., .196]])
        for offset in ([0, 0, 0], [4., 0, -1.]):
            bound = translation_bound(anchor, end + offset, [302, 47], 10, 12)
            self.assertAlmostEqual(bound['lower_bound_m'], .005)
            self.assertEqual(bound['vertices'], [302, 47])

    def test_one_constant_velocity_cannot_lock_an_accelerating_sole(self):
        path = np.array([[.0, .0], [.003, .004], [.0, .0]])
        linear = np.arange(3)[:, None] * [1.2, -.5] + [3., 4.]
        self.assertIsNone(constant_velocity_bound(path[:2], 7, 4))
        self.assertAlmostEqual(constant_velocity_bound(linear, 7, 4)['lower_bound_m'], 0.)
        for values in (path, path + linear):
            bound = constant_velocity_bound(values, 7, 4)
            self.assertEqual([bound[k] for k in ('start', 'interior', 'end', 'vertex')], [4, 5, 6, 7])
            self.assertAlmostEqual(bound['lower_bound_m'], .01 / 3)
        with self.assertRaises(ValueError):
            constant_velocity_bound(path * np.nan, 7, 4)

    def test_per_side_velocity_uses_entry_vertex_through_roll_and_resets_in_flight(self):
        ids = {'sole.L': np.array([15, 18]), 'sole.R': np.array([11])}
        points = np.zeros((11, 3, 3))
        points[:, :, 1] = .02
        points[1:4, :2, 1] = [[0., .0001], [.0001, 0.], [.0001, 0.]]
        points[2, 0, 0] = .009
        points[5:7, 0, 1] = 0.
        points[8:, 2, 1] = 0.
        result = sole_trace(ids, points, RATE)
        left, right = (result['constant_velocity_bounds'][k] for k in SOLES)
        self.assertEqual(len(left), 2)
        self.assertEqual(left[0]['vertex'], 15)
        self.assertAlmostEqual(left[0]['lower_bound_m'], .006)
        self.assertIsNone(left[1])
        self.assertEqual(right[0]['end'], 10)
        self.assertFalse(result['passed'])

    def test_swapping_sides_or_shifting_a_fractional_crossing_is_visible(self):
        def clock(left, right, events=()):
            return dict(rate_hz=RATE, samples=len(left), gaps_m=dict(zip(SOLES, (left, right))),
                        crossings=list(events))
        left, right = [.02, 0., .02, .02, .02], [.02, .02, .02, 0., .02]
        result = compare_contacts(clock(left, right), clock(right, left), {})
        self.assertFalse(result['phases_match'])
        self.assertEqual(result['different_ticks']['sole.R']['clear'], [[1, 1], [3, 3]])
        a = clock(left, right, [dict(tick=0, before_s=.1/RATE, after_s=.2/RATE)])
        b = clock(left, right, [dict(tick=0, before_s=.6/RATE, after_s=.7/RATE)])
        readers = dict(source=lambda t: {'sole.L': 0., 'sole.R': .02},
                       mpfb=lambda t: {'sole.L': .002, 'sole.R': .02})
        result = compare_contacts(a, b, readers)
        self.assertEqual(result['fractional_mismatches'], 1)
        self.assertFalse(result['phases_match'])
        b['samples'] += 1
        with self.assertRaises(ValueError):
            compare_contacts(a, b, readers)

    def test_checked_jog_has_opposed_swing_and_an_extra_left_touch_between_keys(self):
        data, _, receipt, clip, skin = source('jog')
        check_take(data, receipt)
        for change in (dict(clip='Walk'), dict(index=80), dict(movement_approved=True),
                       dict(animation_sha256='0'*64), dict(asset='motion/cc0/sprint')):
            with self.assertRaises(ValueError):
                check_take(data, dict(receipt, **change))
        with self.assertRaises(ValueError):
            check_take(dict(data, frames=[]), receipt)
        reader = patch_reader(clip, skin, patches(skin, 'stance-flight', True))
        self.assertEqual([i for i in range(218, 225) if reader(i/RATE)['sole.L'] <= FLOOR_BAND_M],
                         [219, 220, 221, 222, 223])
        self.assertLess(reader(577/RATE)['sole.L'], -.015)
        self.assertLess(reader(2369/RATE)['sole.R'], -.015)
        rows = [dict(time_s=t, **anatomy(clip.world(t), clip, True)) for t in (0., 14/24)]
        self.assertTrue(all(row['opposite_arm_forward'] for row in swing(rows).values()))
        self.assertFalse(swing(rows[:1])['R']['opposite_arm_forward'])
        for name in ('jog', 'jog-control'):
            self.assertNotIn(name, PROFILES)
            with self.assertRaises(ValueError):
                candidate(name)
