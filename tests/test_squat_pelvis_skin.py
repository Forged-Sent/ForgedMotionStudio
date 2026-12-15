"""A crease can reach zero between two apparently safe unsigned-angle samples."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from squat_pelvis_fit import SkinFit, angles, face_normals


class FlatCreaseTests(unittest.TestCase):
    def test_flat_bracket_distinguishes_zero_from_the_half_turn(self):
        class FoldingPatch:
            hinge_faces = np.array([[0,1,2],[1,0,3]])
            hinges = np.array([[0,1]])

            def pose(self, t):
                points = np.array([[0,0,0], [1,0,0], [0,1,0], [0,-np.cos(t),np.sin(t)]])
                normals,_ = face_normals(points[self.hinge_faces])
                return points,None,angles(normals,self.hinges)

        patch = FoldingPatch()
        times = np.deg2rad([-12,12,175,185])
        brackets = SkinFit.flat_intervals(patch,times)
        np.testing.assert_array_equal(brackets[:,0],[True,True,False,False])
