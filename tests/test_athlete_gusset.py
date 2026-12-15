"""Material and byte-level regression checks for the private inseam study."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
import athlete_gusset as fit
import athlete_gusset_export as export
from athlete_armhole import standing_basis
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load


class GussetTests(unittest.TestCase):
    def test_interior_keeps_neighbours_and_excludes_rim(self):
        bind = np.array([[.01, .843, .025], [.10, .86, 0], [.11, .83, 0],
                         [.10, .78, 0], [.01, .84, .02]])
        faces = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4]])
        ids, tri, gain, chosen = fit.gusset_patch(bind, faces, 4)
        np.testing.assert_array_equal(ids[tri], faces[:2])
        np.testing.assert_array_equal(chosen, [0, 1])
        np.testing.assert_array_equal(gain, [1, 0, 0, 0])
        with self.assertRaisesRegex(ValueError, 'Missing shorts'):
            fit.gusset_patch(bind, faces, 0)

    def test_sparse_derivative_detects_shear_and_ignores_translation(self):
        rest = np.array([[0., 0., 0.], [2., 0., 0.], [0., 1., 0.]])
        faces = np.array([[0, 1, 2]])
        points = rest.copy()
        points[2, 0] = 1.
        grad, axes, scales = fit.material_axes(points, faces, standing_basis(rest, faces))
        # Unit shear has singular values phi and 1/phi, distinct from
        # the three stitch ratios even after rotation out of the XY plane.
        phi = (1+np.sqrt(5.))/2
        np.testing.assert_allclose(scales, [phi, 1/phi])
        np.testing.assert_allclose(grad @ (points+[.5, -2., 3.]), scales[:, None]*axes, atol=1e-12)
        np.testing.assert_allclose(axes @ axes.T, np.eye(2), atol=1e-12)

    def test_long_axis_cannot_spend_the_short_axis_twice(self):
        scale = np.array([3., .15])
        axes = np.eye(3)[:2]
        request = np.array([[-2., 0., 3.], [1., -2., 3.]])
        delta = fit.project_grain(request, axes, scale)
        along = fit.dot(delta, axes)
        self.assertGreaterEqual(np.prod(scale+along)/np.prod(scale), .91-1e-12)
        self.assertTrue(np.all(fit.length(delta-along[:, None]*axes) <= .22*scale+1e-12))

    def test_stretched_patch_recovers_with_a_fixed_boundary(self):
        rest = np.array([[0., 0., 0.], [2., 0., 0.], [2., 2., 0.], [0., 2., 0.]])
        tri = np.array([[0, 1, 2], [2, 3, 0]])
        posed = rest*[2., 1., 1.]
        gain = np.array([0., 1., 1., 0.])
        shift = fit.fit_key(rest, posed, tri, gain, np.full(4, 5.))
        np.testing.assert_array_equal(shift[[0, 3]], 0.)
        self.assertTrue(np.all(shift[[1, 2], 0] < -.1))
        self.assertLess(fit.length(shift).max(), 2.75)
        for bad in (0., np.nan, np.inf):
            with self.assertRaisesRegex(ValueError, 'support'):
                fit.fit_key(rest, posed, tri, gain, np.full(4, bad))
        with patch.object(fit, 'factorized', return_value=lambda x: np.full_like(x, 20.)):
            with self.assertRaisesRegex(ValueError, 'displacement'):
                fit.fit_key(rest, posed, tri, gain, np.full(4, 5.))

    def test_sparse_patch_preserves_holes_and_rejects_new_or_repeated_indices(self):
        doc, blob = dict(accessors=[], bufferViews=[]), bytearray()
        values = np.array([[1., 2., 3.], [0., 0., 0.], [1., 1., 1.]])
        idx = sparse(doc, blob, values)
        prior = bytes(blob)
        for rows in ([1], [2, 2], [3]):
            with self.assertRaisesRegex(ValueError, 'membership'):
                export.update_sparse(doc, blob, idx, np.array(rows), np.ones((len(rows), 3)))
            self.assertEqual(blob, prior)
        export.update_sparse(doc, blob, idx, np.array([2]), np.array([[-1., 3., 5.]]))
        np.testing.assert_array_equal(accessor(doc, blob, idx)[:2], values[:2])
        self.assertEqual(doc['accessors'][idx]['min'], [-1., 0., 0.])
        self.assertEqual(doc['accessors'][idx]['max'], [1., 3., 5.])
        self.assertEqual(len(blob), len(prior))

    def test_refuses_prior_revisions_and_paths(self):
        for name in ('apparel-v16', 'apparel-yoke03', 'apparel-gusset../01', 'apparel-gusset01/tmp'):
            with self.assertRaisesRegex(ValueError, 'numbered'):
                export.build(name)

    @unittest.skipUnless((export.gray.LANE/'apparel-gusset01/apparel.glb').exists(),
                         'Requires local gusset01 and yoke03')
    def test_only_existing_moving_shorts_morph_values_change(self):
        model = export.gray.LANE/'apparel-gusset01/apparel.glb'
        self.assertEqual(export.gray.digest(export.PARENT.read_bytes()), export.MODEL_SHA)
        self.assertEqual(export.gray.digest(model.read_bytes()),
                         '84e19009ed9138b4faf1d8979dc31ba19e3bffa00d4a3f4e0089f9f1f57689b4')
        parent, before = load(export.PARENT)
        current, after = load(model)
        self.assertEqual(len(after), len(before))
        unchanged = bytearray(after)
        normalized = deepcopy(current)
        targets = parent['meshes'][2]['primitives'][0]['targets']
        for target in targets[1:]:
            for kind in ('POSITION', 'NORMAL'):
                index = target[kind]
                original = parent['accessors'][index]
                actual = normalized['accessors'][index]
                values = accessor(current, after, index)
                for bound, fn in (('min', np.min), ('max', np.max)):
                    self.assertEqual(actual[bound], fn(values, axis=0).tolist())
                    actual[bound] = original[bound]
                view = parent['bufferViews'][original['sparse']['values']['bufferView']]
                lo = view['byteOffset']
                hi = lo+view['byteLength']
                self.assertNotEqual(before[lo:hi], after[lo:hi])
                unchanged[lo:hi] = before[lo:hi]
        self.assertEqual(normalized, parent)
        self.assertTrue(unchanged == before, 'Unexpected change outside shorts morph values')
