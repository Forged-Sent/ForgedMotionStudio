import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_deformation_lab import dqs,fixture,pivot_variant,worlds,posed_vertices,sha,SOURCE,SOURCE_SHA
from hand_lab_export import add
from hand_lab_validate import LabClip,self_crossings
from hand_lab_refine import wide_weights
from heatsy_gltf import save


class DeformationLabTests(unittest.TestCase):
    def test_dual_quaternion_retains_radius_under_opposite_twist(self):
        x=np.array([[1.,0,0]]);a=np.pi/3
        def matrix(sign):
            c,s=np.cos(a),sign*np.sin(a)
            return np.array([[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1]])
        data={'attributes':{'POSITION':x,'JOINTS_0':np.array([[0,1,0,0]]),'WEIGHTS_0':np.array([[.5,.5,0,0]])},'joints':[0,1],'ibm':np.array([np.eye(4),np.eye(4)])}
        world={0:matrix(1),1:matrix(-1)}
        np.testing.assert_allclose(dqs(data,world),x,atol=1e-12)
        self.assertAlmostEqual(np.linalg.norm(posed_vertices(data,world)),.5)
        world[0][0,0]*=2
        with self.assertRaises(ValueError):dqs(data,world)

    def test_morph_displacement_is_applied_before_skinning(self):
        # A90degreeZ rotation must turn the +X morph displacement into +Y.
        g={'asset':{'version':'2.0'},'nodes':[{'skin':0,'mesh':0},{'name':'bone','rotation':[0,0,2**-.5,2**-.5]}],
           'meshes':[{'primitives':[{'attributes':{}}]}],'skins':[{'joints':[1]}],'bufferViews':[],'accessors':[],'animations':[{'samplers':[],'channels':[]}]};b=bytearray();p=g['meshes'][0]['primitives'][0]
        p['attributes']['POSITION']=add(g,b,[[1,0,0],[0,1,0],[0,0,0]],'VEC3')
        p['attributes']['JOINTS_0']=add(g,b,np.zeros((3,4)),'VEC4',5123);p['attributes']['WEIGHTS_0']=add(g,b,[[1,0,0,0]]*3,'VEC4')
        p['indices']=add(g,b,[[0],[1],[2]],'SCALAR',5123);p['targets']=[{'POSITION':add(g,b,[[.1,0,0]]*3,'VEC3')}]
        g['skins'][0]['inverseBindMatrices']=add(g,b,np.eye(4).reshape(1,16),'MAT4')
        animation=g['animations'][0];animation['samplers']=[{'input':add(g,b,[0,1],'SCALAR'),'output':add(g,b,[0,1],'SCALAR')}];animation['channels']=[{'sampler':0,'target':{'node':0,'path':'weights'}}]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'morph.glb';save(path,g,b);clip=LabClip(path)
            np.testing.assert_allclose(clip.posed(1)[0],[0,1.1,0],atol=2e-7)
            np.testing.assert_allclose(clip.posed(.5)[0],[0,1.05,0],atol=2e-7)

    def test_nonadjacent_surface_crossing_does_not_pass_on_good_edges(self):
        p=np.array([[-1,-1,0],[1,-1,0],[0,1,0],[0,-.5,-1],[0,-.5,1],[0,.5,0.]])
        r=self_crossings(p,np.array([[0,1,2],[3,4,5]]),np.arange(6))
        self.assertGreater(r['margin'],0)

    @unittest.skipUnless(SOURCE.exists(),'Protected local MPFB fixture unavailable')
    def test_centred_pivot_preserves_bind_rest_and_unrelated_weights(self):
        self.assertEqual(sha(SOURCE),SOURCE_SHA);c=fixture();before=copy.deepcopy(c['data']);data,t,_=pivot_variant(c)
        np.testing.assert_allclose(posed_vertices(data,worlds(c,{},translations=t,rest=True)),posed_vertices(before,worlds(c,{},rest=True)),atol=1e-7)
        updated,region=wide_weights(data)
        for field in ('JOINTS_0','WEIGHTS_0'):
            np.testing.assert_array_equal(updated['attributes'][field][~region],before['attributes'][field][~region])
        np.testing.assert_array_equal(updated['attributes']['POSITION'],before['attributes']['POSITION'])
        np.testing.assert_array_equal(updated['tri'],before['tri'])
        self.assertLess(np.max(abs(updated['attributes']['WEIGHTS_0'].sum(axis=1)-1)),2e-7)
        self.assertGreater(region.sum(),0)


if __name__=='__main__':unittest.main()
