"""Regression checks for rigid equipment and isolated held-joint mutation."""
from pathlib import Path
import sys
import unittest
import numpy as np
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_contact_alignment import quaternion,rotation,rotate_arm,case_data,SOURCE
from qa_glb import trs,Clip
from hand_capabilities_validate import local_matrices,preservation,body,posed_vertices
from hand_contact_audit import validate_witness


class ContactAlignmentTests(unittest.TestCase):
    def test_witness_audit_rejects_nonfinite_and_invalid_geometry(self):
        witness=dict(hand_point=[0,0,0],equipment_point=[1,0,0],hand_normal=[0,1,0],equipment_normal=[0,1,0],gap_m=1.,hand_face_index=0,equipment_face_index=0)
        validate_witness(witness)
        for key,value in [('hand_point',[float('nan'),0,0]),('equipment_normal',[0,float('inf'),0]),('gap_m',float('nan')),('gap_m',-1),('hand_face_index',-1)]:
            broken=deepcopy(witness);broken[key]=value
            with self.assertRaises(ValueError):validate_witness(broken)

    def test_rotation_conversion_preserves_near_pi_axis_and_rigidity(self):
        for angle in (0,15,179.999,180,-110):
            r=rotation([1,2,3],angle);q=quaternion(r)
            np.testing.assert_allclose(np.array(trs([0,0,0],q,[1,1,1]))[:3,:3],r,atol=1e-12)
        with self.assertRaises(ValueError):quaternion(np.diag([1,1,-1]))
        with self.assertRaises(ValueError):quaternion(np.diag([1,1,1.1]))

    @unittest.skipUnless(SOURCE.exists(),'Local protected MPFB fixture required')
    def test_arm_mutation_preserves_thumb_and_mesh_but_moves_hand_world(self):
        base=case_data(SOURCE);g=base['g'];b=base['b'];axis=[1,0,0]
        changed,expected,record=rotate_arm(g,b,'wrist.L',axis,-20)
        start,end=record['changed_binary_span'];self.assertEqual(b[:start],changed[:start]);self.assertEqual(b[end:],changed[end:])
        c=Clip(g,changed);local=local_matrices(c);actual=c.world(0)
        for name in base['data']['names']:
            if name!='wrist.L':np.testing.assert_array_equal(local[name],base['local'][name])
        preservation(body(g,changed),base['data'])
        for i in base['data']['joints']:np.testing.assert_allclose(actual[i],expected[i],atol=1e-5,rtol=0)
        self.assertGreater(np.linalg.norm(posed_vertices(base['data'],actual)-base['posed']),.01)
        for joint,angle in [('finger1-1.L',10),('wrist.L',21),('lowerarm01.L',0)]:
            with self.assertRaises(ValueError):rotate_arm(g,changed,joint,axis,angle)


if __name__=='__main__':unittest.main()
