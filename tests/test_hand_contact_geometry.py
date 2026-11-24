"""Closest witnesses must lie on actual faces and survive rigid frame changes."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_contact_geometry import closest_surface
from head_support_validate import point_triangle_distances,surface_gap


class ClosestContactGeometry(unittest.TestCase):
    def assert_witness(self,result,hand,equipment):
        p=np.array(result['hand_point']);q=np.array(result['equipment_point'])
        self.assertAlmostEqual(result['gap_m'],float(np.linalg.norm(p-q)),places=13)
        for label,point,triangles in (('hand',p,hand),('equipment',q,equipment)):
            triangle=np.asarray(triangles)[result[label+'_face_index']]
            self.assertLess(point_triangle_distances(point[None],triangle[None])[0,0],1e-10)
            normal=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0]);normal/=np.linalg.norm(normal)
            np.testing.assert_allclose(result[label+'_normal'],normal,atol=1e-13)

    def test_face_piercing_returns_coincident_interior_witness(self):
        hand=np.array([[[-2.,-2,0],[2,-2,0],[0,2,0]]])
        equipment=np.array([[[.1,-.2,-1],[.1,-.2,1],[.1,1,0]]])
        result=closest_surface(hand,equipment)
        self.assertEqual(result['gap_m'],0)
        self.assert_witness(result,hand,equipment)
        self.assertTrue(all(np.linalg.norm(np.array(result['hand_point'])-vertex)>0.1 for vertex in hand[0]))

    def test_parallel_faces_have_edge_to_vertex_witness(self):
        hand=np.array([[[0.,0,0],[1,0,0],[0,1,0]]])
        equipment=np.array([[[.6,.6,.2],[1.6,.6,.2],[.6,1.6,.2]]])
        result=closest_surface(hand,equipment)
        self.assertAlmostEqual(result['gap_m'],np.sqrt(.06),places=12)
        np.testing.assert_allclose(result['hand_point'],[.5,.5,0],atol=1e-13)
        np.testing.assert_allclose(result['equipment_point'],[.6,.6,.2],atol=1e-13)
        self.assert_witness(result,hand,equipment)

    def test_skew_edges_need_interior_segment_witnesses(self):
        hand=np.array([[[-1.,0,0],[1,0,0],[0,-2,-2]]])
        equipment=np.array([[[0.,-1,1],[0,1,1],[2,0,3]]])
        result=closest_surface(hand,equipment)
        self.assertAlmostEqual(result['gap_m'],1,places=12)
        np.testing.assert_allclose(result['hand_point'],[0,0,0],atol=1e-13)
        np.testing.assert_allclose(result['equipment_point'],[0,0,1],atol=1e-13)
        self.assert_witness(result,hand,equipment)

    def test_coplanar_crossed_edges_and_parallel_separated_edges(self):
        hand=np.array([[[-2.,-.2,0],[2,-.2,0],[0,.2,0]]])
        equipment=np.array([[[-.2,-2,0],[.2,2,0],[.2,-2,0]]])
        result=closest_surface(hand,equipment)
        self.assertLess(result['gap_m'],1e-12)
        self.assert_witness(result,hand,equipment)
        equipment=hand+np.array([0,0,.003])
        self.assertAlmostEqual(closest_surface(hand,equipment)['gap_m'],.003,places=13)

    def test_indices_winding_and_unique_witness_transform_covariantly(self):
        a=np.array([[[-1.,0,0],[1,0,0],[0,-2,-2]]])
        b=np.array([[[0.,-1,1],[0,1,1],[2,0,3]]])
        hand=np.concatenate([a+30,a]);equipment=np.concatenate([b+60,b[:,::-1]])
        before=closest_surface(hand,equipment);self.assertEqual(before['hand_face_index'],1);self.assertEqual(before['equipment_face_index'],1)
        axis=np.array([1.,2,3]);axis/=np.linalg.norm(axis);x,y,z=axis
        k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);r=np.eye(3)+np.sin(.7)*k+(1-np.cos(.7))*(k@k)
        offset=np.array([2.,-3,4]);after=closest_surface(hand@r.T+offset,equipment@r.T+offset)
        self.assertAlmostEqual(before['gap_m'],after['gap_m'],places=12)
        for label in ('hand','equipment'):
            np.testing.assert_allclose(after[label+'_point'],np.array(before[label+'_point'])@r.T+offset,atol=1e-12)
            np.testing.assert_allclose(after[label+'_normal'],np.array(before[label+'_normal'])@r.T,atol=1e-12)
        self.assert_witness(after,hand@r.T+offset,equipment@r.T+offset)

    def test_random_surfaces_agree_with_existing_exact_gap(self):
        random=np.random.default_rng(732)
        for _ in range(20):
            a=random.normal(size=(4,3,3))*.01;b=random.normal(size=(5,3,3))*.01+np.array([.03,0,0])
            result=closest_surface(a,b)
            self.assertAlmostEqual(result['gap_m'],surface_gap(a,b),places=11)
            self.assert_witness(result,a,b)

    def test_invalid_surfaces_fail_closed_without_inventing_normals(self):
        good=np.array([[[0.,0,0],[1,0,0],[0,1,0]]])
        for bad in ([],np.zeros((1,3,3)),good*float('nan'),good.reshape(3,3)):
            with self.assertRaises(ValueError):closest_surface(bad,good)
            with self.assertRaises(ValueError):closest_surface(good,bad)
        with self.assertRaises(ValueError):closest_surface(np.concatenate([good,np.zeros_like(good)]),good)


if __name__=='__main__':unittest.main()
