"""Lock the measured arm failure and the protected wrist and grip frames."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_elbow_diagnostics import arm_crossing_pairs
from hand_elbow_recovery import coordinate_held, local_corrective
from hand_grip_transport import PRIOR, TransportStudy


class CrossingWitnessTests(unittest.TestCase):
    def test_exact_pair_ids_use_weld_adjacency_and_the_existing_margin(self):
        points = np.array([[0.,0.,0.], [0.,1.,0.], [0.,0.,1.],
                           [-.001,.2,.3], [.001,.3,.3], [.001,.3,.4]])
        tri = np.array([[0,1,2], [3,4,5]])
        groups = (np.array([0]), np.array([1]), np.array([],dtype=int))
        proper, pairs = arm_crossing_pairs(points, tri, np.arange(6), groups)
        self.assertEqual(proper, 1)
        self.assertEqual(pairs.tolist(), [[0,1]])
        _, adjacent = arm_crossing_pairs(points, tri, np.array([0,1,2,0,4,5]), groups)
        self.assertEqual(adjacent.tolist(), [])


@unittest.skipUnless((PRIOR/'control.glb').is_file(), 'Reviewed MPFB elbow fixture not installed')
class ElbowRecoveryFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = TransportStudy()

    def test_exact_held_crossing_list_and_compressed_edges(self):
        s = self.study
        proper, pairs = arm_crossing_pairs(s.base['posed'], s.tri, s.grip.study.weld, s.groups)
        self.assertEqual((proper,len(pairs)), (113,98))
        self.assertEqual(len(s.reference_witness['elbow']['compressed']), 21)
        self.assertIn([61045,63186], pairs.tolist())

    def test_coordinated_roundtrip_keeps_palm_and_equipment_targets(self):
        s = self.study
        with TemporaryDirectory() as temp:
            case, audit = coordinate_held(s, Path(temp)/'coordinated.glb', -46.622805467931826)
        self.assertEqual(audit['bind_relative_roll_reduction_target_deg'], 30.)
        self.assertLess(audit['joint_pivot_translation_m']['wrist.L'], 1e-6)
        np.testing.assert_array_equal(case['world'][s.equipment], s.base['world'][s.equipment])
        for ids in s.contact_ids.values():
            np.testing.assert_allclose(case['posed'][ids], s.base['posed'][ids], atol=1e-6, rtol=0)

    def test_local_morph_bakes_the_elbow_and_preserves_every_grip_vertex(self):
        s = self.study
        with TemporaryDirectory() as temp:
            case, audit = local_corrective(s, Path(temp)/'corrective.glb', s.base)
        self.assertGreater(audit['position_vertices'], 0)
        self.assertGreater(audit['max_corrective_displacement_m'], .001)
        for ids in s.contact_ids.values():
            np.testing.assert_array_equal(case['posed'][ids], s.base['posed'][ids])
