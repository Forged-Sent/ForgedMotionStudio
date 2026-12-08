import sys
import copy
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_reference_contours import reference,hybrid
from hand_deformation_lab import SOURCE,fixture,masks,prepare_deformation,measure_deformation
from hand_rig_calibration import calibrate
from hand_reusable_export import pose


LIBRARY = Path(__file__).resolve().parents[1]/'outputs/hand-reusable/library-full-final'


class ProfileValidationTests(unittest.TestCase):
    def test_invalid_profile_rejected(self):
        with self.assertRaises(ValueError):reference({},'unreviewed')


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class ReferenceContourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case=fixture();cls.before,cls.bt,_=reference(cls.case,'baseline');cls.after,cls.at,_=reference(cls.case)
        cls.runtime=copy.deepcopy(cls.case['data']);cls.runtime['ibm']=cls.before['ibm'].copy()
        cls.prepared=prepare_deformation(cls.case['data']['attributes']['POSITION'],cls.case['data']['tri'],masks(cls.case['data'],'L')['hand'])

    def test_mixed_joint_witness_and_fixed_full_fist(self):
        for angles in ({'finger3-2.L':84,'finger3-3.L':49},pose('full',3)):
            self.assertFalse(measure_deformation(hybrid(self.case,self.before,self.bt,angles,self.runtime),self.prepared)['passed'])
            self.assertTrue(measure_deformation(hybrid(self.case,self.after,self.at,angles,self.runtime),self.prepared)['passed'])
        self.assertTrue(measure_deformation(hybrid(self.case,self.after,self.at,{'finger3-2.L':90},self.runtime),self.prepared)['passed'])

    def test_geometry_pivots_mass_and_metacarpal_transitions_preserved(self):
        np.testing.assert_array_equal(self.before['attributes']['POSITION'],self.after['attributes']['POSITION'])
        np.testing.assert_array_equal(self.before['tri'],self.after['tri'])
        np.testing.assert_array_equal(self.before['ibm'],self.after['ibm'])
        for digit in range(2,6):
            index=self.before['names'].index(f'metacarpal{digit-1}.L')
            mass=lambda d:np.sum(d['attributes']['WEIGHTS_0']*(d['attributes']['JOINTS_0']==index),axis=1)
            np.testing.assert_allclose(mass(self.before),mass(self.after),atol=1e-7)
        np.testing.assert_allclose(self.after['attributes']['WEIGHTS_0'].sum(axis=1),1,atol=1e-6)
        outside=~masks(self.case['data'],'L')['nonthumb_core']
        a=hybrid(self.case,self.before,self.bt,pose('full',3),self.runtime)
        b=hybrid(self.case,self.after,self.at,pose('full',3),self.runtime)
        np.testing.assert_array_equal(a[outside],b[outside])

    @unittest.skipUnless(LIBRARY.exists(), 'Frozen hand reference library is not installed')
    def test_default_calibration_matches_frozen_reference_bitwise(self):
        with np.load(LIBRARY/'library.npz',allow_pickle=False) as old:
            np.testing.assert_array_equal(self.before['ibm'],old['ibm'])
            np.testing.assert_array_equal(self.before['attributes']['JOINTS_0'],old['reference_joints'])
            np.testing.assert_array_equal(self.before['attributes']['WEIGHTS_0'],old['reference_weights'])

    def test_pinky_palm_boundary_does_not_regress(self):
        angles={'finger5-1.L':60,'finger5-2.L':90}
        for data,t in ((self.before,self.bt),(self.after,self.at)):
            self.assertTrue(measure_deformation(hybrid(self.case,data,t,angles,self.runtime),self.prepared)['passed'])


if __name__=='__main__':unittest.main()
