"""Separation of isolated pad acceptance from the full-grip status."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_little_finger_reach import HELD_CONTACTS, influenced_vertices, isolated_pass


class LittleFingerReachTests(unittest.TestCase):
    def test_moving_mask_covers_base_skin_and_only_the_selected_reference(self):
        runtime = {'JOINTS_0': np.array([[3], [1], [1], [3], [1]]),
                   'WEIGHTS_0': np.array([[1.], [1.], [1.], [0.], [1.]])}
        reference = {'JOINTS_0': np.array([[1], [3], [3], [3], [1]]),
                     'WEIGHTS_0': np.array([[1.], [1.], [1.], [1.], [1.]])}
        selection = np.array([True, True, False, False, True])
        np.testing.assert_array_equal(influenced_vertices(runtime, reference, selection, [3]),
                                      [True, True, False, False, False])

    def test_slice_can_pass_with_the_preserved_index_gate_still_open(self):
        contacts = {name: {'passed': True} for name in (*HELD_CONTACTS, 'little')}
        contacts['index'] = {'passed': False}
        gates = dict(patch_contacts=False, depth=True, equipment_crossings=True, hand_self_crossings=True,
                     head_clearance=True, hand_deformation=True, frozen_frame_and_contacts=True,
                     exported_surface_parity=True)
        metrics = dict(checks=gates, contact=contacts)
        self.assertTrue(isolated_pass(metrics))
        for name in gates.keys() - {'patch_contacts'}:
            with self.subTest(gate=name):
                self.assertFalse(isolated_pass({**metrics, 'checks': {**gates, name: False}}))
                missing = {gate: value for gate, value in gates.items() if gate != name}
                self.assertFalse(isolated_pass({**metrics, 'checks': missing}))
        for name in (*HELD_CONTACTS, 'little'):
            with self.subTest(contact=name):
                self.assertFalse(isolated_pass({**metrics, 'contact': {**contacts, name: {'passed': False}}}))
