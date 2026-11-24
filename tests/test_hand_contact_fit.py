import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_contact_fit import shaft_rotation,lateral_distances,bounded_pattern_search,minimum_clearance_lift,output_path


class ContactFitGeometry(unittest.TestCase):
    def test_reproduction_run_uses_existing_strict_slug_guard(self):
        expected=Path(__file__).resolve().parents[1]/'outputs/hand-capabilities/alignment-fit-reproduce'
        self.assertEqual(output_path('alignment-fit-reproduce'),expected)
        for run in ('../alignment-fit','alignment-fit/other','C:/outside','','a'*62):
            with self.assertRaises(ValueError):output_path(run)

    def test_clearance_lift_merges_blocking_intervals_and_respects_limit(self):
        normals=np.r_[np.eye(3),-np.eye(3)];cube=dict(normals=normals,offsets=np.ones(6))
        lift=minimum_clearance_lift(np.array([[0.,0,0]]),[cube],[0,1,0],clearance=.1,maximum=2)
        self.assertAlmostEqual(lift,1.1000001)
        # The second vertex's forbidden interval overlaps the first, preventing an early false clearance.
        points=np.array([[0.,0,0],[0.,2,0]])
        self.assertIsNone(minimum_clearance_lift(points,[cube],[0,1,0],clearance=.1,maximum=2))
        self.assertAlmostEqual(minimum_clearance_lift(points,[cube],[0,1,0],clearance=.1,maximum=4),3.1000001)
        self.assertEqual(minimum_clearance_lift(np.array([[3.,0,0]]),[cube],[0,1,0],clearance=.1,maximum=4),0)

    def test_frame_preserves_measured_axis_and_is_proper_rotation(self):
        axis=np.array([1.,.2,-.1]);rotation=shaft_rotation(axis,[0,1,0])
        np.testing.assert_allclose(rotation[:,0],axis/np.linalg.norm(axis))
        np.testing.assert_allclose(rotation.T@rotation,np.eye(3),atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(rotation),1.)
        with self.assertRaises(ValueError):shaft_rotation([0,1,0],[0,1,0])

    def test_polygon_lateral_distance_accounts_for_interior_and_finite_ends(self):
        polygon=np.array([[-1.,-1],[1,-1],[1,1],[-1,1]])
        points=np.array([[0,0,0],[0,2,0],[3,2,0],[3,0,0]])
        np.testing.assert_allclose(lateral_distances(points,polygon,-2,2),[1,1,np.sqrt(2),np.sqrt(2)])

    def test_translation_fit_is_bounded_and_has_fixed_evaluation_budget(self):
        objective=lambda x:dict(objective_mm=float(np.linalg.norm(x-.01)))
        x,result,record=bounded_pattern_search(objective,[0,0,0],np.array([[-.005,.005]]*3))
        self.assertTrue(np.all(abs(x)<=.005))
        self.assertLessEqual(record['evaluations'],121)
        self.assertLess(result['objective_mm'],objective(np.zeros(3))['objective_mm'])


if __name__=='__main__':unittest.main()
