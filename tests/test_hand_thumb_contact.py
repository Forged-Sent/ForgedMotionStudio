from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_thumb_contact import FixedShaftThumb, retained_faces, solid_entry_faces, thumb_axes


class ThumbContactTests(unittest.TestCase):
    def test_matching_face_counts_cannot_replace_earlier_contact(self):
        self.assertEqual(retained_faces({'palm': [2, 3], 'little': [7]}, {
            'palm': {'patch_faces': [2, 4]}, 'little': {'patch_faces': [7, 8]},
        }), {'palm': [3], 'little': []})

    def test_convex_entry_checks_triangle_interiors_and_distinguishes_touch(self):
        normal = np.concatenate((np.eye(3), -np.eye(3)))
        part = dict(normals=normal, offsets=np.ones(6), triangles=np.array([
            [[-1., -1., -1.], [-1., -1., 1.], [1., 1., 1.]],
        ]))
        through = np.array([[-2., 0., 0.], [2., 0., 0.], [0., 2., 0.]])
        touch = through + [0., 0., 1.]
        far = through + [0., 0., 2.]
        self.assertTrue((np.abs(through).max(axis=1) > 1.).all())
        self.assertEqual(solid_entry_faces(np.vstack([through, touch, far]), np.arange(9).reshape(3, 3), part), [0])

    def test_thumb_rotation_axes_follow_reflected_anatomy(self):
        reflection = np.diag([-1., 1., 1.])
        names = ('cmc', 'mcp', 'ip')
        pivots = dict(zip(names, (np.zeros(3), np.array([.02, .01, .04]), np.array([.028, .016, .062]))))

        def example(transform):
            axial = np.linalg.det(transform) * transform
            return SimpleNamespace(chains={'thumb': names}, pivot=lambda name: transform @ pivots[name],
                                   frame={'normal': transform[:, 1], 'up': transform[:, 2]},
                                   joints={name: {'wrist_from_joint': np.eye(4)} for name in names},
                                   fingers={'thumb': {'dofs': [[{'axis': axial[:, 0]}]] * 3}})

        source, flex = thumb_axes(example(np.eye(3)))
        mirrored, mirrored_flex = thumb_axes(example(reflection))
        np.testing.assert_allclose(mirrored, -reflection @ source, rtol=0, atol=1e-14)
        for axis, other in zip(flex, mirrored_flex, strict=True):
            np.testing.assert_allclose(other, -reflection @ axis, rtol=0, atol=1e-14)

    def test_exporting_fitted_rotations_does_not_mutate_the_seed(self):
        fit = FixedShaftThumb.__new__(FixedShaftThumb)
        fit.names = ('cmc', 'mcp', 'ip')
        fit.initial = [Rotation.identity()] * 3
        fit.axes = np.eye(3)
        fit.flexion = [np.array([1., 0., 0.])] * 2
        document = {'nodes': [{'name': name} for name in fit.names]}
        fit.seed = SimpleNamespace(gltf=document, by_name=dict(zip(fit.names, range(3))), blob=b'seed')
        before = deepcopy(document)
        updated, binary = fit.export([0., 15., 10., 5., 8.], None)
        self.assertEqual(document, before)
        self.assertEqual(binary, b'seed')
        self.assertTrue(all('rotation' in node for node in updated['nodes']))


if __name__ == '__main__':
    unittest.main()
