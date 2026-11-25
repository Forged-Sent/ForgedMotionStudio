import copy
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from heatsy_gltf import accessor
from hand_reusable_export import sparse,positive_weights
from hand_reusable import Library,smooth_normals
from hand_deformation_lab import fixture,SOURCE,worlds,dqs
from hand_rig_calibration import calibrate


class ReusableHandTests(unittest.TestCase):
    def test_positive_split_preserves_cross_zero_interpolation(self):
        signed=np.array([[1,.2,-.3],[1,-.4,.1]]);basis=np.array([[0,0,0],[1,2,3],[4,1,-1.]])
        expanded=np.array([basis[0],basis[1],-basis[1],basis[2],-basis[2]])
        for t in (0,.17,.5,.81,1):
            w=(1-t)*signed[0]+t*signed[1];p=(1-t)*positive_weights(signed)[0]+t*positive_weights(signed)[1]
            np.testing.assert_allclose(w@basis,p@expanded,atol=1e-12)
    def test_normals_share_rest_welds_across_uv_duplicates(self):
        points=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,0],[0,0,1],[1,0,0]],float)
        tri=np.array([[0,1,2],[3,4,5]]);weld=np.array([0,1,2,0,3,1])
        result=smooth_normals(points,tri,weld)
        np.testing.assert_allclose(result[0],result[3]);np.testing.assert_allclose(result[1],result[5]);np.testing.assert_allclose(result[0],[0,2**-.5,2**-.5])
    def test_sparse_roundtrip_and_malformed_indices(self):
        g={'accessors':[],'bufferViews':[]};b=bytearray();a=np.array([[0,0,0],[.2,0,-.7],[0,0,0],[0,.3,0]],np.float32)
        index=sparse(g,b,a);np.testing.assert_array_equal(accessor(g,b,index),a)
        bad=copy.deepcopy(g);view=bad['bufferViews'][bad['accessors'][0]['sparse']['indices']['bufferView']];broken=bytearray(b);broken[view['byteOffset']:view['byteOffset']+8]=np.array([1,1],'<u4').tobytes()
        with self.assertRaises(ValueError):accessor(bad,broken,0)
        for key,value in [('bufferView',-1),('byteOffset',1)]:
            invalid=copy.deepcopy(g);invalid['accessors'][0]['sparse']['indices'][key]=value
            with self.assertRaises(ValueError):accessor(invalid,b,0)
        empty=sparse(g,b,np.zeros((4,3)));np.testing.assert_array_equal(accessor(g,b,empty),np.zeros((4,3)))

    def test_library_replays_its_own_grid_not_current_build_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);grid=np.array(list(itertools.product((0.,1.),repeat=3)));values=(grid[:,0]*grid[:,1])[:,None]
            np.savez(p/'library.npz',coefficients0=values)
            (p/'library.json').write_text(json.dumps(dict(grid=grid.tolist(),scale=[1,1,1],digits=[3],npz_sha256=hashlib.sha256((p/'library.npz').read_bytes()).hexdigest())))
            lib=Library(p);self.assertAlmostEqual(lib.weights({'finger3-1.L':1,'finger3-2.L':1})[1],1)
            self.assertEqual(lib.weights({}).tolist(),[1,0])
            with self.assertRaises(ValueError):lib.weights({'finger3-2.L':1.01})
            with self.assertRaises(ValueError):lib.weights({'finger1-1.L':1})
            driver=lib.portable_driver();q=np.array([.23,.71,.37]);x=np.array(driver['points']);k=np.r_[np.linalg.norm(x-q,axis=1)**3,1,q]
            actual=k@np.array(driver['models'][0]['coefficients']);expected=lib.weights(dict(zip(['finger3-1.L','finger3-2.L','finger3-3.L'],q)))[1:]
            np.testing.assert_allclose(actual,expected,atol=1e-12)

    @unittest.skipUnless(SOURCE.exists(),'Local MPFB fixture unavailable')
    def test_eight_influence_reference_preserves_rest_and_weight_mass(self):
        c=fixture();data,t,details=calibrate(c,capacity=8)
        self.assertTrue(all(not x.get('skipped_excess_influences',[]) for x in details))
        np.testing.assert_allclose(data['attributes']['WEIGHTS_0'].sum(axis=1),1,atol=2e-7)
        self.assertGreaterEqual(data['attributes']['WEIGHTS_0'].min(),0)
        np.testing.assert_array_equal(data['attributes']['POSITION'],c['data']['attributes']['POSITION'])
        np.testing.assert_array_equal(data['tri'],c['data']['tri'])
        np.testing.assert_allclose(dqs(data,worlds(c,{},translations=t,rest=True)),dqs(c['data'],worlds(c,{},rest=True)),atol=3e-7)


if __name__=='__main__':unittest.main()
