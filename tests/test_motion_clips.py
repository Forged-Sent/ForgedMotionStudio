"""Source, canonical motion and MPFB diagnostic boundaries, including bad controls."""

import copy
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import motion_clips as intake
from motion_clip_contacts import FloorAudit, floor_summary, footprint, phase_audit
from motion_clip_geometry import (ContactTrace, check_source_samples, contact_views, distal_regions, motion_range, patch_slip, patches,
                                  pattern_evidence, phases, source_evidence, source_samples, support_summary)
from motion_clip_distal import canonical_yaw, digit_errors, extension
from motion_clip_flight import contact_keys, intervals
from motion_clip_review import capture_archive, check_contacts, check_dense, check_slip, consumer, retarget, schedule
from motion_clip_rig import ATHLETE, CanonicalRig, SEGMENTS, bind_body, posed_vertices, unit, yup
from motion_clip_source_native import (PREDICTION, SCHEMA as NATIVE_SCHEMA, component_prediction,
                                       subdivide_rotations, verify_native)
from motion_clip_support import PlantedSupport, root_shift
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
                           dict(forearm_twist_share=1.0), dict(free_finger_rays=not data['free_finger_rays']),
                           dict(toe_extension_limit_deg=90.), dict(constraint=None),
                           dict(public_ready=0), dict(movement_approved=True), dict(appearance='approved'),
                           dict(generation_state='human-approved'), dict(generation_state='validated export')]:
                with self.subTest(key=key, change=change), self.assertRaises(ValueError):
                    intake.checked_profile({**data, **change})
        for invalid in ('Pushup', 'jumping-jacks', 'air-squat', 'Jog', '../push-up'):
            with self.assertRaises(ValueError):
                intake.candidate(invalid)

    def test_toe_support_cannot_reuse_a_kneeling_reference(self):
        rows = intake.references()
        mapping = dict(intake.PROFILES)
        mapping['kneeling-push-up'] = mapping.pop('push-up')
        with patch.dict(intake.PROFILES, mapping, clear=True), \
                self.assertRaisesRegex(ValueError, 'Exact reference'):
            # Keep both motion pins present and move only the catalog key.
            intake.candidate('kneeling-push-up')
        rows['push-up']['movement'] = rows['kneeling-push-up']['movement']
        with patch.object(intake, 'references', return_value=rows), self.assertRaisesRegex(ValueError, 'Exact reference'):
            intake.candidate('push-up')

    def inventory_fixture(self, folder):
        header = intake.inventory_header(intake.fingerprint(intake.LIBRARY_PATH), intake.fingerprint(intake.CATALOG))
        assets = intake.checked_assets(intake.LIBRARY_PATH.read_bytes())
        packs = []
        for pack in (intake.ADDON, intake.BASIC):
            g, b, meta = intake.open_pack(pack)
            clips = []
            for index, anim in enumerate(g['animations']):
                item = intake.inventory_item(pack, index, anim, None, None)
                asset = assets.get(item['reference'])
                item = intake.inventory_item(pack, index, anim, asset, None)
                item.update(status='BLOCKED', reason='Unselected fixture')
                for key, profile in intake.PROFILES.items():
                    if asset and profile.asset == asset['id']:
                        item = intake.inventory_item(pack, index, anim, asset, intake.candidate(key))
                        data = self.motions[key]
                        raw = intake.encoded(data) + b'\n'
                        (folder / (key + '.json')).write_bytes(raw)
                        item.update(intake.structure(g, b, anim), status='PASS', generation_state='diagnostic',
                                    normalized_sha256=sha256(raw).hexdigest(), frames=len(data['frames']))
                clips.append(item)
            packs.append(dict(meta, clips=clips))
        return dict(header, packs=packs)

    def test_two_asset_ids_consume_canonical_bytes_and_reject_reissued_claims(self):
        ids = ['motion/cc0/pushup', 'motion/cc0/jumping-jacks']
        with TemporaryDirectory() as tmp, patch.object(intake, 'OUTPUT', Path(tmp).resolve()):
            folder = intake.directory('checked')
            folder.mkdir()
            record = self.inventory_fixture(folder)
            path = folder / 'inventory.json'

            def receive(value, assets=ids):
                raw = intake.encoded(value) + b'\n'
                path.write_bytes(raw)
                return intake.inventory_inputs('checked', sha256(raw).hexdigest(), assets)

            result = receive(record)
            self.assertEqual(list(result), ['push-up', 'jumping-jack'])
            for key, data in result.items():
                self.assertEqual(data, intake.encoded(self.motions[key]) + b'\n')
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                intake.inventory_inputs('checked', '0' * 64, ids)
            for names in ([], ids * 2, ['push-up'], ['motion/cc0/walk'], ['../pushup'], ['Pushup']):
                with self.subTest(ids=names), self.assertRaises(ValueError):
                    receive(record, names)
            for change in ('pack', 'approval', 'wrong-hash', 'duplicate', 'wrong-profile', 'rights',
                           'hidden-profile', 'unselected-approval', 'empty-pack', 'missing-contact'):
                fake = copy.deepcopy(record)
                pack = fake['packs'][0]
                row = pack['clips'][50]
                if change == 'pack':
                    pack['source']['sha256'] = intake.BASIC.sha256
                elif change == 'approval':
                    row['profile']['movement_approved'] = True
                elif change == 'wrong-hash':
                    row['normalized_sha256'] = 'a' * 64
                elif change == 'duplicate':
                    pack['clips'][2]['asset'] = row['asset']
                elif change == 'wrong-profile':
                    row['profile'] = pack['clips'][40]['profile']
                elif change == 'rights':
                    row['profile']['notice_sha256'] = 'b' * 64
                elif change == 'hidden-profile':
                    pack['clips'][2]['profile'] = row['profile']
                elif change == 'unselected-approval':
                    fake['packs'][1]['clips'][0]['public_ready'] = True
                elif change == 'empty-pack':
                    fake['packs'][1]['clips'].clear()
                else:
                    row['profile']['required_surfaces'].pop()
                with self.subTest(change=change), self.assertRaises(ValueError):
                    receive(fake)
            motion = folder / 'push-up.json'
            for value in (self.motions['jumping-jack'], dict(self.motions['push-up'], public_ready=True),
                          dict(self.motions['push-up'], fps=48)):
                raw = intake.encoded(value) + b'\n'
                motion.write_bytes(raw)
                record['packs'][0]['clips'][50]['normalized_sha256'] = sha256(raw).hexdigest()
                with self.assertRaises(ValueError):
                    receive(record)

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

    def test_reject_accessor_aliases_and_short_views_even_if_binary_is_long_enough(self):
        for field in ('sampler', 'input', 'output', 'bufferView', 'byteLength', 'sparse'):
            g = copy.deepcopy(self.g)
            anim = g['animations'][40]
            channel = anim['channels'][0]
            sampler = anim['samplers'][channel['sampler']]
            accessor = g['accessors'][sampler['input']]
            if field == 'sampler':
                channel[field] = -len(anim['samplers']) + channel[field]
            elif field in ('input', 'output'):
                sampler[field] -= len(g['accessors'])
            elif field == 'bufferView':
                accessor[field] -= len(g['bufferViews'])
            elif field == 'sparse':
                accessor[field] = {}
            else:
                g['bufferViews'][accessor['bufferView']][field] = 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                intake.structure(g, self.b, anim)

    def test_exact_source_keysets_bytes_and_canonical_snapshots(self):
        for key, index, linear, motion_hash in (
                ('jumping-jack', 40, 22, '38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c'),
                ('push-up', 50, 23, 'a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca')):
            motion, receipt = intake.selected(intake.candidate(key))
            self.assertEqual(receipt['index'], index)
            self.assertEqual(receipt['animation_sha256'], sha256(intake.encoded(self.g['animations'][index])).hexdigest())
            self.assertEqual(receipt['source']['sha256'], sha256(intake.ADDON.path.read_bytes()).hexdigest())
            self.assertEqual(receipt['notice']['sha256'], sha256(intake.NOTICE.read_bytes()).hexdigest())
            self.assertEqual(receipt['paths'], dict(translation=66, scale=66, rotation=66))
            self.assertEqual(receipt['interpolation'], dict(LINEAR=linear, STEP=198-linear))
            self.assertEqual(sha256(intake.encoded(motion) + b'\n').hexdigest(), motion_hash)
            self.assertEqual(motion['frames'][0], dict(motion['frames'][1], time_s=0.))

    def test_source_mapping_and_rotations_cannot_self_validate(self):
        with patch.dict(intake.motion.M2M_SEG, {'hand.L': ('hand_l', 'index_01_l')}), self.assertRaisesRegex(
                ValueError, 'mapping'):
            intake.selected(intake.candidate('push-up'))
        real = intake.motion.from_m2m
        for field in ('pelvis', 'twists', 'clip'):
            def changed(*args, **kwargs):
                data = real(*args, **kwargs)
                if field == 'clip':
                    data[field] = 'Walk'
                else:
                    # Still a proper right-handed basis or a valid unit roll.
                    for name in (['left', 'forward'] if field == 'pelvis' else ['hand.L']):
                        axes = data['frames'][9][field]
                        axes[name] = [-x for x in axes[name]]
                return data
            with patch.object(intake.motion, 'from_m2m', changed), self.subTest(field=field), self.assertRaises(ValueError):
                intake.selected(intake.candidate('push-up'))

    def test_importer_must_read_the_verified_pack_even_if_the_original_is_replaced(self):
        path = intake.ADDON.path
        original = path.read_bytes()
        read = Path.read_bytes
        for key, profile in intake.PROFILES.items():
            animation = self.anims[profile.clip]
            index = next(c['sampler'] for c in animation['channels']
                         if c['target']['path'] == 'translation' and
                         self.g['nodes'][c['target']['node']]['name'] == 'pelvis')
            a = self.g['accessors'][animation['samplers'][index]['output']]
            start = len(original) - len(self.b) + self.g['bufferViews'][a['bufferView']]['byteOffset']
            altered = bytearray(original)
            np.frombuffer(altered, '<f4', 3, start + a.get('byteOffset', 0) + 8 * 12)[1] += .01
            reads = 0
            def replace(p):
                nonlocal reads
                if p != path:
                    return read(p)
                reads += 1
                return bytes(altered) if reads in (2, 3) else original
            with self.subTest(key=key), patch.object(Path, 'read_bytes', replace):
                try:
                    data, _ = intake.selected(intake.candidate(key))
                except ValueError as error:
                    self.assertIn('bytes', str(error))
                else:
                    self.assertEqual(data['frames'][9]['root'], self.motions[key]['frames'][9]['root'])

    def test_raw_import_is_checked_before_world_root_replacement(self):
        real = intake.motion.from_m2m
        for key in intake.PROFILES:
            for corrupt in (lambda d: d.update(movement_approved=True),
                            lambda d: d.update(public_ready=True),
                            lambda d: d['frames'][8].update(hip_height=9.99),
                            lambda d: d['frames'][8].update(root=[np.nan, 0., 0.]),
                            lambda d: d['frames'][8].update(root=[0., 0., .001]),
                            lambda d: d['frames'][8].update(time_s=9.),
                            lambda d: d['frames'][8]['dirs'].update(spine=[1.])):
                def changed(*args, **kwargs):
                    data = real(*args, **kwargs)
                    corrupt(data)
                    return data
                with self.subTest(key=key, line=corrupt.__code__.co_firstlineno), patch.object(
                        intake.motion, 'from_m2m', changed), self.assertRaises(ValueError):
                    intake.selected(intake.candidate(key))

    def test_shared_facing_and_roll_helpers_cannot_certify_themselves(self):
        for key in intake.PROFILES:
            for name, bad in (('_yaw_to_face_minus_y', [[-1., 0., 0.], [0., -1., 0.], [0., 0., 1.]]),
                              ('twist_ref', (1., 0., 0.))):
                with self.subTest(key=key, helper=name), patch.object(
                        intake.motion, name, return_value=bad), self.assertRaises(ValueError):
                    intake.selected(intake.candidate(key))

    def test_canonical_identity_requires_a_real_pack_action_and_exact_clock(self):
        for key, data in self.motions.items():
            duration = data['frames'][-1]['time_s']
            for change in (dict(clip='Walk'), dict(movement_approved=True), dict(tool='manual'),
                           dict(root_policy='foot-relative'), dict(generation_state='human-approved'),
                           dict(source_sha256=intake.BASIC.sha256, rig_sha256=intake.BASIC.rig_sha256,
                                source='Mesh2Motion human-base-animations.glb#' + data['clip'])):
                with self.subTest(key=key, fields=list(change)), self.assertRaises(ValueError):
                    intake.validate_frames({**data, **change}, duration)
            with self.assertRaises(ValueError):
                intake.validate_frames(data, duration + .01)

    def test_replay_rejects_geometrically_valid_but_foreign_bone_data(self):
        for key, data in self.motions.items():
            duration = data['frames'][-1]['time_s']
            for field in ('side', 'roll', 'travel', 'height'):
                other = copy.deepcopy(data)
                frame = other['frames'][10]
                if field == 'side':
                    for values in (frame['dirs'], frame['twists']):
                        values['forearm.L'], values['forearm.R'] = values['forearm.R'], values['forearm.L']
                elif field == 'roll':
                    frame['twists']['hand.R'] = [-x for x in frame['twists']['hand.R']]
                elif field == 'travel':
                    frame['root'][0] += .01
                else:
                    frame['hip_above_foot_joints_m'] += .01
                with self.subTest(key=key, field=field), self.assertRaisesRegex(ValueError, 'selected source'):
                    intake.validate_frames(other, duration)

    def test_skin_replay_rejects_wrong_side_or_missing_witness_at_a_midpoint(self):
        for key, profile in intake.PROFILES.items():
            times = np.arange(2 * len(self.motions[key]['frames']) - 1) / 48
            height, rows = source_samples(self.g, self.b, profile, times)
            left, right = intake.CONTACTS[profile.contact][:2]
            support = rows[11]['supports']
            for change in (dict(witness=None), dict(witness=support[right]['witness']),
                           dict(expected_floor=not support[left]['expected_floor'])):
                changed = dict(rows[11], supports={**support, left: {**support[left], **change}})
                with self.subTest(key=key, change=change), self.assertRaisesRegex(ValueError, 'contact'):
                    check_source_samples(profile, height, rows[:11] + [changed] + rows[12:], 48)

    def test_native_control_changes_only_linear_rotation_density(self):
        for label, expected in [('Jumping Jacks', 21), ('Pushup', 22)]:
            original = dict(self.g, animations=[self.anims[label]])
            before = intake.encoded(original)
            g, b, count = subdivide_rotations(original, self.b, 8)
            self.assertEqual(count, expected)
            self.assertEqual(intake.encoded(original), before)
            self.assertTrue(b.startswith(self.b))
            source, control = intake.Clip(original, self.b), intake.Clip(g, b)
            self.assertEqual(source.duration, control.duration)
            for node, tracks in source.tracks.items():
                for prop, (clock, values, mode) in tracks.items():
                    factor = 8 if mode == 'LINEAR' and prop == 'rotation' else 1
                    times, changed, kind = control.tracks[node][prop]
                    self.assertEqual(kind, mode)
                    self.assertEqual(times[::factor], clock)
                    self.assertEqual(changed[::factor], values)
                    self.assertEqual(len(times), (len(clock) - 1)*factor + 1)
            for t in (0., 11.25/24, 22.53125/24, source.duration):
                a, z = source.world(t), control.world(t)
                for node in a:
                    np.testing.assert_allclose(np.asarray(a[node])[:3, 3], np.asarray(z[node])[:3, 3],
                                               rtol=0., atol=1e-5)
        for invalid in (0, 1, True, 1.5, 17):
            with self.assertRaises(ValueError):
                subdivide_rotations(original, self.b, invalid)

    def test_component_interpolation_is_an_independent_off_grid_prediction(self):
        from hand_capabilities_validate import body

        skin = body(self.g, self.b)
        names = sorted(skin['names'])
        for action, tick in [('Jumping Jacks', 721), ('Pushup', 889)]:
            doc = dict(self.g, animations=[self.anims[action]])
            clip = intake.Clip(doc, self.b)
            times = [0., tick / 768, clip.duration]
            plan = dict(clip=action, samples=[dict(time=t, joints=dict.fromkeys(names), vertices=7399)
                                              for t in times])
            predicted = np.frombuffer(component_prediction(doc, self.b, plan), '<f4').reshape(3, 7465, 3)
            for i, t in enumerate(times):
                world = clip.world(t)
                heads = [np.asarray(world[clip.by_name[n]])[:3, 3] for n in names]
                real = np.vstack((posed_vertices(skin, world), heads)).astype('<f4')
                if i != 1:
                    np.testing.assert_array_equal(predicted[i], real)
                else:
                    delta = np.linalg.norm(predicted[i, :7399] - real[:7399], axis=1).max()
                    self.assertGreater(delta, 1e-6)
                    self.assertEqual(delta > 1e-5, action == 'Jumping Jacks')
            with self.assertRaisesRegex(ValueError, 'selected clip'):
                component_prediction(doc, self.b, dict(plan, clip='Walk'))
            plan['samples'][1]['joints'].pop('hand_l')
            with self.assertRaisesRegex(ValueError, 'skin'):
                component_prediction(doc, self.b, plan)

    def test_normalized_metadata_is_finite_and_pinned(self):
        for change in (dict(source_sha256='0' * 64), dict(rig_sha256=intake.BASIC.rig_sha256),
                       dict(notice_sha256='f' * 64), dict(public_ready=0), dict(pelvis_origin_m=[0., 0., np.nan]),
                       dict(source_to_canonical_yaw=-np.eye(3)), dict(source_to_canonical_yaw=np.full((3, 3), np.nan))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                intake.validate_frames({**self.motions['jumping-jack'], **change}, 1.25)
        data = copy.deepcopy(self.motions['jumping-jack'])
        data['frames'][4]['hip_above_foot_joints_m'] = np.nan
        with self.assertRaises(ValueError):
            intake.validate_frames(data, 1.25)

    def test_observed_contacts_and_family_markers_are_independent(self):
        for name, count, penetrations in [('jumping-jack', 481, 98), ('push-up', 593, 593)]:
            profile = intake.PROFILES[name]
            _, rows = source_samples(self.g, self.b, profile, np.arange(count) / 384)
            report = source_evidence(rows, profile)
            self.assertEqual(report['penetration_samples'], penetrations)
            self.assertTrue(report['pattern_observed'])
            self.assertFalse(report['loop_pass'] or report['contact_pass'] or report['movement_approved'])
            self.assertEqual(len(rows), count)
            if profile.contact == 'stance-flight':
                self.assertFalse(report['arms_down_at_start'] or report['arms_down_at_end'])
                self.assertTrue(report['narrow_between_flights'])
                self.assertEqual([round(e['start_s'] * 384) for e in report['phases']], [0, 99, 286, 289, 477])
                self.assertEqual(report['supports']['sole.R']['in_band_samples'], 8)
                self.assertGreater(report['supports']['sole.L']['max_continuous_drift_m'], .001)
                self.assertAlmostEqual(rows[0]['feet']['heel.L']['lowest_m'], -.004615, places=5)
                self.assertGreater(rows[98]['feet']['heel.L']['lowest_m'], .060)
                self.assertLess(rows[98]['feet']['toe.L']['lowest_m'], .001)
                self.assertAlmostEqual(rows[96]['extremities']['L']['toe_change_deg'], 19.57, places=2)
                self.assertEqual(contact_views(rows), dict(takeoff1=98/384, landing1=286/384,
                                                           takeoff2=288/384, landing2=477/384))
                clock = schedule(1.25, rows)
                self.assertEqual(len(clock), 35)
                for i in (98, 285, 288, 476):
                    self.assertIn((i/384 + 1/768, f'quarter-{i}-surface.f32'), clock)
                self.assertEqual(intervals(rows[::2])[0], [(0, 49), (143, 144), (239, 240)])
                rows[192]['ankle_span_m'] = .1
            else:
                self.assertEqual(report['lowest_head_s'], .75)
                self.assertAlmostEqual(report['pelvis_line_offset_m'][1], .0662, places=4)
                self.assertFalse(floor_summary(rows, profile.contact)['passed'])
                self.assertEqual(set(report['supports']), {'toe.L', 'toe.R', 'palm.L', 'palm.R'})
                self.assertTrue(all(s['failed_samples'] == count for s in report['supports'].values()))
                self.assertEqual(contact_views(rows), {})
                self.assertGreater(rows[0]['extremities']['R']['toe_change_deg'], 48.)
                self.assertEqual(extension(rows[0]['extremities'], profile.toe_extension_limit_deg),
                                 dict(L=36., R=36.))
                rows[288]['sides']['L']['elbow_flexion_deg'] = 0.
            self.assertFalse(source_evidence(rows, profile)['pattern_observed'])
            rows[1]['gaps_m'].pop(next(iter(rows[1]['gaps_m'])))
            with self.assertRaisesRegex(ValueError, 'contact'):
                source_evidence(rows, profile)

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

    @unittest.skipUnless(ATHLETE.is_file(), 'Local MPFB athlete fixture unavailable')
    def test_independent_mpfb_mapping_and_support_control(self):
        with patch.dict(SEGMENTS, {'hand.L': ('wrist.R', 'finger3-1.R')}), self.assertRaisesRegex(
                ValueError, 'mapping'):
            CanonicalRig(*bind_body())
        rig = CanonicalRig(*bind_body())
        source = self.motions['push-up']
        areas = patches(rig.skin, 'palm-toe-support', False)
        audit = FloorAudit(rig.skin, areas, 'palm-toe-support', False)
        tips = distal_regions(rig.skin)
        for index in (0, 18, 37):
            fr = source['frames'][index]
            pose = rig.bind.pose()
            pose.changes, _ = rig.apply(fr, np.array([0., .5, 0.]), 1., 0.)
            world = {n: pose.world(n) for n in rig.skin['joints']}
            before = posed_vertices(rig.skin, world)
            self.assertGreater(before[areas['palm.L'], 1].min(), .03)
            self.assertGreater(before[areas['toe.R'], 1].min(), .08)
            if index == 0:
                solve = PlantedSupport(rig, areas, pose, world)
            directions = {k: unit(yup(fr['dirs'][k])) for k in SEGMENTS}
            solve.apply(pose, world, directions)
            after = {n: pose.world(n) for n in rig.skin['joints']}
            xyz = posed_vertices(rig.skin, after)
            witness = audit.measure(xyz)
            self.assertGreater(witness['other_min_m'], .001)
            self.assertTrue(all(a['projected_m2'] > 0 for a in witness['footprints'].values()))
            for side in 'LR':
                gaps = witness['metacarpal_min_m']
                self.assertLess(min(gaps[f'metacarpal{n}.{side}'] for n in [1, 2]), .001)
                self.assertLess(min(gaps[f'metacarpal{n}.{side}'] for n in [3, 4]), .001)
            self.assertGreaterEqual(xyz[:, 1].min(), 0.)
            for name, ids in tips.items():
                if name.startswith(('finger', 'toe1.', 'toe2.')):
                    self.assertLess(xyz[ids, 1].min(), .001, name)
                else:
                    self.assertGreater(xyz[ids, 1].min(), .001, name)
            for key, ids in areas.items():
                self.assertLess(xyz[ids, 1].min(), .001)
                self.assertLess(np.linalg.norm(after[solve.chains[key][-1]][:3, 3] - solve.goals[key]), 1e-5)
            for k in SEGMENTS:
                self.assertLess(np.linalg.norm(rig.direction(after, k) - directions[k]), 1e-5)
            self.assertGreater(np.linalg.norm(directions['hand.L'] - yup(fr['dirs']['hand.L'])), .1)
            for node, matrix in pose.changes.items():
                if node != rig.bind.root:
                    np.testing.assert_array_equal(matrix[:3, 3], rig.bind.locals[node][:3, 3])


    @unittest.skipUnless(ATHLETE.is_file(), 'Local MPFB athlete fixture unavailable')
    def test_profile_bake_decodes_both_families_with_the_same_rig(self):
        for key, data in self.motions.items():
            profile = intake.PROFILES[key]
            if profile.contact == 'stance-flight':
                # At this rate the first narrow landing falls between keys.
                info = intake.structure(self.g, self.b, self.anims[profile.clip])
                data = intake.normalize(profile.pack, profile.clip, self.g, self.b, info, 96)
            times = np.arange(2 * len(data['frames']) - 1) / (2 * data['fps'])
            height, rows = source_samples(self.g, self.b, profile, times)
            g, b = bind_body()
            rig = CanonicalRig(g, b)
            areas = patches(rig.skin, profile.contact, False)
            def bake(motion, evidence):
                return rig.bake(g, b, motion, intake.candidate(key), height, evidence, areas)
            with self.assertRaisesRegex(ValueError, 'profile'):
                bake(dict(data, clip='Walk'), rows)
            with self.assertRaisesRegex(ValueError, 'clock'):
                bake(data, rows[1:])
            left, right = intake.CONTACTS[profile.contact][:2]
            with patch.dict(areas, {left: areas[right], right: areas[left]}), self.assertRaisesRegex(
                    ValueError, 'support mapping'):
                bake(data, rows)
            with self.assertRaisesRegex(ValueError, 'contact'):
                bake(data, [rows[0], dict(rows[1], clearance_m=.1), *rows[2:]])
            solve = bake(data, rows)
            self.assertLess(solve['direct_direction_error'], 1e-5)
            clip = intake.Clip(g, b, key)
            constraint = solve['constraint']
            self.assertEqual(constraint['method'], profile.constraint)
            self.assertEqual(len(constraint['targets']), len(data['frames']))
            if profile.contact == 'stance-flight':
                self.assertEqual([k['time_s'] for k in constraint['contact_keys']], [i/192 for i in (49, 143, 239)])
                for event in constraint['contact_keys']:
                    world = clip.world(event['time_s'])
                    root = np.array(world[rig.bind.root])[:3, 3]
                    self.assertLess(np.linalg.norm(root - event['root_target_m']), 1e-5)
                    sole = posed_vertices(rig.skin, world)
                    for name, ids in areas.items():
                        self.assertLess(sole[ids, 1].min(), .001, (name, event))
            for i in (0, data['fps']//4, 3*data['fps']//4, len(data['frames'])-1):
                world = clip.world(times[2*i])
                xyz = posed_vertices(rig.skin, world)
                for name, target in constraint['targets'][i]['dirs_y_up'].items():
                    self.assertLess(np.linalg.norm(rig.direction(world, name) - target), 1e-5)
                self.assertGreater(xyz[:, 1].min(), 0.)
                for ids in areas.values():
                    gap = xyz[ids, 1].min()
                    self.assertLess(abs(gap - rows[2*i]['clearance_m'] * solve['scale']), .001)
                if profile.free_finger_rays:
                    delta = digit_errors(clip, world, rows[2*i]['extremities'], canonical_yaw(data))
                    self.assertEqual(len(delta), 8)
                    self.assertLess(max(delta.values()), 1e-5)
                else:
                    for name, ids in distal_regions(rig.skin).items():
                        if name.startswith(('finger', 'toe1.', 'toe2.')):
                            self.assertLess(xyz[ids, 1].min(), .001)
            channels = g['animations'][0]['channels']
            self.assertEqual([c['target']['node'] for c in channels if c['target']['path'] != 'rotation'],
                             [rig.bind.root])


class EvidenceTests(unittest.TestCase):
    def test_batch_receiver_cannot_build_or_accept_changed_members(self):
        inputs = {'jumping-jack': b'jack', 'push-up': b'push'}
        assets = [intake.PROFILES[key].asset for key in inputs]
        with TemporaryDirectory() as tmp, patch.object(intake, 'OUTPUT', Path(tmp).resolve()), \
                patch('motion_clip_review.inventory_inputs', return_value=inputs), \
                patch('motion_clip_review.generate') as generate, \
                patch('motion_clip_review.seal_or_verify', return_value='e' * 64) as seal, \
                patch('motion_clip_review.fingerprint', side_effect=lambda p, root: dict(path=p.name)):
            out = intake.directory('proof')

            def build(run, key, fit, *, normalized):
                self.assertEqual(normalized, inputs[key])
                (out / key).mkdir()
                (out / key / 'motion.json').write_bytes(normalized)

            generate.side_effect = build
            args = ('proof', 'intake', 'd' * 64, assets)
            retarget(*args)
            self.assertEqual(generate.call_count, 2)
            generate.reset_mock()
            seal.reset_mock()
            path = out / 'batch.json'
            raw = path.read_bytes()
            digest = sha256(raw).hexdigest()
            retarget(*args, expected_hash=digest)
            self.assertEqual([c.args for c in seal.call_args_list], [(out / key, 'e' * 64) for key in inputs])
            with self.assertRaisesRegex(ValueError, 'fresh'):
                retarget(*args)
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                retarget(*args, expected_hash='0' * 64)
            for change in ('grant', 'missing', 'swapped', 'foreign', 'null', 'preview'):
                report = intake.json_record(raw)
                if change == 'grant':
                    report['movement_approved'] = True
                elif change == 'missing':
                    report['results'].pop()
                elif change == 'swapped':
                    report['results'].reverse()
                elif change == 'foreign':
                    report['results'][0]['variation_id'] = 'air-squat'
                elif change == 'null':
                    report['results'][0]['archive_sha256'] = None
                else:
                    report['results'][0]['preview']['path'] = '../other.mp4'
                altered = intake.encoded(report) + b'\n'
                path.write_bytes(altered)
                with self.subTest(change=change), self.assertRaises(ValueError):
                    retarget(*args, expected_hash=sha256(altered).hexdigest())
                self.assertEqual(path.read_bytes(), altered)
            generate.assert_not_called()

    def test_rotation_control_cannot_override_a_native_failure(self):
        plan = dict(samples=[dict(time=.5, surface='source-quarter-1-surface.f32',
                                  vertices=7399, joints={'pelvis': [0., 0., 0.]})])
        job = dict(original=dict(file='original.glb', sha256='a'*64),
                   rotation_control=dict(file='rotation-control.glb', sha256='b'*64),
                   plan_sha256=sha256(intake.encoded(plan) + b'\n').hexdigest())
        report = copy.deepcopy(job)
        for label, error in [('original', 1e-5), ('rotation_control', 1e-6)]:
            sample = dict(plan['samples'][0], joints=1, skin_m=error, joint_m=0.,
                          worst_joint='pelvis', passed=error < 1e-5)
            report[label].update(samples=[sample], tolerance_m=1e-5,
                                 status='PASS' if sample['passed'] else 'FAIL')
        verify_native(job, report, plan)
        for change in (lambda r: r.update(original=r['rotation_control']),
                       lambda r: r['original'].update(status='PASS'),
                       lambda r: r['original'].update(tolerance_m=1e-3),
                       lambda r: r['original']['samples'][0].update(passed=True),
                       lambda r: r['rotation_control']['samples'][0].update(time=1.),
                       lambda r: r['rotation_control']['samples'][0].update(skin_m=False),
                       lambda r: r['rotation_control']['samples'].clear()):
            fake = copy.deepcopy(report)
            change(fake)
            with self.assertRaises(ValueError):
                verify_native(job, fake, plan)

    def test_native_distances_are_bound_to_the_evaluated_skin_and_named_heads(self):
        # An exact match to the prediction can coexist with a failed original.
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            def store(name, xyz):
                raw = xyz.astype('<f4').tobytes()
                (folder / name).write_bytes(raw)
                return dict(path=name, sha256=sha256(raw).hexdigest())

            target = np.array([[0., 0., 0.], [1., 0., 0.], [.5, 0., 0.]])
            shifted = target[[1, 0, 2]].copy()  # reordered vertices
            difference = 2. ** -12
            shifted[:, 1] += difference
            skin = store('source-quarter-1-surface.f32', target[:2])
            sample = dict(time=.5, surface=skin['path'], vertices=2)
            plan = dict(samples=[dict(sample, sha256=skin['sha256'], joints={'pelvis': target[2].tolist()})])
            job = dict(schema=NATIVE_SCHEMA, component_prediction=store(PREDICTION, shifted),
                       original=dict(file='original.glb', sha256='a'*64),
                       rotation_control=dict(file='rotation-control.glb', sha256='b'*64),
                       plan_sha256=sha256(intake.encoded(plan) + b'\n').hexdigest())
            report = copy.deepcopy(job)
            for label, error, positions in [('original', difference, shifted), ('rotation_control', 0., target)]:
                row = dict(sample, joints=1, skin_m=error, joint_m=error, worst_joint='pelvis', passed=not error)
                name = report[label]['file'].replace('.glb', '-evaluated.f32')
                report[label].update(samples=[row], tolerance_m=1e-5, blender='fixture',
                                     status='FAIL' if error else 'PASS', evaluated=store(name, positions))
            report['original']['samples'][0]['component_residual'] = dict(skin_m=0., joint_m=0.)
            verify_native(job, report, plan, folder)
            forged = copy.deepcopy(report)
            forged['original'].update(status='PASS')
            forged['original']['samples'][0].update(skin_m=0., joint_m=0., passed=True,
                                                     component_residual=dict(skin_m=difference, joint_m=difference))
            with self.assertRaisesRegex(ValueError, 'evaluated native pose'):
                verify_native(job, forged, plan, folder)
            for change in (lambda r: r.update(validated_export=True),
                           lambda r: r['original']['samples'][0].update(movement_approved=True),
                           lambda r: r['component_prediction'].update(sha256='d'*64),
                           lambda r: r['original'].update(evaluated=r['rotation_control']['evaluated']),
                           lambda r: r['original']['samples'][0].pop('component_residual'),
                           lambda r: r['original']['samples'][0]['component_residual'].update(skin_m=False),
                           lambda r: r['original']['samples'][0]['component_residual'].update(joint_m=.004),
                           lambda r: r['rotation_control']['samples'][0].update(component_residual={})):
                fake = copy.deepcopy(report)
                change(fake)
                with self.assertRaises(ValueError):
                    verify_native(job, fake, plan, folder)
            store('original-evaluated.f32', target)
            with self.assertRaisesRegex(ValueError, 'pose bytes'):
                verify_native(job, report, plan, folder)

    def test_stationary_minimum_must_remain_supported_even_when_slip_passes(self):
        policy = 'palm-toe-support'
        areas = {name: np.array([2*i, 2*i+1]) for i, name in enumerate(intake.CONTACTS[policy])}
        base = np.zeros((17, 8, 3))
        def audit(x):
            return phase_audit(policy, {k: x[:, ids, 1].min(axis=1).tolist() for k, ids in areas.items()}, 17)
        self.assertTrue(audit(base)['passed'])
        for name, ids in areas.items():
            for gap in (.04, -.004):
                xyz = base.copy()
                xyz[5, ids if gap > 0 else ids[:1], 1] = gap
                self.assertTrue(check_slip(patch_slip(areas, xyz, 3072), areas, 2, 192))
                evidence = audit(xyz)
                self.assertFalse(evidence['passed'])
                self.assertEqual(evidence['supported_ticks'], [[0, 4], [6, 16]])
                field = 'clear_ticks' if gap > 0 else 'penetration_ticks'
                self.assertEqual(evidence['patches'][name][field], [[5, 5]])

    def test_landing_distinguishes_split_contact_penetration_and_time_shift(self):
        policy = 'stance-flight'
        reference = {k: [0., .03, .02, 0., .05, 0.] for k in intake.CONTACTS[policy]}
        correct = phase_audit(policy, reference, 6, reference)
        self.assertTrue(correct['passed'])
        for scale in (float('nan'), float('inf'), True, 0, -1.):
            with self.assertRaises(ValueError):
                phase_audit(policy, reference, 6, reference, scale)
        self.assertEqual(correct['airborne_ticks'], [[1, 2], [4, 4]])
        bad = copy.deepcopy(reference)
        bad['sole.L'][3] = .02
        split = phase_audit(policy, bad, 6, reference)
        self.assertFalse(split['passed'])
        self.assertEqual(split['split_ticks'], [[3, 3]])
        bad['sole.L'][3] = -.01
        self.assertFalse(phase_audit(policy, bad, 6, reference)['passed'])
        shifted = {k: [0., .03, 0., .02, .05, 0.] for k in reference}
        wrong = phase_audit(policy, shifted, 6, reference)
        self.assertTrue(wrong['sequence_pass'])
        self.assertFalse(wrong['passed'])
        self.assertEqual(wrong['phase_mismatch_ticks'], [[2, 3]])
        bad['sole.L'][3] = float('nan')
        for change in (bad, {}, dict.fromkeys(reference, [0.]*5)):
            with self.assertRaises(ValueError):
                phase_audit(policy, change, 6)

    def test_dense_slip_cannot_skip_stationary_ticks(self):
        policy = 'palm-toe-support'
        areas = {name: np.array([i]) for i, name in enumerate(intake.CONTACTS[policy])}
        gaps = {name: [0.]*17 for name in areas}
        trace = patch_slip(areas, np.zeros((17, 4, 3)), 3072)
        trace.update(gaps_m=gaps, phases=phase_audit(policy, gaps, 17), passed=True)
        rows = [dict(time_s=i/384, gaps_m=dict.fromkeys(areas, 0.), flight=False) for i in range(3)]
        self.assertTrue(check_dense(trace, policy, rows, []))
        trace['patches']['palm.L'].update(in_band_samples=1, entered_at=16, peaked_at=16)
        with self.assertRaisesRegex(ValueError, 'coverage disagree'):
            check_dense(trace, policy, rows, [])

    def test_footprint_requires_an_area_and_no_unprescribed_body_contact(self):
        profile = 'palm-toe-support'
        tri = np.array([[0, 1, 2]])
        x = np.array([[0., 0., 0.], [.01, 0., 0.], [0., 0., .01]])
        def assess():
            floor = dict(other_vertex=5, other_min_m=.02, metacarpal_min_m={},
                         footprints={k: footprint(x, tri) for k in intake.CONTACTS[profile]})
            return dict(time_s=.1, floor=floor)
        row = assess()
        self.assertTrue(floor_summary([row], profile)['passed'])
        row['floor']['other_min_m'] = .001
        self.assertFalse(floor_summary([row], profile)['passed'])
        x[2, 1] = .00101
        self.assertFalse(floor_summary([assess()], profile)['passed'])
        x[2] = x[1]
        self.assertFalse(floor_summary([assess()], profile)['passed'])

    def test_capture_zip_requires_exact_stills_and_recording_inputs(self):
        with TemporaryDirectory() as scratch:
            folder = Path(scratch)
            (folder / 'capture/frames').mkdir(parents=True)
            (folder / 'capture/frames/0000.png').write_bytes(b'frame')
            shot = 'capture/left-start-960.png'
            (folder / shot).write_bytes(b'left')
            shots = {shot: dict(sha256=sha256(b'left').hexdigest())}
            frames = [sha256(b'frame').hexdigest()]
            record = capture_archive(folder, shots, frames, True)
            self.assertEqual(record['members'], 2)
            self.assertEqual(capture_archive(folder, shots, frames, False), record)
            with self.assertRaises(ValueError):
                capture_archive(folder, shots, ['0'*64], False)
            (folder / 'captures.zip').write_bytes(b'substitute')
            with self.assertRaises(ValueError):
                capture_archive(folder, shots, frames, False)

    def test_rolling_contact_rejects_unsupported_phase_or_unilateral_source(self):
        support = dict(flight=False, gaps_m={'sole.L': 0., 'sole.R': 0.}, clearance_m=0.)
        flight = dict(flight=True, gaps_m={'sole.L': .02, 'sole.R': .02}, clearance_m=.02)
        missing = dict(support, gaps_m={'sole.L': .02, 'sole.R': .0001})
        self.assertEqual(intervals([support, flight, support]), ([(0, 0), (2, 2)], [1]))
        for rows in ([support], [flight, support], [support, flight], [support, flight, missing],
                     [support, dict(flight, clearance_m=0.), support], [support, dict(flight, flight=False), support]):
            with self.assertRaises(ValueError):
                intervals(rows)
        # A lifted foot between two supported keys must also be rejected.
        for mid in (missing, dict(support, gaps_m={'sole.L': 0.}), dict(flight, flight=False)):
            with self.assertRaisesRegex(ValueError, 'Unilateral'):
                contact_keys(unittest.mock.Mock(), {}, [dict(support, time_s=t) for t in (0., 1.)],
                             [dict(mid, time_s=.5)], {})

    def test_unreachable_support_and_rolling_anchor_reset(self):
        with self.assertRaisesRegex(ValueError, 'common root'):
            root_shift([np.zeros(2), np.array([3., 0.])], [1., 1.])
        trace = ContactTrace({'sole.L': np.array([0, 1])})
        def step(x, y=0., flight=False):
            return trace.measure(np.array([[0., y, 0.], [x, y+.0002, 0.]]), flight, y)['sole.L']
        self.assertTrue(step(0.)['passed'])
        self.assertTrue(step(.0006)['passed'])
        v = step(.0012)
        self.assertFalse(v['passed'])
        self.assertEqual(v['continuous_witness'], 1)
        self.assertEqual(v['drift_m'], 0.)
        self.assertIsNone(step(.1, .05, True)['continuous_witness'])
        self.assertEqual(step(.2)['continuous_drift_m'], 0.)

    def test_entry_between_grid_samples_can_slip_many_ticks_later(self):
        # Sample 4 enters between full-body observations 0 and 8. The
        # first interval passes but this same vertex slips later in stance.
        areas = {'sole.L': np.array([3, 77]), 'sole.R': np.array([82])}
        frames = [np.array([[0., 0., 0.], [i * .0001, .0005 if i >= 4 else .002, 0.],
                            [i, .002, 0.]]) for i in range(17)]
        trace = patch_slip(areas, frames, 3072)
        self.assertFalse(check_slip(trace, areas, 2, 192))
        self.assertTrue(patch_slip(areas, frames[::8], 384)['patches']['sole.L']['passed'])
        self.assertFalse(trace['patches']['sole.R']['passed'])
        left = trace['patches']['sole.L']
        self.assertAlmostEqual(left['peak_m'], .0012)
        self.assertEqual((left['vertex'], left['entered_at'], left['peaked_at']), (77, 4, 16))
        for bad in (dict(vertex=True), dict(passed=True), dict(entered_at=17), dict(peaked_at=4),
                    dict(peak_m=.001), dict(in_band_samples=1), dict(failed_samples=0)):
            with self.assertRaises(ValueError):
                check_slip(dict(trace, patches={**trace['patches'], 'sole.L': {**left, **bad}}), areas, 2, 192)
        # Once a vertex leaves the band, its new entry gets its own anchor.
        frames[10][1, 1] = .002
        self.assertTrue(patch_slip(areas, frames, 3072)['patches']['sole.L']['passed'])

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
        floor = dict(other_min_m=.02, other_vertex=5, metacarpal_min_m={},
                     footprints={k: dict(triangles=0, projected_m2=0.) for k in surfaces})
        common = dict(ankle_span_m=.2, pelvis=[0., .3, 0.], head=[0., .4, .5], body_min_m=0.,
                      floor=floor, flight=False,
                      sides={s: dict(elbow_flexion_deg=10., wrist_above_head_m=-.3,
                                     shoulder=[0., .4, .3], ankle=[0., .1, -.2]) for s in 'LR'})
        src = [dict(**common, time_s=t, clearance_m=0., gaps_m=dict.fromkeys(surfaces, 0.))
               for t in (0., 1/384)]
        rows = [dict(**common, time_s=t, strain=dict(minimum=.2, maximum=3., passed=False, triangles_below_tenth_area=3),
                     supports={s: dict(expected_floor=True, expected_height_m=0., lowest_m=.04, witness=100,
                                       contact_step_m=0. if t else None, drift_m=0., passed=False) for s in surfaces})
                for t in (0., 1/384)]
        quarter = dict(rows[1], time_s=1/768, after_index=0, next_supports=rows[1]['supports'])
        geo = dict(samples=rows, supports=support_summary(rows, surfaces), minimum_body_y_m=0.,
                   holdouts=[quarter], patch_slip=patch_slip({s: np.array([i]) for i, s in enumerate(surfaces)},
                                                            [np.full((len(surfaces), 3), .04)]*9, 3072),
                   floor_band_m=.001, slip_limit_m=.001, source_range=motion_range(src), target_range=motion_range(rows),
                   source_phases=phases(src), strain_pass=False, loop_pass=False, loop_surface_m=.02, contact_pass=False)
        gaps = {k: [.04] * 9 for k in surfaces}
        geo['patch_slip'].update(gaps_m=gaps, phases=phase_audit(profile['contact'], gaps, 9), passed=False)
        geo.update(floor=floor_summary(rows+[quarter], profile['contact']),
                   target_pattern=pattern_evidence(rows, profile['contact']))
        source = dict(samples=src, holdouts=[dict(src[1], time_s=1/768)],
                      evidence=dict(patch_slip=dict(gaps_m={k: [0.]*9 for k in surfaces})))
        check_contacts(geo, source, profile, 1.)
        for change in (lambda g: g.update(contact_pass=True), lambda g: g.update(strain_pass=True),
                       lambda g: g.update(loop_pass=True), lambda g: g.update(supports=dict.fromkeys(surfaces)),
                       lambda g: g['samples'][0].update(supports=dict.fromkeys(surfaces)),
                       lambda g: g['samples'][0]['supports']['palm.L'].update(passed=True),
                       lambda g: g['samples'][1]['supports']['toe.R'].update(drift_m=None),
                       lambda g: g['samples'][0]['supports']['toe.L'].update(lowest_m=float('nan')),
                       lambda g: g['patch_slip'].update(samples=8),
                       lambda g: g['patch_slip']['phases'].update(passed=True),
                       lambda g: g['patch_slip']['gaps_m']['palm.L'].__setitem__(2, 0.),
                       lambda g: g['floor'].update(passed=True),
                       lambda g: g['target_pattern'].update(pattern_observed=True),
                       lambda g: g['patch_slip']['patches'].pop('toe.R'),
                       lambda g: g['holdouts'].clear(),
                       lambda g: g['holdouts'][0].update(time_s=0.),
                       lambda g: g['holdouts'][0].update(next_supports={})):
            corrupted = copy.deepcopy(geo)
            change(corrupted)
            with self.assertRaises(ValueError):
                check_contacts(corrupted, source, profile, 1.)
