import unittest
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_wrist_build import ATHLETE, ATHLETE_SHA
from athlete_wrist_validate import check_track_isolation
from hand_capabilities_validate import Clip, load, sha
from hand_lab_export import add
from hand_relaxed import OPEN_NEUTRAL, OPEN_RELAXED, WRISTS, bake_unloaded_hand


@unittest.skipUnless(ATHLETE.is_file(), 'Prepared MPFB athlete required')
class UnloadedHandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha(ATHLETE) != ATHLETE_SHA:
            raise ValueError('Unexpected baseline athlete')
        cls.doc, cls.blob = load(ATHLETE)
        cls.parent = Clip(cls.doc, cls.blob)

    def test_neutral_wrist_switch_is_bilateral_and_keeps_original_channel_schedule(self):
        model, blob, _ = bake_unloaded_hand(self.doc, self.blob, OPEN_NEUTRAL)
        baked = Clip(model, blob)
        self.assertEqual(check_track_isolation(self.parent, baked, OPEN_NEUTRAL), list(WRISTS))
        for name in WRISTS:
            joint = self.parent.by_name[name]
            rest = Rotation.from_quat(self.parent.nodes[joint]['rotation'])
            source = Rotation.from_quat(self.parent.local(joint, 0)[1])
            self.assertGreater((source.inv()*rest).magnitude(), .2)
            for t in (0., .52, 1.28, 2., 3.32, 4.):
                local = Rotation.from_quat(baked.local(joint, t)[1])
                self.assertLess((local.inv()*rest).magnitude(), 1e-7)
        self.assertEqual(len(self.doc['accessors']) + 2, len(model['accessors']))

    def test_relaxed_preset_refuses_to_replace_a_source_finger_pose(self):
        doc, blob = load(ATHLETE)
        animation, = doc['animations']
        joint = self.parent.by_name['finger3-2.R']
        channel, = [c for c in animation['channels'] if c['target'] == dict(node=joint, path='rotation')]
        sampler = animation['samplers'][channel['sampler']]
        old = self.parent.local(joint, 0)[1]
        changed = Rotation.from_quat(old) * Rotation.from_rotvec([.1, 0., 0.])
        count = len(self.parent.tracks[joint]['rotation'][0])
        blob = bytearray(blob)
        sampler['output'] = add(doc, blob, np.tile(changed.as_quat(), (count, 1)), 'VEC4')
        with self.assertRaisesRegex(ValueError, 'already articulates finger3-2.R'):
            bake_unloaded_hand(doc, blob, OPEN_RELAXED)
