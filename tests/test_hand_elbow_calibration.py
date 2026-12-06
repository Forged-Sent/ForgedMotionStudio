"""Regression witnesses for fixed-endpoint placement and calibrated elbow weights."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_elbow_calibration import calibrate_swivel, export_weights, improves
from hand_elbow_field import PREVIOUS, audit, crossing_depth, fold_clusters
from hand_elbow_weights import WeightField, separating_axes
from hand_grip_transport import TransportStudy


class CalibrationGeometryTests(unittest.TestCase):
    def test_known_plane_gap_and_gate_straddle(self):
        a = np.array([[[0.,0,0],[0,1,0],[0,0,1]]])
        gap,axis = separating_axes(a,a+[.002,.1,.1])
        self.assertAlmostEqual(gap.item(),.002)
        np.testing.assert_allclose(axis,[[1,0,0]])
        b = np.array([[-.003,.2,.2],[.002,.2,.3],[.002,.3,.2]])
        self.assertAlmostEqual(crossing_depth(np.vstack((a[0],b)),np.arange(6).reshape(2,3),np.array([[0,1]])).item(),.002)

    def test_clusters_join_welded_edges_without_joining_at_one_vertex(self):
        tri = np.array([[0,1,2],[3,4,5],[6,7,8],[9,10,11],[1,12,13],[14,15,16]])
        weld = np.arange(17)
        weld[[6,7]] = [0,2]
        self.assertEqual(fold_clusters(tri,weld,np.array([[0,1],[2,3],[4,5]])),[[0,1],[2]])


@unittest.skipUnless((PREVIOUS/'gate-a.json').is_file(),'Reviewed elbow archive unavailable')
class CalibratedFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = TransportStudy()
        cls.diag = audit(cls.study)

    def test_spine_pairs_and_uniform_weight_counterfactual(self):
        self.assertEqual([len(g['pairs']) for g in self.diag['clusters']],[35,31,24,8])
        self.assertEqual([len(g['immutable_pairs_on_mixed_support']) for g in self.diag['clusters']],[35,0,0,8])
        edges = self.diag['edge_terms']
        self.assertEqual(len(edges),21)
        self.assertGreater(min(e['uniform_blend_ratio'] for e in edges),.85)
        self.assertLess(min(e['actual_ratio'] for e in edges),.34)

    def test_swivel_fixes_wrist_and_preserves_input_payload(self):
        s = self.study
        with TemporaryDirectory() as tmp:
            case,detail = calibrate_swivel(s,self.diag,Path(tmp)/'pivot.glb')
        self.assertEqual(case['b'],s.base['b'])
        self.assertTrue(.013<detail['elbow_travel_m']<.015)
        np.testing.assert_allclose(case['world'][s.wrist],s.base['world'][s.wrist],atol=1e-6,rtol=0)
        for ids in s.contact_ids.values():
            np.testing.assert_allclose(case['posed'][ids],s.base['posed'][ids],atol=1e-6,rtol=0)

    def test_weight_gradient_and_round_trip_with_unchanged_weld_support(self):
        field = WeightField(self.study)
        pairs = field.local_pairs(field.base)
        self.assertEqual(len(pairs),55)
        pairs,normals = field.planes(pairs)
        x = .0004*np.sin(np.arange(len(field.ids)))
        direction = np.random.default_rng(11).normal(size=len(x))
        direction /= np.linalg.norm(direction)
        _,g = field.energy(x,pairs,normals)
        eps = 1e-7
        central = (field.energy(x+eps*direction,pairs,normals)[0]-field.energy(x-eps*direction,pairs,normals)[0])/(2*eps)
        self.assertAlmostEqual(central,g@direction,delta=1e-3)
        with TemporaryDirectory() as tmp:
            export = export_weights(field,x,self.study.base,Path(tmp)/'field.glb')
        np.testing.assert_allclose(export['posed'],field.points(x),atol=3e-7,rtol=0)

    def test_combination_rejects_depth_and_supplemental_regressions(self):
        import json
        from copy import deepcopy
        row = json.loads((PREVIOUS/'gate-a.json').read_bytes())['cases']['control']
        geometry = row['geometry']
        geometry.update(additional_swivel_pairs=[],swivel_boundary=geometry['elbow_deformation'],max_gated_straddle_m=.003)
        candidate = deepcopy(row)
        candidate['result']['arm_pairs'] -= 1
        self.assertTrue(improves(candidate,row))
        candidate['geometry']['additional_swivel_pairs'] = [[1,2]]
        self.assertFalse(improves(candidate,row))
        candidate['geometry']['additional_swivel_pairs'] = []
        candidate['geometry']['max_gated_straddle_m'] = .004
        self.assertFalse(improves(candidate,row))
