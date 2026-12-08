import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_flexion_contours import profiles,closed_target,comparisons,geometric_plane
from hand_mcp_web import POSES,JOINT
from hand_deformation_lab import SOURCE,worlds,masks
from hand_reference_contours import hybrid
from hand_cycle_validate import prepare_deformation,measure_deformation
from hand_lab_validate import self_crossings
from hand_flexion_cycle import reference_errors


class ReferenceProbeTests(unittest.TestCase):
    def test_only_mcp_target_changes(self):
        a=closed_target(0);b=closed_target()
        for name in a:self.assertEqual(b[name]-a[name],15 if '-1.' in name else 0)
        with self.assertRaises(ValueError):closed_target(30)

    def test_nonfinite_half_key_probe_fails_closed(self):
        good=np.zeros((2,3))
        for value in (np.nan,np.inf,-np.inf):
            bad=good.copy();bad[1,0]=value
            with self.assertRaises(ValueError):reference_errors(good,bad)
            with self.assertRaises(ValueError):reference_errors(bad,good)
        np.testing.assert_array_equal(reference_errors(good,good),[0.,0.])


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class FlexionContourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.states,cls.frame=profiles();c,d,t,r=cls.states['previous'];hand=masks(c['data'],'L')['hand']
        cls.prep=prepare_deformation(d['attributes']['POSITION'],d['tri'],hand)
        cls.faces=d['tri'][np.all(hand[d['tri']],axis=1)]
        _,cls.weld=np.unique(np.round(d['attributes']['POSITION'],7),axis=0,return_inverse=True)

    def test_geometry_plane_has_no_proximal_lateral_sweep(self):
        c,d,t,r=self.states['plane'];A=np.array(self.frame['across']);L=np.array(self.frame['longitudinal'])
        for angle in (0,15,30,60,75):
            w=worlds(c,{JOINT:angle},translations=t);delta=w[c['clip'].by_name['finger3-2.L']][:3,3]-w[c['clip'].by_name[JOINT]][:3,3]
            self.assertLess(abs(delta@A),1e-7)
        self.assertLess(abs(A@L),1e-12)

    def test_selected_profile_preserves_pip_and_weights(self):
        c,d,t,r=self.states['previous'];cc,dd,tt,rr=self.states['plane']
        self.assertIs(d,dd);self.assertIs(r,rr)
        for angles in ({},{'finger3-2.L':90},POSES['pipdip']):
            np.testing.assert_array_equal(hybrid(c,d,t,angles,r),hybrid(cc,dd,tt,angles,rr))
        self.assertEqual(comparisons()['full'][1][0],'plane')
        self.assertNotEqual(comparisons()['full'][1][0],'contour')

    def test_selected_full_endpoint_passes_unchanged_gates(self):
        c,d,t,r=self.states['plane'];p=hybrid(c,d,t,closed_target(),r)
        self.assertTrue(measure_deformation(p,self.prep)['passed'])
        self.assertEqual(self_crossings(p,self.faces,self.weld)['proper'],0)

    def test_excess_coupled_closure_is_not_misclassified(self):
        c,d,t,r=self.states['plane'];angles={n:a+(5 if '-1.' not in n else 0) for n,a in closed_target().items()}
        p=hybrid(c,d,t,angles,r)
        self.assertTrue(measure_deformation(p,self.prep)['passed'])
        self.assertGreater(self_crossings(p,self.faces,self.weld)['margin'],0)

if __name__=='__main__':unittest.main()
