"""Regression coverage for the held Walk correction and its limits."""

from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_grip_reference import skin_primitive
from carry_grip_stride import BLOCKS, clocks, study_folder
from carry_leg_audit import Readback, audit, reopen, shape_summary, whole_verdict
import carry_leg_study as legs
from carry_upper import gradient_step, masks, station, target
from carry_upper_study import calibration, derivative, directory
from hand_capabilities_validate import Clip, posed_vertices
from hand_contact_alignment import static_morphed_body
from heatsy_gltf import accessor, save
from motion_clip_flank_audit import compare, incident


class HeldTests(unittest.TestCase):
    def test_held_audit_refuses_reissued_study_before_reading_the_run(self):
        with self.assertRaisesRegex(ValueError, 'Unregistered'):
            reopen('carry-upper-test', 'f' * 64, 'leg-fit', ('leg', 'upper-fit'))

    def test_report_separates_regional_incident_and_full_strain(self):
        regions = {'hip': {'failed': 0}, 'knee': {'failed': 0}, 'ankle': {'failed': 0}}
        result = dict(lower={'after': regions, 'revised_mask': regions}, whole_strain_pass=False)
        rows = [dict(incident={'after': {'edges': 1, 'faces': 0}})]
        self.assertEqual(shape_summary(result, rows), 'lower True upper incident False whole strain False')
        rows[0]['incident']['after']['edges'] = 0
        self.assertEqual(shape_summary(result, rows), 'lower True upper incident True whole strain False')
        self.assertEqual(shape_summary({'lower_shape_pass': False}, rows), 'shape False')

    def test_mean_transport_removes_gradient_and_fixes_boundary(self):
        bind = np.array([[0., 0., 0.], [10., 0., 0.], [20., 0., 0.]])
        domain = (np.arange(3), np.array([False, True, False]), bind, None,
                  np.array([[0, 1], [1, 2]]), np.array([10., 10.]))
        linear = np.tile(np.eye(3), (3, 1, 1))
        shifted = bind + [2., 4., -3.]
        np.testing.assert_array_equal(gradient_step(domain, shifted, linear), np.zeros_like(bind))
        shifted[1, 0] += 9.
        # Two equal edge penalties plus the diagonal tether.
        expected = np.zeros_like(bind)
        expected[1, 0] = -18. / 2.2
        np.testing.assert_allclose(gradient_step(domain, shifted, linear), expected)
        np.testing.assert_allclose(gradient_step(domain, shifted[:, ::-1], linear[:, ::-1]),
                                   expected[:, ::-1])

    def test_no_parent_overwrite_or_arm_reuse(self):
        for name in ('carry-leg-test', 'carry-upper-../test', 'carry-morning-verify'):
            with self.assertRaises(ValueError):
                directory(name)
        with self.assertRaisesRegex(ValueError, 'fresh bilateral'):
            audit('carry-upper-test', '', '', 1, reuse=True, held=('leg', 'upper'))
        with self.assertRaisesRegex(ValueError, 'longer stride'):
            calibration(SimpleNamespace(context=SimpleNamespace(lane='short')))

    def test_whole_mesh_counts_unrelated_failures(self):
        ok = dict(edges=0, faces=0, minimum=.5, maximum=2.)
        record = dict(before=ok, after=ok, new_edges=0, new_faces=0)
        self.assertTrue(whole_verdict([dict(whole=record)])['whole_strain_pass'])
        for field in ('edges', 'faces'):
            changed = dict(record, after=dict(ok, **{field: 1}))
            result = whole_verdict([dict(whole=r) for r in (record, changed)])
            self.assertFalse(result['whole_strain_pass'])
            self.assertEqual(result['whole']['after']['failed'], 1)
        with self.assertRaises(ValueError):
            whole_verdict([])


LEG_FIT = legs.directory('carry-leg-g14b-fit') / 'fit.json'


def leg_source(lane):
    grip = legs.parent(lane)
    fields = legs.read_fit(LEG_FIT, legs.FIT_SHA)['fields']
    g, b, skin = legs.derivative(grip, fields)
    return SimpleNamespace(clip=Clip(g, b), skin=skin, data=static_morphed_body(g, b, skin),
                           context=grip.context, grip=grip, digest='local-test')


@unittest.skipUnless(LEG_FIT.is_file() and all((study_folder('carry-grip-g7b-' + s) / 'study.json').is_file()
                                              for s in ('standard', 'short')), 'Private Walk controls required')
class WalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = leg_source('standard')
        cls.field = calibration(cls.source)['field']

    def test_moving_ancestor_or_foreign_pose_cannot_use_the_field(self):
        source = self.source
        support = masks(source.skin)[3]
        for name, channel in [('clavicle.L', 'rotation'), ('upperarm02.R', 'rotation'), ('root', 'scale')]:
            clip = deepcopy(source.clip)
            clip.tracks.setdefault(clip.by_name[name], {})[channel] = None
            with self.assertRaises(ValueError):
                station(clip, source.skin, support)
        clip = deepcopy(source.clip)
        clip.nodes[clip.by_name['shoulder01.L']]['rotation'] = [0, 0, 0, 1]
        with self.assertRaisesRegex(ValueError, 'Different held pose'):
            target(clip, source.skin, self.field)

    def test_sparse_rows_bounds_normals_and_hands_are_checked(self):
        for key, wrong in [('rows', -1), ('offsets_m', [0., .023, 0.]),
                           ('offsets_m', [0., np.nan, 0.]), ('normals', [9., 0., 0.])]:
            changed = deepcopy(self.field)
            changed[key][0] = wrong
            with self.assertRaises(ValueError):
                target(self.source.clip, self.source.skin, changed)
        clip = deepcopy(self.source.clip)
        skin_primitive(clip.gltf)[1]['weights'][0] = 0.
        with self.assertRaisesRegex(ValueError, 'static hands'):
            target(clip, self.source.skin, self.field)

    def test_both_exports_match_bind_and_clear_whole_skin_at_keys_and_offsets(self):
        reference = None
        whole = incident(np.ones(len(self.source.skin['attributes']['POSITION']), bool))
        for source in (self.source, leg_source('short')):
            doc, blob, skin = derivative(source, self.field)
            self.assertTrue(blob.startswith(source.clip.blob))
            for key in ('nodes', 'skins', 'animations'):
                self.assertEqual(doc[key], source.clip.gltf[key])
            for key, flag in BLOCKS.items():
                self.assertEqual(doc['asset']['extras']['diagnostic'][key], flag)
            _, mesh, primitive = skin_primitive(doc)
            self.assertEqual(mesh['weights'], [1., 1., 1.])
            self.assertEqual(primitive['targets'][:2], skin_primitive(source.clip.gltf)[2]['targets'])
            actual = {k: accessor(doc, blob, i) for k, i in primitive['targets'][2].items()}
            if reference is None:
                reference = actual
            for k in ('POSITION', 'NORMAL'):
                np.testing.assert_array_equal(actual[k], reference[k])
            weld, active, shade, _ = masks(skin)
            self.assertFalse(actual['POSITION'][~active].any())
            self.assertFalse(actual['NORMAL'][~shade].any())
            np.testing.assert_array_equal(actual['POSITION'], actual['POSITION'][weld])
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / 'a.glb'
                save(path, doc, blob)
                clip, data = legs.verify(path, (doc, blob, skin))
                forged = deepcopy(doc)
                skin_primitive(forged)[1]['weights'][2] = 0.
                save(path, forged, blob)
                with self.assertRaises(ValueError):
                    legs.verify(path, (doc, blob, skin))
            grid, offsets = clocks(clip)
            for t in (grid[0], grid[51], grid[-1], *offsets[:2]):
                world = clip.world(t)
                self.assertEqual(world, source.clip.world(t))
                a, b = [posed_vertices(d, world) for d in (source.data, data)]
                np.testing.assert_array_equal(a[~active], b[~active])
                result = compare(a[whole[0]], b[whole[0]], whole)[0]
                self.assertEqual((result['before']['edges'], result['before']['faces']), (176, 2))
                self.assertEqual((result['after']['edges'], result['after']['faces']), (0, 0))

    def test_remeasure_both_hands_and_keep_earlier_face_veto(self):
        doc, blob, skin = derivative(self.source, self.field)
        clip = Clip(doc, blob)
        data = static_morphed_body(doc, blob, skin)
        with self.assertRaisesRegex(ValueError, 'fresh bilateral'):
            Readback(self.source, clip, data, reuse=True)
        row = Readback(self.source, clip, data).sample(clocks(clip)[1][1])
        self.assertTrue(row['registered_pass'])
        for side in 'LR':
            self.assertTrue(row['prior_loss'][side]['palm'])
            self.assertTrue(row['prior_loss'][side]['little'])
        self.assertFalse(any(v['after'] for v in row['changes'].values()))
        self.assertEqual(row['turns']['over60'], 0)
