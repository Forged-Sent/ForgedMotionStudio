import unittest
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_relaxed_validate import check_derivative, hand_frame, terminal_rows
from athlete_wrist_build import ATHLETE
from athlete_hand_surface import PARENT, PARENT_SHA256
from hand_capabilities_validate import Clip, body, load, masks, posed_vertices, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_grip_rig import HandRig
from hand_thumb_relaxation import RELAXED_ADDUCTION_DEG, bake_relaxed_thumbs


@unittest.skipUnless(PARENT.is_file(), 'Prepared neutral-wrist MPFB clip required')
class RelaxedThumbTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha(PARENT) != PARENT_SHA256:
            raise ValueError('Unexpected neutral wrist fixture')
        cls.control = Clip(*load(PARENT))
        cls.skin = body(cls.control.gltf, cls.control.blob)
        cls.rigs = {s: HandRig.from_skin(cls.control, cls.skin, s) for s in 'LR'}
        cls.rotated = Clip(*bake_relaxed_thumbs(cls.control.gltf, cls.control.blob, support_web=False)[:2])
        cls.supported = Clip(*bake_relaxed_thumbs(cls.control.gltf, cls.control.blob)[:2])

    def test_only_bilateral_cmc_track_and_web_weights_change(self):
        for clip, supported in ((self.rotated, False), (self.supported, True)):
            self.assertEqual(check_derivative(self.control, clip, supported), ['finger1-1.L', 'finger1-1.R'])
            for rig in self.rigs.values():
                _, q, _ = clip.tracks[rig.joints[rig.chains['thumb'][0]]['node']]['rotation']
                neutral = rig.joints[rig.chains['thumb'][0]]['neutral']
                np.testing.assert_allclose(np.rad2deg((neutral.inv()*Rotation.from_quat(q)).magnitude()),
                                           RELAXED_ADDUCTION_DEG, atol=1e-5, rtol=0.)

    def test_web_retains_good_edges_at_the_same_thumb_angle(self):
        time = 2.
        rest, tri = self.skin['attributes']['POSITION'], self.skin['tri']
        cases = []
        for clip in (self.control, self.rotated, self.supported):
            skin = body(clip.gltf, clip.blob)
            matrices = clip.world(time)
            world = np.asarray([matrices[i] for i in range(len(clip.nodes))])
            cases.append((world, posed_vertices(skin, world)))
        original, rotation_only, relaxed = cases
        for side, rig in self.rigs.items():
            web = prepare_deformation(rest, tri, masks(self.skin, side)['thumb_web'])
            self.assertFalse(measure_deformation(rotation_only[1], web)['passed'])
            self.assertTrue(measure_deformation(relaxed[1], web)['passed'])
            tips = [terminal_rows(rig, name) for name in ('thumb', 'index')]
            a, b, c = (hand_frame(rig, *pose, tips) for pose in cases)
            self.assertGreater(a['tip_gap_m'] - c['tip_gap_m'], .016)
            self.assertAlmostEqual(b['tip_gap_m'], c['tip_gap_m'], places=7)
            self.assertAlmostEqual(a['thumb_depth_m'], c['thumb_depth_m'], places=7)
            self.assertEqual(a['wrist_world_matrix'], c['wrist_world_matrix'])

    @unittest.skipUnless(ATHLETE.is_file(), 'Prepared saved MPFB athlete required')
    def test_original_off_neutral_wrists_require_calibration_first(self):
        with self.assertRaisesRegex(ValueError, r'Expected calibrated neutral wrist\.L'):
            bake_relaxed_thumbs(*load(ATHLETE))


if __name__ == '__main__':
    unittest.main()
