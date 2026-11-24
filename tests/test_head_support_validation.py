"""Surface contact cannot be inferred from markers or only nearest vertices."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from head_support_validate import (REPORT_ROOT, box_pairs, convex_components, crossings,
    deformation, influence_masks, nearest_surface, penetration_depth, report_path,
    segment_distances, surface_gap)


def cube(center):
    vertices=np.array([[-1,-1,-1],[-1,-1,1],[-1,1,-1],[-1,1,1],
                       [1,-1,-1],[1,-1,1],[1,1,-1],[1,1,1]],float)*.01+center
    faces=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],
                    [2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]])
    return vertices[faces]


class HeadSupportGeometry(unittest.TestCase):
    def test_distance_uses_face_interior_not_nearest_vertex(self):
        triangle=np.array([[[-1.,-1,0],[1,-1,0],[0,1,0]]])
        point=np.array([[0.,0,.004]])
        self.assertAlmostEqual(nearest_surface(point,triangle)[0],.004)
        self.assertGreater(np.linalg.norm(point-triangle[0],axis=1).min(),.9)

    def test_piercing_faces_have_zero_gap_even_when_all_vertices_are_far(self):
        a=np.array([[[-2.,-2,0],[2,-2,0],[0,2,0]]])
        b=np.array([[[0.,0,1],[0,0,-1],[0,.3,1]]])
        self.assertGreater(nearest_surface(a.reshape(-1,3),b).min(),.1)
        self.assertGreater(nearest_surface(b.reshape(-1,3),a).min(),.1)
        self.assertEqual(surface_gap(a,b),0.)
        self.assertEqual(crossings(a,b)['with_0_1mm_margin'],1)

    def test_edge_interiors_and_finite_endpoints(self):
        a=np.array([[-1.,0,0],[0,0,0]])
        b=np.array([[1.,0,0],[1,0,0]])
        c=np.array([[0.,-1,1],[2,-1,0]])
        d=np.array([[0.,1,1],[2,1,0]])
        np.testing.assert_allclose(segment_distances(a,b,c,d),[1,1])

    def test_separated_parallel_faces_and_conservative_broad_phase(self):
        a=np.array([[[0.,0,0],[1,0,0],[0,1,0]]]);b=a+[0,0,.004]
        self.assertAlmostEqual(surface_gap(a,b),.004)
        self.assertEqual(len(box_pairs(a,b,.005)),1)
        self.assertEqual(len(box_pairs(a,b,.003)),0)
        self.assertEqual(crossings(a,b)['proper_triangle_crossing_pairs'],0)

    def test_penetration_uses_actual_convex_faces_not_circumscribed_cylinder(self):
        triangles=np.concatenate([cube([-.1,0,0]),cube([0,0,0]),cube([.1,0,0])])
        components=convex_components(triangles)
        points=np.array([[.1,0,0],[.1,.009,0],[.1,.011,0],[.05,0,0]])
        np.testing.assert_allclose(penetration_depth(points,components),[.01,.001,0,0],atol=1e-12)

    def test_thumb_does_not_include_index_metacarpal(self):
        names=['wrist.L','metacarpal1.L','finger1-1.L','finger2-1.L','wrist.R']
        joints=np.column_stack([np.arange(5),np.zeros((5,3),int)])
        weights=np.tile([1.,0,0,0],(5,1))
        regions=influence_masks(names,joints,weights)
        self.assertTrue(regions['L']['palm'][1])
        self.assertFalse(regions['L']['digit1'][1])
        self.assertTrue(regions['L']['digit1'][2])
        self.assertFalse(regions['L']['palm'][2])
        self.assertFalse(regions['L']['hand'][4])

    def test_fold_and_absolute_deformation_remain_visible(self):
        rest=np.array([[0.,0,0],[.01,0,0],[0,.01,0]])
        posed=rest.copy();posed[:,1]*=.01
        record=deformation(rest,posed,np.array([[0,1,2]]),np.ones(3,bool))
        self.assertEqual(record['below_half'],1)
        self.assertEqual(record['triangles_below_tenth_area'],1)
        self.assertAlmostEqual(record['max_absolute_change_mm'],9.9)

    def test_empty_surfaces_and_baseline_output_fail_closed(self):
        with self.assertRaises(ValueError):surface_gap(np.empty((0,3,3)),cube([0,0,0]))
        with self.assertRaises(ValueError):report_path(REPORT_ROOT.parent/'contact-validation.json')
        with self.assertRaises(ValueError):report_path(REPORT_ROOT/'candidate.glb')
        self.assertEqual(report_path(REPORT_ROOT/'static/report.json'),(REPORT_ROOT/'static/report.json').resolve())


if __name__=='__main__':unittest.main()
