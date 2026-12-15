import copy
import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_mcp_web import setup,axis_case,POSES,JOINT,run_folder
from hand_reference_contours import hybrid
from hand_cycle_validate import prepare_deformation,measure_deformation
from hand_deformation_lab import SOURCE, masks


class OutputScopeTests(unittest.TestCase):
    def test_output_scope(self):
        for value in ('../deform-test','deform-../../test','other'):
            with self.assertRaises(ValueError):run_folder(value)


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class MCPWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c,cls.d,cls.t,cls.r,_=setup()
        cls.prep=prepare_deformation(cls.d['attributes']['POSITION'],cls.d['tri'],masks(cls.c['data'],'L')['hand'])

    def test_isolated_mcp_regression(self):
        values=[]
        for variant in ('original','native'):
            p=hybrid(axis_case(self.c,variant),self.d,self.t,POSES['middle'],self.r)
            m=measure_deformation(p,self.prep);values.append(m)
        self.assertFalse(values[0]['passed']);self.assertTrue(values[1]['passed'])
        self.assertAlmostEqual(values[0]['minimum'],.496345961,places=5)
        self.assertGreater(values[1]['minimum'],.54)

    def test_pip_and_pipdip_identical(self):
        for angles in ({'finger3-2.L':90},POSES['pipdip'],{}):
            a=hybrid(self.c,self.d,self.t,angles,self.r)
            b=hybrid(axis_case(self.c,'native'),self.d,self.t,angles,self.r)
            np.testing.assert_array_equal(a,b)
            self.assertTrue(measure_deformation(b,self.prep)['passed'])

    def test_only_one_axis_changes(self):
        before=copy.deepcopy(self.c['axes']);candidate=axis_case(self.c,'native')
        for name,axis in before.items():
            np.testing.assert_array_equal(self.c['axes'][name],axis)
            if name!=JOINT:np.testing.assert_array_equal(candidate['axes'][name],axis)
        self.assertIs(candidate['data'],self.c['data'])
        np.testing.assert_array_equal(candidate['axes'][JOINT],[1,0,0])
        with self.assertRaises(ValueError):axis_case(self.c,'unknown')

    def test_thumb_and_outside_core_preserved(self):
        outside=~masks(self.c['data'],'L')['nonthumb_core']
        # Axis can affect mixed non-core root vertices through original4 skin;
        # thumb and opposite hand remain geometrically identical.
        attrs=self.c['data']['attributes'];names=self.c['data']['names']
        middle=[i for i,n in enumerate(names) if n.startswith('finger3-') and n.endswith('.L')]
        unaffected=outside & ~np.any(np.isin(attrs['JOINTS_0'],middle)&(attrs['WEIGHTS_0']>0),axis=1)
        a=hybrid(self.c,self.d,self.t,POSES['full'],self.r)
        b=hybrid(axis_case(self.c,'native'),self.d,self.t,POSES['full'],self.r)
        np.testing.assert_array_equal(a[unaffected],b[unaffected])


if __name__=='__main__':unittest.main()
