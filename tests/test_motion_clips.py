"""Source, canonical motion and MPFB diagnostic boundaries, including bad controls."""

import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import motion_clips as intake
from motion_clip_geometry import motion_range, patches, phases, support_summary
from motion_clip_review import check_contacts, consumer, schedule
from motion_clip_rig import ATHLETE, CanonicalRig, SEGMENTS, bind_body, unit, yup
from exercise_variations import VARIATIONS


class ClipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g, cls.b, cls.record = intake.open_pack(intake.ADDON)
        cls.anims = {a['name']: a for a in cls.g['animations']}
        cls.motions = {name: intake.selected(intake.candidate(name))[0] for name in intake.PROFILES}

    def test_pinned_inventory_and_real_rejected_control(self):
        base, blob, basic = intake.open_pack(intake.BASIC)
        self.assertEqual((75, 87), (len(self.anims), len(base['animations'])))
        self.assertEqual((5292804, 5656648), (self.record['source']['bytes'], basic['source']['bytes']))
        self.assertEqual((139, 91), (len(intake.references()), len({x['family'] for x in intake.references().values()})))
        self.assertEqual([c['action'] for c in VARIATIONS.values()], ['generate', 'generate', 'review_only', 'planned'])
        self.assertFalse(VARIATIONS.keys() & intake.PROFILES.keys())
        bad = base['animations'][78]
        self.assertEqual(bad['name'], 'Sword_Regular_C_RM')
        with self.assertRaisesRegex(ValueError, 'Duplicate channel'):
            intake.structure(base, blob, bad)
        walk, = [a for a in base['animations'] if a['name'] == 'Walk']
        self.assertEqual(intake.structure(base, blob, walk)['targets'], 198)

    def test_profile_is_exact_and_cannot_grant_approval(self):
        for key in intake.PROFILES:
            data = intake.candidate(key)
            for change in [dict(clip='Walk'), dict(asset='motion/cc0/walk'), dict(family='locomotion'),
                           dict(source_sha256='1' * 64), dict(rig_sha256='0' * 64), dict(notice_sha256='0' * 64),
                           dict(contact=None), dict(required_surfaces=[]), dict(variation_id='kneeling-push-up'),
                           dict(forearm_twist_share=1.0),
                           dict(public_ready=0), dict(movement_approved=True), dict(appearance='approved'),
                           dict(generation_state='human-approved'), dict(generation_state='validated export')]:
                with self.subTest(key=key, change=change), self.assertRaises(ValueError):
                    intake.checked_profile({**data, **change})
        for invalid in ('Pushup', 'jumping-jacks', 'air-squat', 'Jog', '../push-up'):
            with self.assertRaises(ValueError):
                intake.candidate(invalid)

    def test_wrong_source_notice_and_rig_rejected_before_sampling(self):
        for path in (intake.ADDON.path, intake.NOTICE):
            with self.assertRaisesRegex(ValueError, 'bytes'):
                intake.pinned(path, '0' * 64)
        with patch.object(intake, 'rig_hash', return_value='f' * 64), self.assertRaisesRegex(ValueError, 'skeleton'):
            intake.open_pack(intake.ADDON)
        g = dict(self.g, nodes=copy.deepcopy(self.g['nodes']))
        node = next(n for n in g['nodes'] if n['name'] == 'hand_l')
        node['name'] = 'hand_r'
        with self.assertRaisesRegex(ValueError, 'skeleton'):
            intake.rig_hash(g, self.b)
        blob = bytearray(self.b)
        a = self.g['accessors'][self.g['skins'][0]['inverseBindMatrices']]
        offset = self.g['bufferViews'][a['bufferView']]['byteOffset'] + a.get('byteOffset', 0)
        np.frombuffer(blob, '<f4', 1, offset)[0] = np.nan
        with self.assertRaisesRegex(ValueError, 'Nonfinite'):
            intake.rig_hash(self.g, blob)

    def test_bad_keys_and_duplicate_in_selected_animation(self):
        animation = copy.deepcopy(self.anims['Pushup'])
        channel = animation['channels'][0]
        animation['channels'].append(channel)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            intake.structure(self.g, self.b, animation)
        animation['channels'].pop()
        for path, value in [('input', [0., 0.]), ('input', [1., 0.]), ('input', [0., np.nan]),
                            ('input', [-1., 1.]), ('input', [0., .021]), ('output', [np.inf])]:
            blob = bytearray(self.b)
            a = self.g['accessors'][animation['samplers'][channel['sampler']][path]]
            offset = self.g['bufferViews'][a['bufferView']]['byteOffset'] + a.get('byteOffset', 0)
            np.frombuffer(blob, '<f4', len(value), offset)[:] = value
            with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                intake.structure(self.g, blob, animation)
        animation['channels'].pop()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            intake.structure(self.g, self.b, animation)

    def test_real_clock_endpoints_root_and_side_controls(self):
        for key, count in [('jumping-jack', 31), ('push-up', 38)]:
            m = self.motions[key]
            self.assertEqual(m['source_sha256'], intake.ADDON.sha256)
            self.assertEqual(m['notice_sha256'], intake.NOTICE_SHA)
            self.assertEqual(len(m['frames']), count)
            self.assertEqual(m['frames'][-1]['time_s'], (count - 1) / 24)
            self.assertFalse(m['public_ready'])
            self.assertGreater(max(abs(f['root'][2]) for f in m['frames']), .12)
            clip = intake.Clip(self.g, self.b, m['clip'])
            world = clip.world(0.)
            points = {n: np.asarray(intake.motion.yup_to_blender(intake.motion.qa_glb.m_pos(world[i])))
                      for n, i in clip.by_name.items()}
            frame = copy.deepcopy(m['frames'][0])
            for field in ('dirs', 'twists'):
                frame[field]['hand.L'], frame[field]['hand.R'] = frame[field]['hand.R'], frame[field]['hand.L']
            with self.assertRaisesRegex(ValueError, 'direction'):
                intake.check_pose(frame, points, np.array(m['pelvis_origin_m']), np.array(m['source_to_canonical_yaw']))
            for corrupt in [lambda f: f['dirs'].pop('hand.R'), lambda f: f['root'].__setitem__(0, np.inf),
                            lambda f: f.update(time_s=0), lambda f: f['dirs'].update(spine=[0., 0., 0.]),
                            lambda f: f['pelvis'].update(left=[-1., 0., 0.])]:
                invalid = copy.deepcopy(m)
                corrupt(invalid['frames'][1])
                with self.assertRaises(ValueError):
                    intake.validate_frames(invalid, clip.duration)

    @unittest.skipUnless(ATHLETE.is_file(), 'Local MPFB athlete fixture unavailable')
    def test_both_real_sources_drive_the_same_rig(self):
        rig = CanonicalRig(*bind_body())
        for key, m in self.motions.items():
            profile = intake.PROFILES[key]
            self.assertEqual(set(patches(rig.skin, profile.contact, False)), set(intake.CONTACTS[profile.contact]))
            for sample in m['frames'][::9]:
                changes, _ = rig.apply(sample, np.array([0., .9, 0.]), 1., 0., profile.forearm_twist_share)
                pose = rig.bind.pose()
                pose.changes = changes
                world = {i: pose.world(i) for i in rig.skin['joints']}
                for name in SEGMENTS:
                    self.assertLess(np.linalg.norm(rig.direction(world, name) - unit(yup(sample['dirs'][name]))), 1e-5)


class EvidenceTests(unittest.TestCase):
    def test_no_shortened_parity_or_relabelled_browser_run(self):
        clock = schedule(1.25)
        self.assertEqual(len(clock), 19)
        expected = dict(variation='jumping-jack', duration_s=1.25, sha256='a'*64,
                        samples_sha256='b'*64, motion_sha256='c'*64,
                        samples=[dict(time=t, surface=name, vertices=70325, joints=list(range(163)))
                                 for t, name in clock])
        report = dict(status='PASS', tolerance_m=1e-5, public_ready=False,
                      variation='jumping-jack', glb_sha256='a'*64, samples_sha256='b'*64, motion_sha256='c'*64,
                      samples=[dict(time=t, pixels=width, vertices=70325, joints=163, skin_m=0., joint_m=0.)
                               for width in (320, 960) for t, _ in clock])
        consumer(report, expected, True)
        for change in (dict(public_ready=True), dict(variation='push-up'), dict(glb_sha256='1'*64),
                       dict(samples_sha256='3'*64), dict(samples=report['samples'][19:])):
            with self.assertRaises(ValueError):
                consumer({**report, **change}, expected, True)
        with self.assertRaisesRegex(ValueError, 'subframe'):
            consumer(report, {**expected, 'samples': [expected['samples'][i] for i in (0, 1, -1)]}, True)
        for value in (1e-5, float('nan'), -1., False):
            report['samples'][-1]['skin_m'] = value
            with self.assertRaises(ValueError):
                consumer(report, expected, True)

    def test_missing_or_misreported_contacts_cannot_be_sealed(self):
        profile = intake.candidate('push-up')
        surfaces = profile['required_surfaces']
        common = dict(ankle_span_m=.2, pelvis=[0., .3, 0.], head=[0., .4, .5], body_min_m=0.,
                      sides={s: dict(elbow_flexion_deg=10., wrist_above_head_m=-.3) for s in 'LR'})
        src = [dict(**common, time_s=t, flight=False, clearance_m=0., gaps_m=dict.fromkeys(surfaces, 0.))
               for t in (0., .1)]
        rows = [dict(**common, time_s=t, strain=dict(minimum=.2, maximum=3., passed=False, triangles_below_tenth_area=3),
                     supports={s: dict(expected_floor=True, expected_height_m=0., lowest_m=.04, witness=100,
                                       contact_step_m=0. if t else None, drift_m=0., passed=False) for s in surfaces})
                for t in (0., .1)]
        geo = dict(samples=rows, supports=support_summary(rows, surfaces), minimum_body_y_m=0.,
                   floor_band_m=.001, slip_limit_m=.001, source_range=motion_range(src), target_range=motion_range(rows),
                   source_phases=phases(src), strain_pass=False, loop_pass=False, loop_surface_m=.02, contact_pass=False)
        check_contacts(geo, dict(samples=src), profile, 1.)
        for change in (lambda g: g.update(contact_pass=True), lambda g: g.update(strain_pass=True),
                       lambda g: g.update(loop_pass=True), lambda g: g.update(supports=dict.fromkeys(surfaces)),
                       lambda g: g['samples'][0].update(supports=dict.fromkeys(surfaces)),
                       lambda g: g['samples'][0]['supports']['palm.L'].update(passed=True),
                       lambda g: g['samples'][1]['supports']['toe.R'].update(drift_m=None),
                       lambda g: g['samples'][0]['supports']['toe.L'].update(lowest_m=float('nan'))):
            corrupted = copy.deepcopy(geo)
            change(corrupted)
            with self.assertRaises(ValueError):
                check_contacts(corrupted, dict(samples=src), profile, 1.)
