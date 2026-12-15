"""Focused regressions for index pad diagnostics and evidence binding."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_final_index_contact import sample_grid, steering_axis
from hand_final_index_review import REQUIRED_GEOMETRY_GATES, confirmed_geometry, matching_cases
from hand_index_pad_diagnostics import enters_solid, face_margins
from hand_transverse_grip import CONTACT_BANDS


class IndexContactTests(unittest.TestCase):
    def test_one_bad_corner_fails_an_aligned_face(self):
        points = np.array([[[0, 1.001, 0], [.025, 1.001, 0], [.015, 1.003, .025]]])
        shaft = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.]])
        _, qualifies, gap, normal, span = face_margins(points, shaft, .07, .002)
        self.assertFalse(qualifies[0])
        self.assertLess(gap[0, 3], .002)
        self.assertGreater(gap[0, :3].max(), .002)
        self.assertTrue((normal <= -.5).all())
        self.assertTrue(span.all())
        points[0, 2, 1] = 1.001
        self.assertTrue(face_margins(points, shaft, .07, .002)[1][0])

    def test_triangle_solid_overlap_checks_between_vertices(self):
        face = np.array([[-2., 0., 0.], [2., 0., 0.], [0., 2., 0.]])
        normals = np.r_[np.eye(3), -np.eye(3)]
        offsets = np.ones(6)
        self.assertTrue((np.max(face @ normals.T - offsets, axis=1) > 0).all())
        self.assertTrue(enters_solid(face, normals, offsets))
        self.assertFalse(enters_solid(face + [0., 0., 1.], normals, offsets))
        self.assertFalse(enters_solid(face + [0., 0., 2.], normals, offsets))

    def test_approach_axis_sign_tracks_the_measured_target(self):
        flexion = np.array([0., 0., 1.])
        proximal = np.array([1., 0., 0.])
        pivot = np.zeros(3)
        point = proximal
        down, moment = steering_axis(flexion, proximal, pivot, point, point - .1 * flexion)
        up, reversed_moment = steering_axis(flexion, proximal, pivot, point, point + .1 * flexion)
        np.testing.assert_array_equal(down, [0., 1., 0.])
        np.testing.assert_array_equal(up, -down)
        self.assertAlmostEqual(moment, reversed_moment)
        self.assertGreater(moment, 0)

    def test_bounded_grid_reuses_one_sided_dip_limit(self):
        grid, bound = sample_grid([5., 64., 42., 0.], [(0., 70.), (0., 78.), (0., 42.)])
        self.assertEqual(len(grid), 980)
        self.assertEqual(bound, [(1., 9.), (58., 70.), (36., 42.), (-3., 3.)])
        self.assertIn((5., 64., 42., 0.), grid)

    def test_case_binding_rejects_stale_or_duplicate_consumer_rows(self):
        expected = {'control':'A', 'index-rejected':'B'}
        rows = [dict(id=key, glb_sha256=value) for key, value in expected.items()]
        matching_cases(rows, expected)
        with self.assertRaisesRegex(ValueError, 'exact case GLBs'):
            matching_cases([rows[0], dict(id='index-rejected', glb_sha256='stale')], expected)
        with self.assertRaisesRegex(ValueError, 'exact case GLBs'):
            matching_cases([*rows, rows[0]], expected)

    def test_seal_rejects_inconsistent_or_incomplete_geometry(self):
        checks = dict.fromkeys(REQUIRED_GEOMETRY_GATES, True)
        contacts = {name: {'passed':name != 'index'} for name in CONTACT_BANDS}
        row = dict(checks={**checks, 'patch_contacts':False}, contact=contacts, geometry_pass=False)
        self.assertFalse(confirmed_geometry(row))
        with self.assertRaisesRegex(ValueError, 'contradicts'):
            confirmed_geometry({**row, 'geometry_pass':True})
        with self.assertRaisesRegex(ValueError, 'disagrees'):
            confirmed_geometry({**row, 'checks':checks})
        missing = {name:value for name,value in row['checks'].items() if name != 'head_clearance'}
        with self.assertRaisesRegex(ValueError, 'Missing'):
            confirmed_geometry({**row, 'checks':missing})
