"""Preset transport and static gate regressions, separate from shaft acceptance."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from head_support import STRATEGIES,frame_rotation,metadata
from head_support_build import destination


class HeadSupportPresetTests(unittest.TestCase):
    def test_presets_transport_orthonormal_hand_frame(self):
        longitudinal=np.array([.4,-.8,-.2]);longitudinal/=np.linalg.norm(longitudinal)
        across=np.array([.1,.2,-.8])
        for sign in (-1,1):
            for preset in STRATEGIES.values():
                q=frame_rotation(longitudinal,across,sign,preset['palm_tilt_degrees'],preset['palm_frame'])
                np.testing.assert_allclose(q.T@q,np.eye(3),atol=1e-12)
                self.assertAlmostEqual(np.linalg.det(q),1)
                self.assertLessEqual(max(preset['finger_flex_degrees']),85)

    def test_static_metadata_does_not_claim_repetition(self):
        value=metadata(True)
        self.assertTrue(value['staticPrototype'])
        self.assertEqual((value['duration'],value['frames']),(0,1))
        self.assertIn('no repetition',value['scope'])

    def test_no_animated_head_export_before_static_acceptance(self):
        env={**os.environ,'FMS_GRIP_PRESET':'dumbbell-goblet-head-support',
             'FMS_STATIC_GRIP':'0','FMS_EQUIPMENT_OUTPUT':'outputs/equipment-library/head-support/rejected-test'}
        result=subprocess.run([sys.executable,'-c','import sys;sys.path.insert(0,"studio");import goblet_build'],
                              cwd=ROOT,env=env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('full animation is blocked',result.stderr)

    def test_reproduction_cannot_escape_lane(self):
        for name in ('../equipment-library','../..','C:/outside','a/b',''):
            with self.assertRaises(ValueError):destination(name)
        self.assertEqual(destination('new-run').parent,ROOT/'outputs/equipment-library/head-support')


if __name__=='__main__':unittest.main()
