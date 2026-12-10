from copy import deepcopy
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_carry_loaded import retime
from carry_loaded_geometry import retained_patch
from carry_review import grip_transport_checks
from hand_lab_export import add
from hand_mounted_grip import apply_shapes
from heatsy_gltf import accessor


class LoadedCarryTests(unittest.TestCase):
    def test_retime_reuses_pose_accessors_and_original_buffer(self):
        document = dict(bufferViews=[], accessors=[], buffers=[dict(byteLength=0)])
        binary = bytearray()
        time = add(document, binary, [0., .8, 1.6], 'SCALAR')
        poses = add(document, binary, [[0., 0., 0.], [0., 0., .56], [0., 0., 1.12]], 'VEC3')
        document['animations'] = [dict(samplers=[dict(input=time, output=poses)])]
        original_bytes = bytes(binary)
        original_poses = accessor(document, binary, poses).copy()
        retime(document, binary, [0., 1., 2.])
        sampler, = document['animations'][0]['samplers']
        np.testing.assert_array_equal(accessor(document, binary, sampler['input']).ravel(), [0., 1., 2.])
        np.testing.assert_array_equal(accessor(document, binary, sampler['output']), original_poses)
        self.assertTrue(binary.startswith(original_bytes))

    def test_patch_is_lost_for_gap_direction_or_head_overlap(self):
        shaft = np.array([[-.01, -.01], [.01, -.01], [.01, .01], [-.01, .01]])
        points = np.array([[-.01, .012, -.005], [.01, .012, -.005], [-.01, .012, .005]])
        faces = np.array([[0, 1, 2]])
        kept, gap = retained_patch(points, faces, shaft, .07, .003)
        self.assertTrue(kept[0])
        self.assertAlmostEqual(gap, .002)
        for moving, order in ((points + [0, .002, 0], faces),
                              (points, faces[:, ::-1]), (points + [.08, 0, 0], faces)):
            self.assertFalse(retained_patch(moving, order, shaft, .07, .003)[0][0])

    def test_reports_keep_partial_contact_separate_from_complete_grip(self):
        patches = dict(palm=[1, 2, 3], thumb=[4, 5, 6], little=[7, 8, 9])
        provenance = dict(schema='fms-neutral-grip-transport/1', sides={
            side: dict(hand=side, wrist='wrist.' + side, source_patch_faces=patches)
            for side in ('L', 'R')
        })
        geometry = dict(grip_transport=dict(samples=201, body_and_wrist_matrices_identical=True,
                                           skin_outside_thumb_identical=True, sides={
            'L': dict(faces=patches, passed=True), 'R': dict(faces=patches, passed=False)
        }))
        report = dict(samples=201, contact_pass=False)
        checks = grip_transport_checks(geometry, provenance, report)
        self.assertTrue(checks[0].endswith('PASS'))
        self.assertTrue(checks[1].endswith('BLOCKED'))
        with self.assertRaises(ValueError):
            grip_transport_checks(geometry, provenance, {**report, 'contact_pass': True})
        mismatched = deepcopy(provenance)
        mismatched['sides']['L']['wrist'] = 'metacarpal1.L'
        with self.assertRaises(ValueError):
            grip_transport_checks(geometry, mismatched, report)

    def test_ring_profile_reports_unreached_pads(self):
        patches = dict(palm=[1, 2, 3], thumb=[4, 5, 6], little=[7, 8, 9], ring=[10, 11, 12])
        sides = ('L', 'R')
        source = dict(schema='fms-neutral-grip-transport/2', sides={
            side: dict(hand=side, wrist='wrist.' + side, source_patch_faces=patches) for side in sides
        })
        geometry = dict(grip_transport=dict(samples=201, body_and_wrist_matrices_identical=True,
            skin_outside_grip_identical=True, sides={
                side: dict(faces=patches, passed=True, unreached=['index', 'middle']) for side in sides
            }))
        report = dict(samples=201, contact_pass=False)
        self.assertEqual(grip_transport_checks(geometry, source, report)[-1], 'Pads missing both shafts · index, middle')
        with self.assertRaises(ValueError):
            grip_transport_checks(geometry, source, {**report, 'contact_pass': True})

    def test_fixed_shape_stores_sparse_overrides_and_preserves_other_rows(self):
        document = dict(bufferViews=[], accessors=[], buffers=[dict(byteLength=0)],
                        nodes=[dict(mesh=0, skin=0)])
        binary = bytearray()
        points = np.array([[.1, .2, .3], [2., 3., 4.], [5., 6., 7.]], dtype='<f4')
        normals = np.tile([0., 0., 1.], (3, 1)).astype('<f4')
        skin = dict(attributes=dict(POSITION=points, NORMAL=normals))
        attributes = {key:add(document, binary, value, 'VEC3') for key,value in skin['attributes'].items()}
        document['meshes'] = [dict(primitives=[dict(attributes=attributes)])]
        old = bytes(binary)
        position = np.zeros_like(points)
        position[1] = -points[1]
        normal = np.zeros_like(normals)
        normal[1] = [0., 1., 1.]
        new = apply_shapes(document, binary, skin, [dict(POSITION=position, NORMAL=normal)])
        self.assertTrue(binary.startswith(old))
        for key, index in attributes.items():
            self.assertEqual(document['accessors'][index]['sparse']['count'], 1)
            expected = new['attributes'][key]
            np.testing.assert_array_equal(accessor(document, binary, index), expected)
            np.testing.assert_array_equal(expected[[0, 2]], skin['attributes'][key][[0, 2]])
        np.testing.assert_array_equal(new['attributes']['POSITION'][1], [0., 0., 0.])
        self.assertAlmostEqual(float(np.linalg.norm(new['attributes']['NORMAL'][1])), 1., delta=1e-7)
