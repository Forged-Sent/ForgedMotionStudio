"""The moving hand study must remain ineligible even if both geometric grips pass."""

from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import carry_grip_audit as audit
import carry_grip_stride as stride
from hand_capabilities_validate import sha
from heatsy_gltf import save


def clock_fixture(short=False):
    end = float(np.float32(1.6)) if short else 1.6
    times = np.linspace(0., end, 101, dtype='<f4')
    names = ['root', 'spine05', 'foot.L', 'foot.R', 'upperleg01.L', 'upperleg01.R',
             'lowerleg01.L', 'lowerleg01.R']
    tracks = {i: dict(rotation=(times, None)) for i in range(len(names))}
    tracks[0]['translation'] = (times, None)
    return SimpleNamespace(nodes=[dict(name=n) for n in names], by_name={'root': 0}, tracks=tracks)


def readings():
    passing = dict(passed=True, minimum=.5, maximum=2., below_half=0, over2=0, triangles_below_tenth_area=0)
    clear = dict(vertex_penetration_m=0., crossings=dict(proper_triangle_crossing_pairs=0),
                 entering_face_count=0, entering_face_ids=[], shaft_or_head_surface_gap_m=.0004)
    row = dict(passed=True, incident=dict(proper=[]), mount_error=0., neutral_deg=0., inward=.93,
               hand_drift_m=0., leg_clearance_m=.045, deformation={k: passing.copy() for k in audit.DEFORMATION_REGIONS},
               equipment={k: deepcopy(clear) for k in audit.PARTS},
               checks=dict.fromkeys(('all_required_patches', 'equipment_clear', 'deformation', 'hand_crossings',
                                     'arm_crossings', 'retained_seed_contacts', 'thumb_patch', 'solid_clear',
                                     'incident_body_clear'), True))
    row['after'] = {pad: dict(passed=True, faces=[1, 2, 3], gap_m=.0001, worst_gap_m=band, worst_dot=-.5)
                    for pad, band in audit.CONTACT_BANDS.items()}
    row['before'] = deepcopy(row['after'])
    for name in ('lost', 'lost_analytic'):
        row[name] = {p: [] for p in audit.CONTACT_BANDS}
    return row


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.row = readings()
        self.reference = {name: dict(patch_faces=[1, 2, 3]) for name in audit.CONTACT_BANDS}

    def test_both_packed_clocks_are_distinct_and_checked_per_channel(self):
        a, b = clock_fixture(), clock_fixture(True)
        stride.check_tracks(a, 'standard')
        stride.check_tracks(b, 'short')
        grid, extra = stride.clocks(a)
        self.assertEqual(len(grid), 201)
        self.assertEqual(len(extra), 33)
        self.assertEqual(len(set(np.r_[grid, extra])), 234)
        self.assertEqual(int(np.sum(grid[::2] != stride.clocks(b)[0][::2])), 17)
        a.tracks[5] = b.tracks[5]
        with self.assertRaisesRegex(ValueError, 'clock'):
            stride.check_tracks(a, 'standard')

    def test_no_wrist_digit_or_morph_animation_override(self):
        for name, key in [('wrist.L', 'rotation'), ('finger2-1.R', 'rotation'),
                          ('Dumbbell.R', 'translation'), ('Mesh', 'weights')]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'animate'):
                clip = clock_fixture()
                clip.nodes.append(dict(name=name))
                clip.tracks[8] = {key: clip.tracks[0]['translation']}
                stride.check_tracks(clip, 'standard')

    def test_study_is_separate_from_recipe_runs(self):
        self.assertEqual(stride.study_folder('carry-grip-unit').name, 'carry-grip-unit')
        for name in ['carry-cycle010-ring', 'carry-grip-../old', 'carry-grip-A', 'carry-grip-', 'carry-grip-a/b']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                stride.study_folder(name)
        self.assertIs(stride.BLOCKS['public_ready'], False)
        self.assertEqual(stride.BLOCKS['engineering'], 'BLOCKED')

    def test_exact_face_identity_and_normal_and_finite_gap(self):
        self.assertTrue(audit.grade_side(self.row, self.reference))
        for key, value in [('faces', [1, 2, 4]), ('faces', [1, 1, 2, 3]), ('worst_dot', -.49999),
                           ('worst_gap_m', .0020001), ('gap_m', float('nan')), ('passed', False)]:
            row = deepcopy(self.row)
            row['after']['index'][key] = value
            self.assertFalse(audit.grade_side(row, self.reference), key)

    def test_both_finite_and_analytic_witnesses_must_survive(self):
        for name in ('lost', 'lost_analytic'):
            row = deepcopy(self.row)
            row[name]['thumb'].append(1)
            self.assertFalse(audit.grade_side(row, self.reference))
        del self.row['after']['little']
        self.assertFalse(audit.grade_side(self.row, self.reference))

    def test_rigid_seat_and_wrist_bounds_are_strict(self):
        for key, value in [('hand_drift_m', 1e-5), ('neutral_deg', .001), ('inward', .8),
                           ('leg_clearance_m', 0.), ('mount_error', 1e-5)]:
            self.assertFalse(audit.grade_side(dict(self.row, **{key: value}), self.reference), key)

    def test_original_pad_retention_is_side_specific(self):
        clip = SimpleNamespace(by_name={'Dumbbell.L': 0, 'Dumbbell.R': 1})
        world = [np.eye(4), np.eye(4)]
        world[1][1, 3] = -.001
        points = np.array([[-.01, .0115, -.005], [.01, .0115, -.005], [-.01, .0115, .005]])
        polygon = np.array([[-.01, -.01], [.01, -.01], [.01, .01], [-.01, .01]])
        grips = {s: dict(shaft_exposed_half_m=.07, source_patch_faces={'ring': [0]}) for s in stride.SIDES}
        result = audit.prior_losses(clip, world, points, np.array([[0, 1, 2]]), polygon, grips)
        self.assertEqual(result, {'L': {'ring': []}, 'R': {'ring': [0]}})

    def test_shape_and_solid_failures_override_stale_success(self):
        for field, name, key, value in [
            ('equipment', 'head-negative', 'entering_face_count', 1),
            ('equipment', 'head-positive', 'shaft_or_head_surface_gap_m', 0.),
            ('equipment', 'shaft', 'vertex_penetration_m', .000002),
            ('deformation', 'hand', 'minimum', .4999),
            ('deformation', 'wrist_boundary', 'maximum', 2.01),
            ('deformation', 'forearm', 'triangles_below_tenth_area', 1),
        ]:
            row = deepcopy(self.row)
            row[field][name][key] = value
            self.assertFalse(audit.grade_side(row, self.reference), key)
        self.row['incident']['proper'].append([12, 13])
        self.assertFalse(audit.grade_side(self.row, self.reference))

    def test_missing_or_reordered_samples_and_relabelled_reports_refused(self):
        reader = SimpleNamespace(clip=clock_fixture(), reference={s: self.reference for s in stride.SIDES})
        times = np.concatenate(stride.clocks(reader.clip))
        report = dict(schema='fms-carry-grip-contacts/1', lane='standard', glb_sha256='a' * 64,
                      reader_sha256=sha(audit.contacts.__file__), finite_and_solid_pass=True,
                      samples=[dict(time_s=t, passed=True, pair_clearance_m=.3, seam_m=0.,
                                    sides=dict(L=self.row, R=self.row)) for t in times], **stride.BLOCKS)

        def check(payload):
            return audit.contact_review(payload, reader, 'standard', 'a' * 64)

        self.assertTrue(check(report)['passed'])
        for key, bad in [('glb_sha256', 'f' * 64), ('public_ready', True), ('approved', True),
                         ('lane', 'short'), ('human_movement', 'APPROVED'), ('samples', report['samples'][:-1]),
                         ('samples', list(reversed(report['samples'])))]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(dict(report, **{key: bad}))
        report['samples'][-1]['sides']['R'] = dict(self.row, mount_error=.1)
        with self.assertRaisesRegex(ValueError, 'verdict'):
            check(report)
        report['finite_and_solid_pass'] = False
        self.assertEqual(check(report)['failed_times_s'], [times[-1]])
        del report['samples'][-1]['sides']['R']
        with self.assertRaisesRegex(ValueError, 'Both'):
            check(report)

    @unittest.skipUnless((stride.ARCHIVE / 'manifest.json').is_file(), 'Requires sealed bilateral MPFB data')
    def test_real_export_rejects_moved_mount_and_altered_payload(self):
        context = stride.source('standard')
        doc, blob, _ = stride.transport(context)
        self.assertEqual(doc['animations'], context.parent.gltf['animations'])
        self.assertTrue(blob.startswith(context.parent.blob))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'study.glb'
            save(path, doc, blob)
            clip, data = stride.reopen(path, context)
            self.assertEqual(len(data['joints']), 163)
            _, original = audit.prior_contacts(context)
            common = data['tri'], context.fx.shaft.polygon, original
            for asset, skin, retained in ((context.parent, context.fx.carry.data, True), (clip, data, False)):
                world = asset.world(.413)
                lost = audit.prior_losses(asset, world, audit.posed_vertices(skin, world), *common)
                for side in stride.SIDES:
                    self.assertEqual(not any(lost[side].values()), retained)
                    self.assertEqual(lost[side]['thumb'], [])
            moved = deepcopy(doc)
            moved['nodes'][clip.by_name['Dumbbell.L']]['translation'][0] += .00002
            save(path, moved, blob)
            with self.assertRaisesRegex(ValueError, 'transport'):
                stride.reopen(path, context)
            blob[-1] ^= 1
            save(path, doc, blob)
            with self.assertRaisesRegex(ValueError, 'transport'):
                stride.reopen(path, context)
