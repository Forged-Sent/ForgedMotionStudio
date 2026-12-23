"""Wrist contraction, handedness, field custody and 24 fps scene playback."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_dense import check_browser
from motion_clip_sampled import check_study
from motion_clip_sampler import Timeline
import motion_clip_wrist as wrist


class WristTests(unittest.TestCase):
    def setUp(self):
        names = [name + '.' + side for side in 'LR'
                 for name in ('lowerarm02', 'wrist', 'finger2-1', 'finger5-1', 'finger3-1')]
        # Fingers along Y, index on the +X side of the left palm.
        bind = np.tile(np.eye(4), (10, 1, 1))
        bind[:5, :3, 3] = [[0, -1, 0], [0, 0, 0], [.3, 1, 0], [-.3, 1, 0], [0, 1, 0]]
        bind[5:, :3, 3] = bind[:5, :3, 3] * [-1, 1, 1]
        self.skin = dict(names=names, ibm=np.linalg.inv(bind))
        self.ops = np.tile(np.eye(4), (4, 10, 1, 1))
        rotations = Rotation.from_rotvec([[0, 0, 0], [90, 0, 0], [-60, 0, 0], [0, 0, 45]], degrees=True)
        self.ops[:, 1, :3, :3] = rotations.as_matrix()
        mirror = np.diag([-1., 1., 1.])
        self.ops[:, 6, :3, :3] = mirror @ rotations.as_matrix() @ mirror

    def test_split_tracks_lost_squared_length_and_both_sides(self):
        for side in 'LR':
            result = wrist.drive(self.skin, self.ops, side)
            np.testing.assert_allclose(result, [[0, 0, 0], [.5, 0, 0], [0, .25, 0],
                                                [0, 0, np.sin(np.pi/8)**2]], atol=1e-14)
            tangent = np.array([0., 1., 0.])
            blended = (tangent + self.ops[:, 1, :3, :3] @ tangent) / 2
            np.testing.assert_allclose(result.sum(1), 1 - (blended**2).sum(1), atol=1e-14)

    def test_common_turn_and_forearm_translation_cancel(self):
        world = np.eye(4)
        world[:3, :3] = Rotation.from_rotvec([.3, .4, -1.]).as_matrix()
        world[:3, 3] = [2., 1., 4.]
        posed = world @ self.ops
        posed[:, 5] = posed[:, 6]
        np.testing.assert_allclose(wrist.drive(self.skin, posed, 'L'),
                                   wrist.drive(self.skin, self.ops, 'L'), atol=1e-13)
        np.testing.assert_allclose(wrist.drive(self.skin, posed, 'R'), 0., atol=1e-13)

    def test_undefined_palm_has_no_arbitrary_fallback(self):
        self.skin['ibm'][2] = self.skin['ibm'][3]
        with self.assertRaisesRegex(ValueError, 'Undefined'):
            wrist.drive(self.skin, self.ops, 'L')

    def test_fold_distinguishes_flat_right_angle_inverted_and_collapsed(self):
        points = np.tile(np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., -1., 0.]]),
                         (4, 1, 1))
        points[1:, 3] = [[0., 0., 1.], [0., 1., 0.], [.5, 0., 0.]]
        faces, pairs = np.array([[0, 1, 2], [1, 0, 3]]), np.array([[0, 1]])
        np.testing.assert_allclose(wrist.folds(points[:3], faces, pairs), [[0.], [90.], [180.]])
        with self.assertRaisesRegex(ValueError, 'Undefined'):
            wrist.folds(points, faces, pairs)

    def test_sparse_offsets_and_normals_follow_seam_copies_only(self):
        weld = np.array([0, 1, 0, 3, 4, 3])
        elbow = np.array([False, True, False, False, False, False])
        vector = np.eye(3)[None]
        blocks = [dict(side=side, rows=[row], offsets_m=vector*.001, normals=vector*.1)
                  for side, row in [('L', 0), ('R', 3)]]
        record = dict(schema='fms-wrist-field/1', calibration=wrist.TRAINING, athlete_sha256=wrist.ATHLETE_SHA,
                      fields=blocks, **wrist.UNAPPROVED)
        with patch.object(wrist, 'region', return_value=(weld, elbow)):
            targets = list(wrist.targets(self.skin, record))
            self.assertEqual(len(targets), 6)
            for i, target in enumerate(targets):
                for name, scale in [('POSITION', .001), ('NORMAL', .1)]:
                    expected = np.zeros((len(weld), 3), dtype='<f4')
                    expected[weld == (0 if i < 3 else 3), i % 3] = scale
                    np.testing.assert_array_equal(target[name], expected)
            for invalid in (1, 2, -1, len(weld), .5):
                blocks[0]['rows'] = [invalid]
                with self.subTest(row=invalid), self.assertRaisesRegex(ValueError, 'Invalid welded'):
                    list(wrist.targets(self.skin, record))

    def test_wrist_browser_requires_pinned_pair_and_both_hand_views(self):
        key = 'walk-control'
        common = dict(source_sha256='a'*64, motion_sha256='b'*64)
        geometry = dict(clip='walk', duration=1., vertices=3, joints=['hand'])
        job = dict(schema='fms-wrist-parity/1', variation=key, sha256=wrist.EXPORTS[key],
                   parent_sha256=wrist.PARENTS[key], wrist_fit_sha256=wrist.FIT_SHA,
                   study_sha256='c'*64, mpfb=dict(times=[.5], **geometry), views=dict(fold=.5), **common)
        measurements = [dict(width=w, count=1, sha256='d'*64) for w in (320, 960)]
        shots = [dict(path=f'capture/mpfb-{view}-fold-{w}.png', time=.5) for w in (320, 960)
                 for view in ('side', 'front', 'rear', 'right', 'left')]
        report = dict(inputs_sha256='e'*64, study_sha256=job['study_sha256'], errors=[], screenshots=shots,
                      mpfb=dict(source=False, playback=False, measurements=measurements, **geometry, **common))

        def verify(result, plan):
            check_browser(result, plan, 'e'*64, lanes=('mpfb',))

        verify(report, job)
        for changed in ('sha256', 'parent_sha256', 'wrist_fit_sha256', 'study_sha256'):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                verify(report, {**job, changed: '0'*64})
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            verify(dict(report, screenshots=shots[:-1]), job)
        with self.assertRaisesRegex(ValueError, 'Unexpected wrist'):
            verify(report, dict(job, source=job['mpfb']))

    def test_holdout_cannot_be_relabelled_or_used_in_fit(self):
        key = 'walk-control'
        self.assertNotIn(key, wrist.TRAINING)
        digest = wrist.EXPORTS[key]
        meta = dict(generation_state='research-only', **wrist.identity(key))
        record = dict(schema='fms-wrist-study/1', glb_sha256=digest, targets=wrist.NAMES,
                      rig_joints=163, **wrist.identity(key))
        check_study(record, meta, key, digest)
        for change in (dict(held_out=False), dict(parent_sha256='0'*64), dict(contacts='approved'),
                       dict(wrist_fit_sha256='0'*64), dict(movement_approved=True)):
            with self.assertRaises(ValueError):
                check_study(dict(record, **change), meta, key, digest)
            with self.assertRaises(ValueError):
                check_study(record, dict(meta, **change), key, digest)
        with self.assertRaisesRegex(ValueError, 'pinned wrist'):
            check_study(dict(record, glb_sha256='0'*64), meta, key, '0'*64)


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.callbacks = [object()]
        app = SimpleNamespace(handlers=SimpleNamespace(frame_change_pre=self.callbacks))
        fake = patch.dict(sys.modules, bpy=SimpleNamespace(app=app))
        fake.start()
        self.addCleanup(fake.stop)
        self.scene = SimpleNamespace(render=SimpleNamespace(fps=24, fps_base=1.),
                                     frame_current=23, frame_subframe=.000099)
        self.sampler = Mock(duration=1.)
        self.actions = [dict(action=object(), action_slot=object(), use_nla=nla) for nla in (True, False)]
        self.objects = [SimpleNamespace(animation_data=SimpleNamespace(**d)) for d in self.actions]
        self.driver = Timeline(self.scene, self.sampler, *self.objects)

    def check_restored(self):
        self.assertEqual(len(self.callbacks), 1)
        self.assertEqual([vars(o.animation_data) for o in self.objects], self.actions)

    def test_real_subframes_reverse_seeks_and_restored_actions(self):
        with self.driver:
            self.assertEqual(self.driver.seconds, 23.000099 / 24)
            self.assertTrue(all(o.animation_data.action is None and not o.animation_data.use_nla
                                for o in self.objects))
            self.callbacks[-1](object(), None)
            self.assertEqual(self.driver.updates, 1)
            self.scene.frame_current = 22
            self.scene.frame_subframe = .999901
            self.callbacks[-1](self.scene, None)
            self.sampler.seek.assert_called_with(22.999901 / 24)
            self.scene.frame_current = 24
            self.callbacks[-1](self.scene, None)
            self.sampler.seek.assert_called_with(1.)
            with self.assertRaisesRegex(ValueError, 'already attached'):
                with self.driver:
                    pass
        self.check_restored()

    def test_swallowed_callback_error_is_sticky(self):
        with self.assertRaisesRegex(RuntimeError, 'callback failed'):
            with self.driver:
                self.scene.render.fps = 192
                with self.assertRaisesRegex(ValueError, 'clock'):
                    self.callbacks[-1](self.scene, None)
        self.check_restored()

    def test_failed_attachment_does_not_leave_actions_detached(self):
        self.sampler.seek.side_effect = ValueError('broken local rotation')
        with self.assertRaisesRegex(ValueError, 'broken local rotation'):
            with self.driver:
                pass
        self.check_restored()
