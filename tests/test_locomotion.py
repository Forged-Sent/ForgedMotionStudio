import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from carry_geometry import floor_measurement
from locomotion import FLAT_END, FLAT_START, INTERVALS, SOLE_OFFSET_M, STANCE_END, foot_path, hermite_offset


class LocomotionTests(unittest.TestCase):
    def test_rocker_locks_a_level_foot_and_repeats_with_travel(self):
        phase = np.linspace(0, 1, INTERVALS + 1)
        movement = np.column_stack([np.zeros_like(phase), .12 + .1*np.sin(np.pi*phase)**2, .3-.5*np.sin(2*np.pi*phase)])
        pitch = .3*np.sin(2*np.pi*phase - .8)
        surface = np.array([[0, -.06, -.08], [0, -.07, 0], [0, -.06, .14], [.04, -.065, .08]])
        leg = SimpleNamespace(origin=np.array([.1,.08,0]), surface=surface, vertices=np.arange(len(surface)))
        source = SimpleNamespace(ankle={'L':movement}, ankle_bind={'L':movement[0]},
                                 pitch={'L':pitch}, stride_m=1.)
        control = foot_path(leg, source, 'L', 1., 1., False)
        locked = foot_path(leg, source, 'L', 1., 1., True)
        self.assertGreater(np.ptp(control.centers[FLAT_START:FLAT_END+1,2]), .002)
        self.assertEqual(np.ptp(locked.centers[FLAT_START:FLAT_END+1,2]), 0.)
        posed = np.einsum('nc,kdc->knd', surface, locked.turns) + locked.centers[:,None,:]
        np.testing.assert_allclose(posed[:STANCE_END+1,:,1].min(axis=1), SOLE_OFFSET_M, atol=1e-9)
        np.testing.assert_allclose(posed[-1] - posed[0], np.tile([0,0,1.], (len(surface),1)), atol=1e-9)

    def test_endpoint_correction_respects_both_slopes(self):
        dt = 1e-6
        f = lambda time: hermite_offset(time, .1, .6, -.4, .2)
        self.assertAlmostEqual(f(0), .1)
        self.assertAlmostEqual(f(1), .6)
        self.assertAlmostEqual((f(dt)-f(0))/dt, -.4, places=5)
        self.assertAlmostEqual((f(1)-f(1-dt))/dt, .2, places=5)

    def test_readback_uses_both_contact_vertices_when_the_witness_changes(self):
        before = np.array([[0., .0001, .06], [0., .0002, .10]])
        after = np.array([[0., .0002, .062], [0., .0001, .10]])
        row = floor_measurement(after, np.arange(2), before, 10, before, True)
        self.assertEqual(row['witness'], 1)
        self.assertAlmostEqual(row['contact_step_m'], .002)
        self.assertAlmostEqual(row['flat_displacement_m'], .002)
