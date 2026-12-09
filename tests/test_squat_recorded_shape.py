"""A bright body at every tracked midpoint can still have the wrong arm path."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from squat_recorded_body import SEGMENTS, SIZE, check_camera
from squat_capture_holds import verify_repeated_captures
from squat_portable import check_capture_holds
from squat_recorded_shape import silhouette


class RecordedShape(unittest.TestCase):
    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required for the camera encode replay')
    def test_encoded_hold_differs_from_the_ordered_captures_that_produced_the_review(self):
        from build import encode_recording
        from squat_encoded_captures import replay_encode
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            images = folder/'frames-front'
            images.mkdir()
            photo = Image.new('RGB', (128, 128), (20, 20, 20))
            photo.paste((180, 150, 130), (27, 30, 61, 94))
            photo.save(images/'0000.png')
            photo.paste((180, 150, 130), (61, 32, 63, 80))
            photo.save(images/'0001.png')
            photo.save(images/'0002.png')  # A genuine stationary sample.
            video = folder/'front.mp4'
            encode_recording(images, video, 30, 3)
            first = replay_encode(images, 30, 3)
            self.assertEqual(first['mp4_sha256'], hashlib.sha256(video.read_bytes()).hexdigest())
            # Only the first encode saw the held frame. Restore the original
            # source before the publication-time replay.
            correct = (images/'0001.png').read_bytes()
            shutil.copyfile(images/'0000.png', images/'0001.png')
            encode_recording(images, video, 30, 3)
            (images/'0001.png').write_bytes(correct)
            self.assertEqual(first, replay_encode(images, 30, 3))
            self.assertNotEqual(first['mp4_sha256'], hashlib.sha256(video.read_bytes()).hexdigest())

    def test_only_equal_scene_pixels_trigger_a_replay_including_the_loop_seam(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source, witness = folder/'frames-front', folder/'hold-check-front'
            source.mkdir()
            witness.mkdir()
            # Frames 0 and 3 genuinely have the same pose. Frame 1 accidentally
            # repeats frame 0. The moving caption stays outside the scene.
            for i, color in enumerate([80, 80, 130, 80]):
                image = Image.new('RGB', (SIZE, SIZE), (color,) * 3)
                image.putpixel((40, SIZE - 1), (i, i, i))
                image.save(source/f'{i:04d}.png')

            def replay(view, frames):
                self.assertEqual((view, frames), ('front', [3, 1, 0]))
                for i in frames:
                    color = 90 if i == 1 else 80
                    Image.new('RGBA', (SIZE, SIZE), (color, color, color, 255)).save(witness/f'{i:04d}.png')

            proof = verify_repeated_captures(folder, 'front', 4, replay)
            self.assertEqual(proof['repeated_at'], [0, 1])
            self.assertEqual(proof['failed_frames'], [1])
            self.assertEqual(proof['status'], 'FAIL')
            # The true hold alone is complete evidence for the seam.
            valid = {**proof, 'status':'PASS', 'failed_frames':[], 'repeated_at':[0],
                     'replayed':[row for row in proof['replayed'] if row['frame'] in (0, 3)]}
            check_capture_holds(valid, 4)
            with self.assertRaisesRegex(ValueError, 'Incomplete exact-time'):
                check_capture_holds({**valid, 'replayed':[]}, 4)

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

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required for the decoded camera test')
    def test_short_hold_inside_a_correctly_timed_loop_fails_local_motion(self):
        shifts = np.roll(list(range(12)) + list(range(12, 0, -1)), 4)
        masks = np.zeros((len(shifts), SIZE, SIZE), dtype=bool)
        for i, x in enumerate(shifts):
            masks[i, 140:240, 210+x:290+x] = True
        packed = [np.packbits(mask) for mask in masks]
        landmarks = np.full((len(masks), len(SEGMENTS), 2), [256, 190])
        with TemporaryDirectory() as tmp:
            for held in (False, True):
                # Freeze the final sample into the next repetition's standing
                # frame. The silhouette edge tolerance admits the one-pixel error.
                frames = np.repeat(masks[..., None], 3, axis=3).astype(np.uint8) * 160
                if held:
                    frames[0] = frames[-1]
                path = Path(tmp) / f'front-{held}.mp4'
                subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-s', '512x512',
                                '-pix_fmt', 'rgb24', '-r', '30', '-i', 'pipe:0', '-c:v', 'libx264',
                                '-pix_fmt', 'yuv420p', str(path)], input=frames.tobytes(), check=True)
                proof = check_camera(path, landmarks, packed)
                self.assertEqual(proof['failed_frames'], [])
                self.assertEqual(proof['phase_alignment']['status'], 'PASS')
                local = proof['local_motion']
                self.assertEqual(local['compared_pairs'] + local['below_resolution_pairs'], 4 * len(masks))
                self.assertEqual(local['status'], 'FAIL' if held else 'PASS')
                if held:
                    self.assertEqual(local['weakest']['to_frame'], 0)
