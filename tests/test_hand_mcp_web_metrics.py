import copy
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_mcp_web_metrics import prepare_web, measure_web, bisect_onset
from hand_deformation_lab import SOURCE, fixture, worlds
from hand_reference_contours import reference, hybrid


class WebMetricGeometryTests(unittest.TestCase):
    def test_rigid_rotation_does_not_create_frame_reversal(self):
        rest = np.array([[0., 0, 0], [1., 0, 0], [0., 1, 0], [1., 1, 0]])
        triangles = np.array([[0, 1, 2], [1, 3, 2]])
        data = dict(names=['joint'], joints=[0], ibm=np.eye(4)[None],
                    attributes=dict(JOINTS_0=np.zeros((4, 4), dtype=int),
                                    WEIGHTS_0=np.tile([1., 0, 0, 0], (4, 1))))
        transform = np.diag([-1., 1, -1, 1])
        transform[:3, 3] = [4, 2, 3]
        posed = rest @ transform[:3, :3].T + transform[:3, 3]
        prepared = prepare_web(rest, triangles, data, witness=(1, 2))
        report = measure_web(rest, posed, triangles, data, {0: transform}, prepared)
        for face in report['one_ring']['faces']:
            self.assertAlmostEqual(face['area_ratio'], 1)
            self.assertAlmostEqual(face['transported_frame_normal_dot'], 1)
            self.assertFalse(face['transported_frame_reversal'])
            # The posed normal actually faces opposite the original +Z normal.
            self.assertLess(face['posed_normal'][2], 0)
        shared = next(e for e in report['one_ring']['signed_dihedrals'] if e['manifold_interior'])
        self.assertAlmostEqual(shared['wrapped_change_degrees'], 0)
        self.assertFalse(report['sampled_root_separation']['available'])

    def test_bisection_requires_real_bracket(self):
        result = bisect_onset(lambda angle: 1 - angle / 100, 0, 60, iterations=25)
        self.assertLessEqual(result['passing_parameter'], 50)
        self.assertGreater(result['failing_parameter'], 50)
        self.assertLess(result['failing_parameter'] - result['passing_parameter'], 2e-6)
        with self.assertRaises(ValueError):
            bisect_onset(lambda _: .8, 0, 60)
        with self.assertRaises(ValueError):
            bisect_onset(lambda _: np.nan, 0, 60)

    def test_coincident_seam_gap_is_reported_without_welding_geometry(self):
        rest = np.array([[0., 0, 0], [1., 0, 0], [0., 1, 0],
                         [1., 1, 0], [0., 0, 0]])
        triangles = np.array([[0, 1, 2], [4, 2, 3]])
        data = dict(names=['joint'], joints=[0], ibm=np.eye(4)[None],
                    attributes=dict(JOINTS_0=np.zeros((5, 4), dtype=int),
                                    WEIGHTS_0=np.tile([1., 0, 0, 0], (5, 1))))
        posed = rest.copy()
        posed[4, 2] = .002
        prepared = prepare_web(rest, triangles, data, witness=(0, 1))
        report = measure_web(rest, posed, triangles, data, {0: np.eye(4)}, prepared)
        seam = report['coincident_rest_groups']['groups'][0]
        self.assertEqual(seam['vertices'], [0, 4])
        self.assertEqual(seam['rest_max_gap_m'], 0)
        self.assertAlmostEqual(seam['posed_max_gap_m'], .002)
        self.assertEqual(posed[4, 2], .002)


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class WebMetricMPFBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = fixture()
        cls.data, cls.translations, _ = reference(cls.case)
        cls.runtime = copy.deepcopy(cls.case['data'])
        cls.runtime['ibm'] = cls.data['ibm'].copy()
        cls.rest = cls.data['attributes']['POSITION']
        cls.triangles = cls.data['tri']
        cls.prepared = prepare_web(cls.rest, cls.triangles, cls.data)

    def test_actual_mcp_compression_is_not_called_inversion(self):
        angles = {'finger3-1.L': 60.}
        posed = hybrid(self.case, self.data, self.translations, angles, self.runtime)
        report = measure_web(self.rest, posed, self.triangles, self.data,
                             worlds(self.case, angles, translations=self.translations), self.prepared)
        self.assertAlmostEqual(report['witness']['ratio'], .49634596, places=6)
        self.assertEqual(report['witness']['incident_faces'], [74562, 74563])
        self.assertLess(report['one_ring']['minimum_ordinary_edge_ratio'], .5)
        self.assertTrue(all(f['transported_frame_normal_dot'] > .8 for f in report['one_ring']['faces']))
        self.assertTrue(all(not f['transported_frame_reversal'] for f in report['one_ring']['faces']))
        self.assertEqual(report['one_ring']['nondegenerate_faces_below_tenth_area'], 0)
        self.assertIn('finger3-1.L', report['influences']['38395'])

    def test_actual_witness_numerical_onset(self):
        a, b = self.prepared['witness']
        length = np.linalg.norm(self.rest[b] - self.rest[a])
        def ratio(angle):
            p = hybrid(self.case, self.data, self.translations,
                       {'finger3-1.L': angle}, self.runtime)
            return np.linalg.norm(p[b] - p[a]) / length
        bracket = bisect_onset(ratio, 59, 60, iterations=18)
        self.assertAlmostEqual(bracket['passing_parameter'], 59.42243, places=4)
        self.assertGreaterEqual(bracket['passing_ratio'], .5)
        self.assertLess(bracket['failing_ratio'], .5)


if __name__ == '__main__':
    unittest.main()
