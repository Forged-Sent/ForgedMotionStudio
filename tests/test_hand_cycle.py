import copy
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_cycle import (blend,normalized,multiply,local_delta,power,sampled_rotation,
    closure_scale,append_tracks,ALLOWED)
from heatsy_gltf import accessor


class HandCycleContracts(unittest.TestCase):
    def test_piecewise_ease_holds_symmetry_and_smooth_boundaries(self):
        self.assertEqual([blend(t) for t in (0,.6,2.6,3.4,5.4,6)],[0,0,1,1,0,0])
        for t in np.linspace(0,6,121):self.assertAlmostEqual(blend(t),blend(6-t),places=12)
        for t in (.6,2.6,3.4,5.4):self.assertLess(abs(blend(t+1e-5)-blend(t-1e-5)),1e-10)
        for t in (-1,7,float('nan')):
            with self.assertRaises(ValueError):blend(t)

    def test_local_extrapolation_is_not_world_premultiplication(self):
        base=normalized([.3,.1,.2,.9]);delta=np.array([np.sin(np.pi/24),0,0,np.cos(np.pi/24)])
        reviewed=multiply(base,delta);recovered=local_delta(base,-reviewed)
        np.testing.assert_allclose(recovered,delta,atol=1e-12)
        target=sampled_rotation(base,recovered,4,[0,3,6])
        np.testing.assert_array_equal(target[0],target[2])
        np.testing.assert_allclose(target[1],multiply(base,power(delta,4)),atol=1e-7)
        self.assertGreater(np.max(abs(target[1]-multiply(power(delta,4),base))),.05)

    def test_reviewed_endpoint_and_sampled_shortest_path(self):
        base=normalized([0,.2,0,.98]);reviewed=multiply(base,[.1,0,0,np.sqrt(.99)])
        delta=local_delta(base,reviewed);track=sampled_rotation(base,delta,1,np.arange(181)/30)
        np.testing.assert_allclose(track[90],reviewed,atol=1e-7)
        self.assertTrue(np.all(np.sum(track[:-1]*track[1:],axis=1)>0))
        np.testing.assert_array_equal(track[0],track[-1])

    def test_fixed_joint_allowlist_and_inferred_amplitudes(self):
        self.assertEqual(len(ALLOWED),14)
        self.assertEqual([closure_scale(f'finger2-{i}.L') for i in (1,2,3)],[4,5,4.5])
        self.assertEqual(closure_scale('metacarpal3.L'),1)
        for name in ('finger1-1.L','wrist.L','finger2-1.R'):
            with self.assertRaises(ValueError):closure_scale(name)

    def fixture(self):
        blob=np.array([0.,0.,0.,0.,1.],dtype='<f4').tobytes()
        g=dict(nodes=[dict(name='finger2-1.L'),dict(name='finger1-1.L')],
            buffers=[dict(byteLength=len(blob))],bufferViews=[dict(buffer=0,byteOffset=0,byteLength=4),dict(buffer=0,byteOffset=4,byteLength=16)],
            accessors=[dict(bufferView=0,componentType=5126,count=1,type='SCALAR',min=[0],max=[0]),dict(bufferView=1,componentType=5126,count=1,type='VEC4')],
            animations=[dict(name='source',channels=[dict(sampler=i,target=dict(node=i,path='rotation')) for i in (0,1)],
                samplers=[dict(input=0,output=1,interpolation='LINEAR') for _ in (0,1)])])
        return g,blob

    def test_binary_prefix_and_all_unselected_sampler_definitions_remain_exact(self):
        g,blob=self.fixture();original=copy.deepcopy(g)
        times=np.arange(181)/30;track=sampled_rotation([0,0,0,1],[.1,0,0,np.sqrt(.99)],1,times)
        result,binary=append_tracks(g,blob,{'finger2-1.L':track},times,'cycle')
        self.assertEqual(g,original);self.assertEqual(binary[:len(blob)],blob)
        self.assertEqual(result['nodes'],g['nodes']);self.assertEqual(result['animations'][0]['channels'],g['animations'][0]['channels'])
        self.assertEqual(result['animations'][0]['samplers'][1],g['animations'][0]['samplers'][1])
        self.assertEqual(result['bufferViews'][:2],g['bufferViews']);self.assertEqual(result['accessors'][:2],g['accessors'])
        sampler=result['animations'][0]['samplers'][0]
        np.testing.assert_array_equal(accessor(result,binary,sampler['input']).ravel(),times.astype('<f4'))
        np.testing.assert_array_equal(accessor(result,binary,sampler['output']),track)

    def test_thumb_edit_and_shared_sampler_cannot_slip_through(self):
        g,blob=self.fixture();track=np.tile([0,0,0,1.],(2,1))
        with self.assertRaises(ValueError):append_tracks(g,blob,{'finger1-1.L':track},[0,6],'bad')
        g['animations'][0]['channels'][1]['sampler']=0
        with self.assertRaises(ValueError):append_tracks(g,blob,{'finger2-1.L':track},[0,6],'bad')


if __name__=='__main__':unittest.main()
