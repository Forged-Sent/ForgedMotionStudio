"""Surface calibration controls. No fit can qualify a motion or a new exercise."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices
from motion_clip_build import build_folder
from motion_clip_holdout import source
from motion_clip_rig import bind_body
from motion_clip_strain import doubled_areas, norm, split_edge
from motion_clip_surface import (INTERVALS, PARENTS, checked_surface, jacobian, least_stretch,
                                 objective, penalty, regions, surface_skin, tangent_map)
from motion_clips import BASIC, PROFILES, directory, encoded, pinned_glb


class SurfaceTests(unittest.TestCase):
    def test_fresh_control_uses_the_other_pack_and_is_excluded_from_calibration(self):
        data, dense, receipt, clip, _ = source('jog')
        self.assertEqual((receipt['index'], receipt['clip'], receipt['asset']), (30, 'Jog', 'motion/cc0/jog'))
        self.assertEqual(data['source_sha256'], BASIC.sha256)
        self.assertEqual(sha256(encoded(data) + b'\n').hexdigest(),
                         '7ff591c4bfdcb5ce1f4e99a9297400830c14f837ea080692dd1289ff41e209b0')
        self.assertEqual(data['frames'], dense['frames'][::8])
        self.assertAlmostEqual(clip.duration, 28/24, places=6)
        self.assertEqual(receipt['generation_state'], 'research-only')
        self.assertFalse(receipt['public_ready'] or receipt['movement_approved'])
        self.assertNotIn('jog-control', INTERVALS)
        self.assertNotIn('jog-control', PROFILES)
        with self.assertRaises(ValueError):
            source('jumping-jack')

    def test_orthonormal_material_frame_and_shear_vs_svd(self):
        rng = np.random.default_rng(372)
        rest = rng.normal(size=(24, 3))
        faces = np.arange(24).reshape(-1, 3)
        basis = tangent_map(rest, faces)
        np.testing.assert_allclose(least_stretch(basis @ rest[faces])[0], 1.)
        posed = rest @ np.diag([2., .04, .85]) + 2.
        tangents = basis @ posed[faces]
        sv = np.linalg.svd(tangents, compute_uv=False)
        small, gradient = least_stretch(tangents)
        np.testing.assert_allclose(small, sv[:, 1])
        np.testing.assert_allclose(small * sv[:, 0], doubled_areas(posed, faces) / doubled_areas(rest, faces))
        change = rng.normal(size=tangents.shape) * 1e-6
        numeric = (least_stretch(tangents + change)[0] - least_stretch(tangents - change)[0]) / 2
        np.testing.assert_allclose((gradient * change).sum(axis=(1, 2)), numeric, atol=1e-12)
        with self.assertRaisesRegex(ValueError, 'Degenerate'):
            tangent_map(rest, np.array([[0, 0, 1]]))

    def test_sparse_field_penalty_and_normalized_derivative(self):
        rng = np.random.default_rng(7301)
        field = rng.normal(size=(2, 3, 4, 3))
        edges = np.array([[0, 1], [2, 1]])
        lengths = np.array([.6, .8])
        initial = np.full((3, 4), .25)
        scale = 1 + rng.random(initial.shape)
        delta = rng.normal(size=initial.shape)
        xyz = np.einsum('tnkj,nk->tnj', field, delta)
        u, v = edges.T
        cost = penalty(field, edges, lengths, 3.)
        expected = ((norm(xyz[:, u] - xyz[:, v]) / lengths)**2).sum() + 3 * (xyz**2).sum()
        self.assertAlmostEqual(delta.ravel() @ cost @ delta.ravel(), expected)
        c = jacobian(np.arange(2), edges, (np.array([-1., 1.]) / lengths[:, None])[:, None], field)
        np.testing.assert_allclose((c @ delta.ravel()).reshape(2, 3),
                                   (xyz[np.arange(2), v] - xyz[np.arange(2), u]) / lengths[:, None])
        face = np.array([[0, 1, 2]])
        m = jacobian(np.array([1]), face, np.array([[[-1., 1., 0.], [-1., 0., 1.]]]), field)
        loss, decode = objective(initial, scale, cost, (np.array([[.11, 0., .15], [0., 3., 0.]]), c),
                                 (np.array([[[1., .5, 0.], [.13, .1, .03]]]), m),
                                 np.ones(2), .8, 2.8, 3.)
        x = ((initial + .001 * delta) * scale).ravel()
        np.testing.assert_allclose(decode(x)[0].sum(axis=1), 1.)
        grad = loss(x)[1]
        for i, step in enumerate(np.eye(len(x)) * 1e-6):
            self.assertAlmostEqual(grad[i], (loss(x + step)[0] - loss(x - step)[0]) / 2e-6, delta=2e-7)

    def test_restricted_welded_regions(self):
        skin = body(*bind_body())
        weld, patches = regions(skin)
        self.assertTrue(patches['hip'][[39297, 70174]].all())
        self.assertTrue(patches['shoulder'][skin['tri'][[10446, 82456]]].all())
        self.assertFalse((patches['hip'] & patches['shoulder']).any())
        active = patches['hip'] | patches['shoulder']
        np.testing.assert_array_equal(active[weld], active)
        self.assertFalse(active[[30159, 54663, 16053, 29115]].any())
        names = np.array(skin['names'])
        distal = np.array([n.startswith(('foot', 'toe', 'wrist', 'finger', 'metacarpal',
                                         'lowerarm', 'lowerleg')) for n in names])
        self.assertFalse(distal[skin['attributes']['JOINTS_0'][active]].any())

    def test_no_unpinned_overlay_or_missing_parent(self):
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / 'surface-fit.json'
            path.write_bytes(b'{"public_ready":true}')
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                checked_surface(path)
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                surface_skin({}, {})
            with self.assertRaisesRegex(ValueError, 'shoulder fit'):
                build_folder(path.parent / 'push-up', surface_path=path)

    @unittest.skipUnless((directory('c2-surface-02') / 'surface-fit.json').exists() and
                         all((directory('c1-20261215') / k / 'diagnostic.glb').exists() for k in PARENTS),
                         'Requires the pinned local shoulder controls and surface fit')
    def test_real_cross_clip_hip_driver_and_replay(self):
        record = checked_surface(directory('c2-surface-02') / 'surface-fit.json')
        pair = [39297, 70174]
        for key, time, peak in [('jumping-jack', 11/12, 4.53525335), ('push-up', .75, 2.42042958)]:
            g, b, _ = pinned_glb(directory('c1-20261215') / key / 'diagnostic.glb', PARENTS[key])
            clip = Clip(g, b)
            parent = body(g, b)
            corrected = surface_skin(parent, record)
            world = clip.world(time)
            op = np.stack([world[j] for j in parent['joints']]) @ parent['ibm']
            length = norm(np.diff(parent['attributes']['POSITION'][pair].astype(float), axis=0))[0]
            edge, control, terms = split_edge(clip, parent, op[None], pair)
            self.assertAlmostEqual(float(norm(edge)[0] / length), peak, places=5)
            self.assertAlmostEqual(terms['upperleg01.L'][0], .12164969835, places=9)
            self.assertLess(abs(norm(control)[0] / length - 1.), .01)
            new = posed_vertices(corrected, world)
            self.assertLess(norm(new[pair[1]] - new[pair[0]]) / length, 2.)
            untouched = np.ones(len(new), dtype=bool)
            untouched[record['vertices']] = False
            np.testing.assert_array_equal(new[untouched], posed_vertices(parent, world)[untouched])
            with self.assertRaisesRegex(ValueError, 'parent skin'):
                surface_skin(corrected, record)
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                surface_skin(parent, dict(record, public_ready=True))
