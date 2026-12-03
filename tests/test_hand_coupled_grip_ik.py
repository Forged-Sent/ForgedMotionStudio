"""Regression checks for connected contact and the static corrective readback."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_contact_alignment import static_morphed_body
from hand_coupled_grip_ik import connected_triplets, patch_fit
from hand_reusable_export import sparse


class CoupledGripTests(unittest.TestCase):
    def test_optimizer_triplet_requires_welded_edges(self):
        faces = np.array([[0, 1, 2], [5, 6, 3], [3, 2, 4], [4, 7, 8]])
        weld = np.array([0, 1, 2, 3, 4, 0, 2, 5, 6])
        np.testing.assert_array_equal(connected_triplets(faces, weld), [[0, 1, 2]])
        self.assertEqual(connected_triplets(faces, np.arange(len(weld))).shape, (0, 3))

    def test_optimizer_patch_checks_orientation_and_axial_exposure(self):
        points = np.array([[0, 1.001, 0], [.02, 1.001, 0], [.02, 1.001, .02],
                           [0, 1.001, .02], [0, 1.001, .04]])
        faces = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4]])
        groups = connected_triplets(faces, np.arange(len(points)))
        polygon = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.]])
        loss, margin = patch_fit(points[faces], groups, polygon, .07, .002)
        self.assertAlmostEqual(loss, 0)
        self.assertGreater(margin, 0)
        self.assertLess(patch_fit(points[faces[:, ::-1]], groups, polygon, .07, .002)[1], 0)
        self.assertLess(patch_fit(points[faces] + [.08, 0, 0], groups, polygon, .07, .002)[1], 0)

    def test_static_sparse_morph_precedes_skinning_and_retains_rest(self):
        base = np.array([[0, 1, 2], [3, 4, 5]], dtype=np.float32)
        delta = np.array([[0., .5, 0.], [0., 0., 0.]])
        data = {'attributes': {'POSITION': base}}
        binary = bytearray()
        node = {'mesh': 0, 'skin': 0}
        mesh = {'primitives': [{}]}
        doc = {'nodes': [node], 'meshes': [mesh], 'bufferViews': [], 'accessors': []}
        mesh['primitives'][0]['targets'] = [{'POSITION': sparse(doc, binary, delta)}]
        actual = static_morphed_body(doc, binary, data)
        np.testing.assert_array_equal(actual['attributes']['POSITION'], base)
        mesh['weights'] = [1.]
        actual = static_morphed_body(doc, binary, data)
        np.testing.assert_array_equal(actual['attributes']['POSITION'], base + delta)
        node['weights'] = [.25]
        actual = static_morphed_body(doc, binary, data)
        np.testing.assert_array_equal(actual['attributes']['POSITION'], base + .25 * delta)
        np.testing.assert_array_equal(data['attributes']['POSITION'], [[0, 1, 2], [3, 4, 5]])
        node['weights'] = [float('nan')]
        with self.assertRaisesRegex(ValueError, 'Invalid static morph weights'):
            static_morphed_body(doc, binary, data)

    def test_static_readback_rejects_an_animated_morph(self):
        doc = {'nodes': [{'mesh': 0, 'skin': 0}], 'meshes': [{'primitives': [{'targets': [{}]}]}],
               'animations': [{'channels': [{'target': {'node': 0, 'path': 'weights'}}]}]}
        with self.assertRaisesRegex(ValueError, 'animated morph weights'):
            static_morphed_body(doc, b'', {'attributes': {}})
