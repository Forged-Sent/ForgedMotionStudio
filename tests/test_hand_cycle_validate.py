"""Cycle expectation must respect endpoint-local rotations and exported sampling."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_cycle_validate import (closure_weight,q_unit,q_power,q_between,q_multiply,
    endpoint_curves,expected_world,MOVING,KEY_TIMES,assert_tracks,prepare_deformation,measure_deformation,Clip)


class HandCycleValidationTests(unittest.TestCase):
    def clips(self):
        names=['wrist.L','finger1-1.L',*MOVING];nodes=[dict(name=n) for n in names]
        def clip(closed):
            def local(i,t):
                angle=np.deg2rad(15 if '-3.' not in names[i] else 10) if closed and names[i] in MOVING else 0.
                return [0,.1 if i else 0,0],[np.sin(angle/2),0,0,np.cos(angle/2)],[1,1,1]
            return SimpleNamespace(by_name={n:i for i,n in enumerate(names)},local=local,gltf=dict(nodes=nodes),parent={i:0 for i in range(1,len(names))})
        return clip(False),clip(True)

    def test_schedule_holds_reverses_and_rejects_nonfinite(self):
        for t in (0,.3,.6,5.4,5.7,6):self.assertEqual(closure_weight(t),0)
        for t in (2.6,3,3.4):self.assertEqual(closure_weight(t),1)
        for t in np.linspace(.6,2.6,25):self.assertAlmostEqual(closure_weight(float(t)),closure_weight(float(6-t)),places=13)
        for t in (-1,7,float('nan')):
            with self.assertRaises(ValueError):closure_weight(t)

    def test_quaternion_shortest_path_and_invalid_values(self):
        q=np.array([np.sin(.1),0,0,np.cos(.1)])
        np.testing.assert_allclose(q_between(q,-q,.4),q,atol=1e-12)
        np.testing.assert_allclose(q_power(q,4),[np.sin(.4),0,0,np.cos(.4)],atol=1e-12)
        for bad in ([0,0,0,0],[float('nan'),0,0,1],[0,0,1]):
            with self.assertRaises(ValueError):q_unit(bad)

    def test_endpoint_targets_and_thumb_are_independently_fixed(self):
        opened,closed=self.clips();curves=endpoint_curves(opened,closed,'closure-cycle')
        for name,degree in (('finger2-1.L',60),('finger2-2.L',75),('finger2-3.L',45)):
            q=curves[name][90]
            self.assertAlmostEqual(np.rad2deg(2*np.arctan2(np.linalg.norm(q[:3]),abs(q[3]))),degree,places=10)
        first,first_local=expected_world(opened,curves,0);last,last_local=expected_world(opened,curves,6)
        middle,middle_local=expected_world(opened,curves,3)
        for i in first:np.testing.assert_allclose(last[i],first[i],atol=1e-12)
        thumb=opened.by_name['finger1-1.L'];np.testing.assert_array_equal(middle_local[thumb],first_local[thumb])
        tampered=middle_local[thumb].copy();tampered[0,3]+=.001
        self.assertGreater(np.max(abs(tampered-first_local[thumb])),1e-5)

    def test_halfstep_uses_exported_linear_sampling_not_analytic_curve(self):
        opened,closed=self.clips();curves=endpoint_curves(opened,closed,'reviewed-cycle')
        t=37/60;_,local=expected_world(opened,curves,t)
        index=opened.by_name['finger2-1.L'];angle=np.arctan2(local[index][2,1],local[index][1,1])
        times=KEY_TIMES.astype(np.float32).astype(float);f=(t-times[18])/(times[19]-times[18])
        self.assertAlmostEqual(angle,np.deg2rad(15)*closure_weight(KEY_TIMES[19])*f,places=12)
        self.assertGreater(abs(angle-np.deg2rad(15)*closure_weight(t)),1e-6)

    def test_binary_or_node_mutation_rejected(self):
        base=dict(b=b'original',g=dict(nodes=[dict(name='thumb')]))
        case=dict(b=b'changed',g=dict(nodes=base['g']['nodes'],animations=[{}]),clip=SimpleNamespace(duration=6),data={})
        with self.assertRaises(ValueError):assert_tracks(case,base)

    def test_real_scalar_accessor_tracks_and_changed_thumb_sampler(self):
        blob=bytearray();g=dict(nodes=[dict(name='finger2-1.L'),dict(name='finger1-1.L')],accessors=[],bufferViews=[])
        def add(values,kind):
            array=np.asarray(values,dtype='<f4');index=len(g['accessors'])
            g['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=array.nbytes))
            g['accessors'].append(dict(bufferView=index,count=len(array),componentType=5126,type=kind));blob.extend(array.tobytes())
            return index
        time=add([0.],'SCALAR');quat=add([[0,0,0,1]],'VEC4')
        g['animations']=[dict(channels=[dict(sampler=i,target=dict(node=i,path='rotation')) for i in range(2)],
                              samplers=[dict(input=time,output=quat,interpolation='LINEAR') for _ in range(2)])]
        base=dict(g=deepcopy(g),b=bytes(blob));time=add(KEY_TIMES,'SCALAR');quat=add(np.tile([0.,0,0,1],(181,1)),'VEC4')
        g['animations'][0]['samplers'][0]=dict(input=time,output=quat,interpolation='LINEAR')
        case=dict(g=g,b=bytes(blob),clip=Clip(g,blob),data={})
        assert_tracks(case,base)
        g['animations'][0]['samplers'][1]['output']=quat
        with self.assertRaises(ValueError):assert_tracks(case,base)
        case['b']=base['b'];case['g']['nodes']=[dict(name='changed-thumb')]
        with self.assertRaises(ValueError):assert_tracks(case,base)

    def test_prepared_deformation_detects_between_endpoint_fold(self):
        rest=np.array([[0.,0,0],[.01,0,0],[0,.01,0]])
        prepared=prepare_deformation(rest,np.array([[0,1,2]]),np.ones(3,bool))
        self.assertTrue(measure_deformation(rest,prepared)['passed'])
        collapsed=rest.copy();collapsed[2]=[.005,0,0]
        result=measure_deformation(collapsed,prepared)
        self.assertFalse(result['passed']);self.assertEqual(result['triangles_below_tenth_area'],1)
        collapsed[0,0]=float('nan')
        with self.assertRaises(ValueError):measure_deformation(collapsed,prepared)


if __name__=='__main__':unittest.main()
