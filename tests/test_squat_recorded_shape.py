"""A bright body at every tracked midpoint can still have the wrong arm path."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from squat_recorded_body import SEGMENTS, SIZE, check_camera
from squat_recorded_shape import silhouette


class RecordedShape(unittest.TestCase):
    def test_triangle_union_uses_pixel_centers_and_half_open_shared_edges(self):
        points = np.array([[50.5, 60.5], [68.5, 60.5], [68.5, 78.5], [50.5, 78.5]])
        expected = np.zeros((SIZE, SIZE), dtype=bool)
        expected[60:78, 50:68] = True
        # Reverse the second face and include a degenerate edge-on triangle.
        faces = [[0, 1, 2], [3, 2, 0], [0, 0, 1]]
        np.testing.assert_array_equal(silhouette(points, faces), expected)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required for the decoded camera test')
    def test_correct_landmarks_with_a_misplaced_arm_fail_on_its_actual_frame(self):
        expected = np.zeros((SIZE, SIZE), dtype=bool)
        expected[100:220, 230:282] = True
        expected[136:149, 282:329] = True
        shifted = expected.copy()
        shifted[136:149, 282:329] = False
        shifted[160:173, 282:329] = True
        frames = np.zeros((3, SIZE, SIZE, 3), dtype=np.uint8)
        for i, shape in enumerate([expected, shifted, expected]):
            frames[i, shape] = 160
        landmarks = np.full((3, len(SEGMENTS), 2), [256, 172])
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'side.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-s', '512x512',
                            '-pix_fmt', 'rgb24', '-r', '30', '-i', 'pipe:0', '-c:v', 'libx264',
                            '-pix_fmt', 'yuv420p', str(path)], input=frames.tobytes(), check=True)
            proof = check_camera(path, landmarks, [np.packbits(expected)] * 3)
        self.assertGreater(proof['weakest']['contrast'], 20)
        self.assertEqual(proof['failed_frames'], [1])
        self.assertEqual(proof['silhouette']['first_failure']['frame'], 1)
        self.assertGreater(proof['silhouette']['maximum_missing_patches'], 0)
        self.assertGreater(proof['silhouette']['maximum_extra_patches'], 0)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required for the decoded camera test')
    def test_one_frame_lag_within_the_edge_tolerance_fails_whole_rep_timing(self):
        masks = np.zeros((8, SIZE, SIZE), dtype=bool)
        for i, shift in enumerate([0, 1, 2, 1, 0, -1, -2, -1]):
            masks[i, 120:180, 240 + shift:280 + shift] = True
        frames = np.repeat(masks[..., None], 3, axis=3).astype(np.uint8) * 160
        packed = [np.packbits(mask) for mask in masks]
        landmarks = np.full((len(masks), len(SEGMENTS), 2), [260, 150])
        with TemporaryDirectory() as tmp:
            for name, offset in [('on-time', 0), ('late', 1)]:
                path = Path(tmp) / (name + '.mp4')
                subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-s', '512x512',
                                '-pix_fmt', 'rgb24', '-r', '30', '-i', 'pipe:0', '-c:v', 'libx264',
                                '-pix_fmt', 'yuv420p', str(path)], check=True,
                               input=np.roll(frames, offset, axis=0).tobytes())
                proof = check_camera(path, landmarks, packed)
                self.assertEqual(proof['failed_frames'], [])
                phase = proof['phase_alignment']
                self.assertEqual(phase['status'], 'PASS' if offset == 0 else 'FAIL')
                costs = phase['different_pixels']
                self.assertEqual(min(costs, key=costs.get), 'authored' if offset == 0 else 'previous')
