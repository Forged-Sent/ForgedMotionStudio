"""Geometry and custody checks for the directional ankle study."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import body
import motion_clip_ankle as ankle
from motion_clip_corrective import region
from motion_clip_flank import surface_domain, transport
from motion_clip_flank_review import INTERVALS
from motion_clip_holdout import PACK_ONLY, source
from motion_clip_leg_review import PINS, extend_ankles, replay
from motion_clip_rig import ATHLETE, bind_body
from motion_clip_strain import norm
from motion_clips import BASIC, PROFILES, directory, encoded


class AnkleDriverTests(unittest.TestCase):
    def setUp(self):
        names = [name + '.' + side for side in 'LR' for name in ('lowerleg02', 'foot', 'toe1-1')]
        inverse = np.tile(np.eye(4), (len(names), 1, 1))
        inverse[[1, 4], :3, 3] = [[-.2, -.1, .02], [.2, -.1, .02]]
        self.skin = dict(names=names, ibm=inverse)
        self.turns = [[0., 0., 0.], [40., -20., 15.], [-30., 5., -13.]]
        self.ops = ankle.stress(self.skin, self.turns)

    def test_mirrored_axial_vectors_and_both_banks_of_each_fold(self):
        np.testing.assert_allclose(ankle.angles(self.skin, self.ops, 'R'), self.turns, atol=1e-12)
        left = ankle.drive(self.skin, self.ops, 'L')
        np.testing.assert_allclose(left, ankle.drive(self.skin, self.ops, 'R'))
        np.testing.assert_array_equal(left > 0, [[0]*5, [1, 0, 1, 1, 0], [0, 1, 0, 0, 1]])
        self.assertTrue((left <= 1.).all())

    def test_pivot_fixed_and_toes_follow_foot(self):
        for foot in (1, 4):
            pivot = np.linalg.inv(self.skin['ibm'][foot])[:, 3]
            np.testing.assert_allclose(self.ops[:, foot] @ pivot, np.tile(pivot, (3, 1)), atol=1e-14)
            np.testing.assert_array_equal(self.ops[:, foot], self.ops[:, foot+1])
            np.testing.assert_array_equal(self.ops[:, foot-1], np.tile(np.eye(4), (3, 1, 1)))

    def test_world_turn_and_translation_cancel_and_feet_are_independent(self):
        world = np.eye(4)
        world[:3, :3] = Rotation.from_rotvec([-.9, .35, .4]).as_matrix()
        world[:3, 3] = [.3, 1., -4.]
        changed = world @ self.ops
        changed[:, 4] = changed[0, 4]
        np.testing.assert_allclose(ankle.drive(self.skin, changed, 'L'),
                                   ankle.drive(self.skin, self.ops, 'L'), atol=1e-13)
        np.testing.assert_allclose(ankle.drive(self.skin, changed, 'R'), 0., atol=1e-13)

    def test_unsupported_turns_are_visible_even_if_the_driver_saturates(self):
        ops = ankle.stress(self.skin, [[88., -49., 25.], [-61., 11., -22.]])
        ops[:, 1] = np.eye(4)
        report = ankle.envelope(self.skin, ops)
        self.assertEqual([report[s]['outside'] for s in 'LR'], [0, 2])
        self.assertEqual(ankle.drive(self.skin, ops, 'R')[0, 0], 1.)
        for bad in ([], [[np.nan, 0., 0.]], [[180., 0., 0.]], [[0., 0.]]):
            with self.assertRaisesRegex(ValueError, 'stress sweep'):
                ankle.stress(self.skin, bad)

    def test_adding_modes_preserves_existing_curve_values_and_original_keys(self):
        clock = np.array([0., .005, .00503, .012], dtype='<f4')
        prior = np.array([[.3], [.2], [.1], [.7]], dtype='<f4')
        vectors = [dict(POSITION=np.array([[.01, 0., 0.]])) for _ in ankle.NAMES]

        def sweep(clip, skin, t):
            return ankle.stress(skin, np.column_stack((35*(t/.012)**2, 0*t, 0*t)))

        with patch('motion_clip_leg_review.operators_at', sweep), patch.object(ankle, 'targets', return_value=vectors):
            revised, values, _ = extend_ankles(None, self.skin, {}, clock, prior, [])
        self.assertGreater(len(revised), len(clock))
        np.testing.assert_array_equal(values[np.searchsorted(revised, clock), :1], prior)
        np.testing.assert_array_equal(values[:, 0], np.interp(revised, clock, prior[:, 0]).astype('<f4'))

    def test_wrong_directional_fit_cannot_fall_back_to_static_skin(self):
        with TemporaryDirectory() as tmp, patch('motion_clips.OUTPUT', Path(tmp).resolve()):
            folder = directory('bad')
            folder.mkdir()
            (folder / 'ankle-fit.json').write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'Changed study fit'):
                replay('push-up', 'missing', 'missing', 'missing', 'missing', 'missing', 'missing', 'bad')

    def test_takeoff_is_an_unregistered_cc0_stress_control_only(self):
        data, dense, meta, _, _ = source('takeoff')
        self.assertEqual(data['source_sha256'], BASIC.sha256)
        self.assertEqual((meta['index'], meta['clip'], meta['asset']), (33, 'Jump_Start', None))
        self.assertEqual((meta['animation_sha256'], sha256(encoded(data)+b'\n').hexdigest()), PACK_ONLY['takeoff'])
        self.assertEqual(data['frames'], dense['frames'][::8])
        self.assertIn('takeoff-control', PINS)
        self.assertNotIn('takeoff-control', INTERVALS)
        self.assertNotIn('takeoff-control', PROFILES)
        self.assertFalse(meta['movement_approved'] or meta['public_ready'])


@unittest.skipUnless(ATHLETE.is_file(), 'Private MPFB bind required')
class AnkleGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skin = body(*bind_body())
        cls.record = ankle.fit()

    def test_welded_fields_preserve_low_skin_and_reject_changed_neighbors(self):
        skin = self.skin
        weld, _ = region(skin)
        for target in ankle.targets(skin, self.record):
            for v in target.values():
                np.testing.assert_array_equal(v[weld], v)
                self.assertFalse(v[skin['attributes']['POSITION'][:, 1] <= .055].any())
        rows, active = surface_domain(skin, *ankle.patch(skin, 'L'))[:2]
        weights = skin['attributes']['WEIGHTS_0'].copy()
        weights[rows[~active][0], 0] += .001
        edited = dict(skin, attributes=dict(skin['attributes'], WEIGHTS_0=weights))
        with self.assertRaisesRegex(ValueError, 'ankle bind'):
            list(ankle.targets(edited, self.record))

    def test_off_grid_rotations_repair_strain_without_inverting_incident_faces(self):
        skin = self.skin
        # Include the high flexion / near-neutral twist that failed the coarser grid.
        ops = ankle.stress(skin, [[75., -3.31, 22.27], [75., .34, -19.28], [-49., -24., -6.],
                                  [-33., -9.5, 8.2], [42., -6., 3.], [68., -34., 12.]])
        for side, block in zip('LR', self.record['fields'], strict=True):
            rows, free, p, tri, edges, rest = surface_domain(skin, *ankle.patch(skin, side))
            x, linear = transport(skin, rows, ops)
            shifts = ankle.drive(skin, ops, side) @ (1000*np.array(block['offsets_m']))
            y = x.copy()
            y[:, free] += np.einsum('tnij,ntj->tni', linear[:, free], shifts)
            a, b = edges.T
            self.assertLess((norm(x[:, a] - x[:, b]) / rest).min(), .5)
            ratio = norm(y[:, a] - y[:, b]) / rest
            self.assertGreaterEqual(ratio.min(), .5)
            self.assertLessEqual(ratio.max(), 2.)
            i, j, k = tri.T
            average = linear[:, tri].mean(axis=2)
            u, v = [np.einsum('tfij,fj->tfi', average, p[t]-p[i]) for t in (j, k)]
            normals = np.cross(u, v)
            actual = np.cross(y[:, j]-y[:, i], y[:, k]-y[:, i])
            signed = (actual * normals).sum(axis=2) / norm(normals)
            self.assertTrue((signed >= .1*norm(np.cross(p[j]-p[i], p[k]-p[i]))).all())
