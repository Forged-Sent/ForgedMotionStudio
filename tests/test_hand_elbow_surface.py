"""Check entering pairs, conservative sweep bounds and the frozen MPFB reference."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from hand_elbow_diagnostics import crossing_flags
from hand_elbow_surface import PRIOR, WEIGHT_LIMIT, SurfaceField, as_set, box_extent, candidate_pairs, paired_gaps
from hand_elbow_surface_capacity import certified_piercing
from hand_elbow_surface_trial import hits


class NeighborhoodTests(unittest.TestCase):
    def test_separated_face_enters_and_weld_neighbor_is_excluded(self):
        pts = np.array([[0.,-.01,-.01],[0,.01,-.01],[0,0,.01],
                        [.001,0,0],[.003,.002,0],[.003,0,.003]])
        tri = np.arange(6).reshape(2,3)
        bound = np.zeros_like(pts)
        bound[3:,0] = .0021
        mobile = np.array([[False]*3,[True]*3])
        pairs = candidate_pairs(pts,tri,np.arange(6),bound,bound,mobile,np.array([False,False]))
        np.testing.assert_array_equal(pairs,[[0,1]])
        raw,deep = crossing_flags(pts,tri,pairs)
        self.assertFalse(raw.any())
        self.assertAlmostEqual(paired_gaps(pts,tri,pairs,raw)[0],.001)
        pts[3:,0] -= .002
        self.assertEqual(as_set(hits(pts,tri,pairs)[1]),{(0,1)})
        welded = np.array([0,1,2,0,4,5])
        self.assertEqual(len(candidate_pairs(pts,tri,welded,bound,bound,mobile,np.zeros(2,bool))),0)

    def test_plane_straddle_does_not_count_near_miss_or_touch(self):
        tri = np.array([[0.,0,0],[0,1,0],[0,0,1],[-.002,.2,.2],[.002,.3,.3]])
        self.assertTrue(certified_piercing(tri,tri))
        shifted = tri.copy()
        shifted[3,0] = .001
        self.assertFalse(certified_piercing(tri,shifted))


@unittest.skipUnless((PRIOR/'combined.glb').is_file(),'Reviewed combined hold unavailable')
class FrozenSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = SurfaceField()

    def test_historical_pair_identity_and_supplemental_coverage(self):
        s = self.s
        all_pairs = as_set(s.pairs[s.margin])
        self.assertEqual(len(s.main),56)
        self.assertEqual(len(s.extra),50)
        self.assertEqual(s.main|s.extra,all_pairs)
        self.assertEqual(sum(s.torso_face[list(pair)].any() for pair in s.main),19)
        self.assertEqual(sum(s.torso_face[list(pair)].any() for pair in s.extra),50)
        self.assertEqual(sum(s.proper),116)

    def test_swivel_and_weight_bounds_hold_in_both_frames(self):
        from scipy.spatial.transform import Rotation
        s = self.s
        f = s.field
        delta = np.clip(np.where(np.arange(len(f.ids))%2,WEIGHT_LIMIT,-WEIGHT_LIMIT),-f.initial,1.-f.initial)
        bound = box_extent(s.vector,s.axis,s.radius)
        co_bound = box_extent(s.p-s.origin-s.vector,s.axis,s.radius)
        for angle in (-12.,4.75,12.):
            p = s.points(angle,delta)
            self.assertTrue((abs(p-s.p)<=bound).all())
            co = Rotation.from_rotvec(np.deg2rad(-angle)*s.axis).apply(p-s.origin)+s.origin
            self.assertTrue((abs(co-s.p)<=co_bound).all())
        with self.assertRaises(ValueError):
            s.points(12.1)
