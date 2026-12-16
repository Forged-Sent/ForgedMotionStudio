"""The Walk weight study must keep both contact references and the original bind."""

from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_carry_grip_holdout import lower_setup, lower_shape
from carry_grip_stride import BLOCKS, clocks, study_folder
from carry_leg import BANDS, apply, exchange, welded_rows
from carry_leg_audit import Readback, retained_hand, verdict
from carry_leg_study import FIT_SHA, derivative, directory, parent, read_fit, verify
from hand_capabilities_validate import posed_vertices
from heatsy_gltf import save
from motion_clip_flank import transported_normals
from motion_clip_surface import tangent_map


class ExchangeTests(unittest.TestCase):
    def test_parent_contact_reuse_refuses_changed_arm_or_proximity_on_either_snapshot(self):
        # A fixed hand triangle and a moving leg triangle, away from the tool.
        face = np.array([[3, 4, 5]])
        arm = np.array([[0, 1, 2]])
        part = dict(triangles=np.array([[[-1., 0., 0.], [1., 0., 0.], [0., 1., 0.]]]))
        reader = SimpleNamespace(clip=SimpleNamespace(by_name={'Dumbbell.L': 0}),
                                 regions={'L': SimpleNamespace(arm_faces=arm)},
                                 scope=np.arange(3), leg_faces=face,
                                 shaft=SimpleNamespace(parts=[part]), wall=SimpleNamespace(pads=lambda *args: {}))
        points = np.vstack([part['triangles'][0], part['triangles'][0] + [0., 0., 2.]])
        evidence = dict(after={}, equipment={'head': dict(shaft_or_head_surface_gap_m=.25)})

        def check(a, b):
            return retained_hand(reader, 'L', [np.eye(4)], a, b, face, evidence)

        self.assertEqual(check(points, points)['leg_clearance_m'], 2.)
        moved = points.copy()
        moved[1, 0] += 1e-10
        with self.assertRaisesRegex(ValueError, 'arm'):
            check(points, moved)
        close = points.copy()
        close[3:, 2] = .25
        for a, b in ((close, points), (points, close)):
            with self.assertRaisesRegex(ValueError, 'equipment'):
                check(a, b)
        evidence['after']['little'] = {}
        with self.assertRaisesRegex(ValueError, 'finite wall'):
            check(points, points)

    def test_inverted_gradient_does_not_define_the_reference(self):
        points = np.eye(3)
        faces = np.array([[0, 1, 2]])
        basis = tangent_map(points, faces)
        rotation = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
        field = np.tile(rotation, (1, 3, 1, 1))
        n = transported_normals(basis, points, faces, field)
        np.testing.assert_allclose(n[0, 0], rotation @ np.ones(3) / np.sqrt(3))
        flipped = (points @ rotation.T)[[1, 0, 2]]
        cross = np.cross(flipped[1] - flipped[0], flipped[2] - flipped[0])
        self.assertLess(n[0, 0] @ cross, 0.)
        with self.assertRaisesRegex(ValueError, 'Undefined'):
            transported_normals(basis, points, faces, np.zeros_like(field))

    def test_existing_opposite_shin_and_midline_are_fixed(self):
        data = dict(names=['lowerleg01.L', 'upperleg02.L', 'lowerleg02.R', 'lowerleg02.L'],
                    attributes=dict(POSITION=np.array([[.1, .5, 0.], [1e-10, .5, 0.], [-.1, .5, 0.]]),
                                    JOINTS_0=np.tile(np.arange(4), (3, 1)),
                                    WEIGHTS_0=np.tile([.3, .5, .1, .1], (3, 1))))
        active, shift, bounds = exchange(data, 'knee')
        np.testing.assert_array_equal(active, [True, False, False])
        np.testing.assert_allclose(shift[0], [.75, -1., 0., .25])
        self.assertFalse(shift[1:].any())
        np.testing.assert_array_equal(bounds[0], [-.25, .25])

    def test_sole_cut_majority_toes_and_height_limits(self):
        mass = np.array([.8, .4, .99995, 1., .6, .6, .6])
        joints = np.tile([0, 1], (len(mass), 1))
        joints[-1, 0] = 2
        pos = np.tile([.1, .12, 0.], (len(mass), 1))
        pos[4:6, 1] = [.055, .18]
        data = dict(names=['foot.L', 'lowerleg02.L', 'toe1-1.L'],
                    attributes=dict(POSITION=pos, JOINTS_0=joints, WEIGHTS_0=np.c_[mass, 1. - mass]))
        active, shift, bounds = exchange(data, 'ankle')
        np.testing.assert_array_equal(np.flatnonzero(active), [0, 1])
        self.assertLess(mass[0] + bounds[0, 1], .9999)
        self.assertGreater(mass[0] + bounds[0, 0], .5)
        self.assertLess(mass[1] + bounds[1, 1], .5)
        self.assertFalse(shift[2:].any())

    def test_experiment_cannot_use_parent_or_studio_run_names(self):
        for run in ('carry-grip-g7b-short', 'carry-leg-..', 'carry-leg-a/b', 'carry-morning-verify'):
            with self.assertRaises(ValueError):
                directory(run)
        self.assertEqual(directory('carry-leg-unit').name, 'carry-leg-unit')
        self.assertIs(BLOCKS['public_ready'], False)
        self.assertEqual(BLOCKS['loaded_gait'], 'BLOCKED')

    def test_missed_original_patch_and_border_triangle_still_veto(self):
        ok = dict(passed=True, minimum=.5, maximum=2., triangles_below_tenth_area=0)
        regions = {k: ok for k in BANDS}
        row = dict(time_s=.413, before=regions, after=regions, revised_mask=regions,
                   changes=dict(confirmed=dict(before=1, after=0, introduced=[], resolved=[[8, 9]])),
                   incident=dict(after=dict(edges=0, faces=0)), registered_pass=True,
                   max_m=.02, floor_m=.0001, edited_floor_m=.060, prior_loss={'R': {'ring': [1]}})
        result = verdict([row], [.413])
        self.assertTrue(result['lower_shape_pass'])
        self.assertTrue(result['registered_pass'])
        self.assertFalse(result['grip_transfer_pass'])
        row['incident']['after']['faces'] = 1
        self.assertFalse(verdict([row], [.413])['lower_shape_pass'])
        row['incident']['after']['faces'] = 0
        for mask in ('after', 'revised_mask'):
            other = {**row, mask: dict(regions, hip=dict(ok, passed=False, minimum=.4999))}
            self.assertFalse(verdict([other], [.413])['lower_shape_pass'])
        with self.assertRaisesRegex(ValueError, 'observations'):
            verdict([row], [.413, 1.383])


FIT = directory('carry-leg-g14b-fit') / 'fit.json'


@unittest.skipUnless(FIT.is_file() and all((study_folder('carry-grip-g7b-' + s) / 'study.json').is_file()
                                          for s in ('standard', 'short')), 'Local Walk and fitted skin required')
class CarryExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = parent('standard')
        cls.fields = read_fit(FIT, FIT_SHA)['fields']

    def test_same_exchange_at_worst_and_held_out_poses(self):
        for source in (self.source, parent('short')):
            doc, blob, revised = derivative(source, self.fields)
            self.assertEqual(doc['animations'], source.clip.gltf['animations'])
            self.assertEqual(doc['nodes'], source.clip.gltf['nodes'])
            self.assertTrue(blob.startswith(source.clip.blob))
            self.assertIs(doc['asset']['extras']['diagnostic']['public_ready'], False)
            with TemporaryDirectory() as temp:
                path = Path(temp) / 'copy.glb'
                save(path, doc, blob)
                clip, current = verify(path, (doc, blob, revised))
            grid, _ = clocks(clip)
            mask = lower_setup(source.skin)
            for t in (grid[50], .413, 1.383, grid[-1]):
                world = clip.world(t)
                self.assertEqual(world, source.clip.world(t))
                self.assertFalse(lower_shape(posed_vertices(source.data, world), mask)['hip']['passed'])
                result = lower_shape(posed_vertices(current, world), mask)
                self.assertTrue(all(row['passed'] for row in result.values()), result)

    @unittest.skipUnless((study_folder('carry-grip-g7b-standard') / 'contacts.json').is_file(),
                         'Pinned parent hand measurements required')
    def test_invariance_proof_agrees_with_fresh_bilateral_inspection(self):
        expected = derivative(self.source, self.fields)
        with TemporaryDirectory() as temp:
            path = Path(temp) / 'copy.glb'
            save(path, *expected[:2])
            clip, data = verify(path, expected)
        proof = Readback(self.source, clip, data, reuse=True)
        # Replay the same scalar type as the original packed-clock reader.
        t = clocks(clip)[1][1]
        self.assertEqual(t, 1.383)
        observed = proof.sample(t)
        self.assertTrue(observed['registered_pass'])
        self.assertTrue(observed['prior_loss']['R']['little'])
        self.assertEqual(observed, Readback(self.source, clip, data).sample(t))

    def test_welded_weights_preserve_nonzero_slots_and_lower_side(self):
        prior = self.source.skin
        new = apply(prior, self.fields)
        a = prior['attributes']
        w = new['attributes']['WEIGHTS_0']
        np.testing.assert_array_equal(w, w[welded_rows(prior)])
        np.testing.assert_array_equal(w > 0., a['WEIGHTS_0'] > 0.)
        self.assertLessEqual(abs(w.sum(1) - 1.).max(), 2e-7)
        self.assertLessEqual(abs(w.astype(float) - a['WEIGHTS_0']).sum(1).max(), .5)
        middle = np.abs(a['POSITION'][:, 0]) <= 1e-6
        self.assertTrue(middle.any())
        np.testing.assert_array_equal(w[middle], a['WEIGHTS_0'][middle])
        for suffix, sign in (('.L', -1), ('.R', 1)):
            opposite = np.array([n.endswith(suffix) for n in prior['names']])[a['JOINTS_0']]
            mask = opposite & (a['POSITION'][:, :1] * sign > 0)
            np.testing.assert_array_equal(w[mask], a['WEIGHTS_0'][mask])

    def test_fit_rejects_nonfinite_out_of_bounds_and_wrong_row(self):
        for k, value in (('mass', float('nan')), ('mass', .250001), ('rows', -1)):
            changed = deepcopy(self.fields)
            changed['hip'][k][0] = value
            with self.assertRaises(ValueError):
                apply(self.source.skin, changed)
        with self.assertRaises(ValueError):
            apply(self.source.skin, dict(self.fields, approved=True))
        with self.assertRaises(ValueError):
            read_fit(FIT, '0' * 64)

    def test_reconstruction_does_not_accept_extra_approval_or_changed_bytes(self):
        expected = derivative(self.source, self.fields)
        doc, blob, _ = expected
        with TemporaryDirectory() as temp:
            for change in ('metadata', 'pose', 'weights'):
                altered, payload = deepcopy(doc), blob.copy()
                if change == 'metadata':
                    altered['asset']['extras']['diagnostic']['public_ready'] = True
                elif change == 'pose':
                    altered['animations'][0]['samplers'][0]['interpolation'] = 'STEP'
                else:
                    payload[-1] ^= 1
                path = Path(temp) / (change + '.glb')
                save(path, altered, payload)
                with self.assertRaisesRegex(ValueError, 'derivative'):
                    verify(path, expected)
