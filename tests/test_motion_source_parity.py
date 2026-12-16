"""Source interpolation controls. These checks grant no exercise approval."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe import ROOT, fingerprint
from hand_capabilities_validate import body, posed_vertices
from heatsy_gltf import save
from motion_clip_review import BLENDER, read
from motion_clip_dense import check_browser, error, mapped, plan
from motion_clip_source_curve import compare, rotation_handles, sampler_times, support_times
from motion_clip_source_native import component_prediction
from motion_clips import ADDON, Clip, FPS, OUTPUT, open_pack, write
from qa_glb import q_slerp


class SourceCurveTests(unittest.TestCase):
    def test_dense_contact_schedule_contains_every_quarter_probe_and_keeps_endpoints(self):
        duration = float(np.float32(37 / 24))
        trace = dict(rate_hz=3072, samples=4737)
        probes = [i / 768 for i in range(1185)]
        times = support_times(probes, duration, trace, 3072)
        self.assertEqual(times[::4], probes)
        self.assertEqual(times[2968], 742 / 768)
        added = 784 / 3072 + .25 / 192
        self.assertNotEqual(added, times[788])
        self.assertEqual(set(support_times([added], duration, trace, 3072)), set(times) | {added})
        for change in (dict(samples=4736), dict(rate_hz=384), dict(samples=4737.)):
            with self.assertRaisesRegex(ValueError, 'clock'):
                support_times(probes, duration, dict(trace, **change), 3072)
        for extra in (0., 1 / 6144):
            with self.assertRaisesRegex(ValueError, 'probes'):
                support_times(probes + [extra], duration, trace, 3072)

    @classmethod
    def setUpClass(cls):
        g, cls.blob, _ = open_pack(ADDON)
        cls.skin = body(g, cls.blob)
        cls.sources = {g['animations'][i]['name']: dict(g, animations=[g['animations'][i]])
                       for i in (40, 50)}

    def test_jump_peak_is_between_keys_and_predicted_by_component_interpolation(self):
        doc = self.sources['Jumping Jacks']
        clip = Clip(doc, self.blob)
        clock, _, mode = clip.tracks[clip.by_name['upperarm_r']]['rotation']
        self.assertEqual(mode, 'LINEAR')
        self.assertEqual(clock[0], float(np.float32(1/24)))
        self.assertEqual(clock[22:24], [float(np.float32(23/24)), 1.0])
        # Two independent off-grid poses, including the old 939 µm Blender
        # failure. Neighboring authored keys and the lead hold are controls.
        times = [0., clock[0], 121/768, clock[22], 742/768, clock[23]]
        plan = dict(clip='Jumping Jacks', samples=[
            dict(time=t, vertices=7399, joints=self.skin['names']) for t in times])
        prediction = np.frombuffer(component_prediction(doc, self.blob, plan), '<f4').reshape(len(times), 7465, 3)
        for i, time in enumerate(times):
            xyz = posed_vertices(self.skin, clip.world(time)).astype('<f4')
            error = np.linalg.norm(prediction[i, :7399] - xyz, axis=1)
            if i in (2, 4):
                self.assertEqual(error.argmax(), 7225 if i == 2 else 7379)
                self.assertAlmostEqual(float(error.max()) * 1e6, 89.13 if i == 2 else 938.66, delta=.2)
            elif i in (3, 5):
                # At interior keys the predictor normalizes every imported
                # quaternion. The spherical branch keeps its float32 norm.
                self.assertLess(error.max(), 2e-7)
            else:
                self.assertEqual(error.max(), 0.)

    def test_cubic_direction_matches_spherical_decoder_on_both_sources(self):
        for name, expected in [('Jumping Jacks', 244), ('Pushup', 132)]:
            clip = Clip(self.sources[name], self.blob)
            changed = 0
            for tracks in clip.tracks.values():
                _, values, mode = tracks['rotation']
                if mode != 'LINEAR':
                    continue
                q = np.asarray(values)
                for a, b in zip(q, q[1:]):
                    if a @ b < 0:
                        b = -b  # Blender selects the shortest path on import.
                    handles = rotation_handles(a, b)
                    if handles is None:
                        continue
                    changed += 1
                    left, right = handles
                    for t in (.1, .3, .5, .7, .9):
                        u = 1. - t
                        cubic = u**3*a + 3*u**2*t*left + 3*u*t**2*right + t**3*b
                        target = q_slerp(a, b, t)
                        delta = cubic/np.linalg.norm(cubic) - target/np.linalg.norm(target)
                        self.assertLess(np.linalg.norm(delta), 1e-8)
            self.assertEqual(changed, expected)

    def test_rejects_bad_or_sign_discontinuous_rotation_keys(self):
        q = [1., 0., 0., 0.]
        self.assertIsNone(rotation_handles(q, q))
        for bad in ([0.] * 4, [np.nan, 0., 0., 0.], [-1., 0., 0., 0.], q[:3]):
            with self.subTest(key=bad), self.assertRaises(ValueError):
                rotation_handles(q, bad)

    def test_reopened_control_rejects_even_a_subthreshold_change_at_a_key(self):
        OUTPUT.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=OUTPUT) as directory:
            dest = Path(directory)
            clip = Clip(self.sources['Jumping Jacks'], self.blob)
            world = clip.world(0.)
            heads = [np.asarray(world[clip.by_name[name]])[:3, 3] for name in sorted(self.skin['names'])]
            pose = np.vstack((posed_vertices(self.skin, world), heads)).astype('<f4')
            pose.tofile(dest / 'stock.f32')
            for offset, message in [(1e-6, 'Changed native pose'), (np.nan, 'Nonfinite')]:
                changed = pose.copy()
                changed[0, 0] += offset
                changed.tofile(dest / 'reopened.f32')
                with self.assertRaisesRegex(ValueError, message):
                    compare(dest, clip, self.skin, [0.])

    def test_exact_accessor_clock_is_not_the_nominal_clock(self):
        for name, count in [('Jumping Jacks', 30), ('Pushup', 37)]:
            model = self.sources[name], self.blob
            clip = Clip(*model)
            keys = sampler_times(clip)
            self.assertEqual(keys, {float(np.float32(i / FPS)) for i in range(1, count+1)})
            grid = [i / FPS for i in range(count+1)]
            times = sorted(keys.union(grid))
            self.assertGreater(len(times), len(grid))
            self.assertEqual(plan(model, times, 66)['times'], times)
            for bad in (times[1:], times + times[-1:], times[::-1], times[:-2]):
                with self.assertRaisesRegex(ValueError, 'clock'):
                    plan(model, bad, 66)

    def test_nearest_surface_can_hide_an_index_swap(self):
        clip = Clip(self.sources['Jumping Jacks'], self.blob)
        t = 2971 / 3072
        world = clip.world(t)
        heads = [np.asarray(world[clip.by_name[name]])[:3, 3] for name in sorted(self.skin['names'])]
        pose = np.vstack((posed_vertices(self.skin, world), heads)).astype('<f4')
        OUTPUT.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=OUTPUT) as directory:
            dest = Path(directory)
            pose.tofile(dest / 'stock.f32')
            pose[[0, 7383]] = pose[[7383, 0]]
            pose.tofile(dest / 'reopened.f32')
            result = compare(dest, clip, self.skin, [t])
            self.assertEqual(result['stock']['status'], 'PASS')
            self.assertEqual(result['reopened']['status'], 'FAIL')
            sample, = result['reopened']['samples']
            self.assertEqual(sample['skin_m'], 0)
            self.assertEqual(sample['failed_vertices'], 2)
            self.assertGreater(sample['indexed_m'], .1)

    def test_dense_buffer_pins_length_bytes_and_finite_coordinates(self):
        OUTPUT.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=OUTPUT) as directory:
            path = Path(directory) / 'source.f32'
            pose = np.zeros((2, 3), dtype='<f4')
            pose.tofile(path)
            section = dict(times=[0.], vertices=1, joints=['root'])
            _, pin = mapped(path, section)
            del _
            with self.assertRaisesRegex(ValueError, 'buffer length'):
                mapped(path, dict(section, times=[0., 1.]))
            for row in (0, 1):
                changed = pose.astype(float)
                changed[row, 1] = 1e-5
                self.assertFalse(error(pose, changed, 1, ['root'], 0.)['passed'])
                changed[row, 1] = np.nan
                with self.assertRaisesRegex(ValueError, 'nonfinite'):
                    error(changed, pose, 1, ['root'], 0.)
                changed.astype('<f4').tofile(path)
                with self.assertRaisesRegex(ValueError, 'Changed dense'):
                    mapped(path, section, pin['sha256'])

    def test_dense_consumer_rejects_missing_viewport_frames_or_crossed_rigs(self):
        info = dict(clip='action', duration=1., vertices=2, joints=['root'])
        job = dict(motion_sha256='m', source_sha256='s', views=dict(grid=.25))
        result = dict(inputs_sha256='job', errors=[], screenshots=[])
        for lane in ('source', 'mpfb'):
            job[lane] = dict(info, times=[0., .25, 1.])
            result[lane] = dict(info, source=lane == 'source', playback=False, motion_sha256='m', source_sha256='s',
                                measurements=[dict(width=w, count=3, sha256=lane) for w in (320, 960)])
            for w in (320, 960):
                for view in ('front', 'side', 'right'):
                    result['screenshots'].append(dict(path=f'capture/{lane}-{view}-grid-{w}.png', time=.25))
        check_browser(result, job, 'job')
        source = result['source']
        a, b = source['measurements']
        for change in ([a], [a, a], [a, dict(b, count=2)], [a, dict(b, sha256='mpfb')]):
            with self.assertRaises(ValueError):
                check_browser(dict(result, source=dict(source, measurements=change)), job, 'job')
        for altered in (dict(result, source=result['mpfb']), dict(result, screenshots=result['screenshots'][:-1]),
                        dict(result, errors=['bad sample']), dict(result, inputs_sha256='other')):
            with self.assertRaises(ValueError):
                check_browser(altered, job, 'job')

    @unittest.skipUnless(BLENDER.is_file(), 'Local Blender 4.5 toolchain unavailable')
    def test_stock_failure_and_reopened_blender_skin(self):
        # 426/768 exposes Blender moving tangents if the opposite side
        # remains automatic. The right hand peaks at 742/768.
        OUTPUT.mkdir(exist_ok=True, parents=True)
        for name, ticks, count in [('Jumping Jacks', (0, 121, 426, 721, 736, 742, 750, 960), 3756),
                                   ('Pushup', (0, 576, 889, 936, 1184), 4505)]:
            with self.subTest(clip=name), TemporaryDirectory(dir=OUTPUT) as directory:
                dest = Path(directory)
                doc = self.sources[name]
                glb = dest / 'original.glb'
                save(glb, doc.copy(), self.blob)
                times = [tick/768 for tick in ticks]
                if name == 'Jumping Jacks':
                    times = sorted(times + [2971/3072, float(np.float32(23/24))])
                inputs = dest / 'curve-input.json'
                write(inputs, dict(glb_sha256=fingerprint(glb)['sha256'], fps=FPS,
                                   joints=sorted(self.skin['names']), times=times))
                proc = subprocess.run([str(BLENDER), '-b', '--factory-startup', '-t', '4',
                                       '--python-exit-code', '1', '-P', 'studio/motion_clip_source_curve.py',
                                       '--', str(dest), fingerprint(inputs)['sha256']],
                                      cwd=ROOT, capture_output=True, timeout=120)
                self.assertEqual(proc.returncode, 0, (proc.stdout, proc.stderr))
                keys = read(dest / 'curves.json')['imported_keys']
                self.assertEqual((keys['curves'], keys['scalar_keys']), (660, count))
                result = compare(dest, Clip(doc, self.blob), self.skin, times)
                self.assertEqual(result['reopened']['status'], 'PASS')
                self.assertLess(result['reopened']['max_skin_m'], 3e-6)
                if name == 'Jumping Jacks':
                    peak = result['stock']['samples'][times.index(742/768)]
                    self.assertFalse(peak['passed'])
                    self.assertEqual(peak['worst_joint'], 'middle_04_leaf_r')
                    self.assertAlmostEqual(peak['skin_m'] * 1e6, 939.065, delta=.5)
                    self.assertEqual(peak['worst_vertex'], 7379)
                    dense = result['stock']['samples'][times.index(2971/3072)]
                    self.assertEqual(dense['worst_vertex'], 7383)
                    self.assertAlmostEqual(dense['indexed_m'] * 1e6, 949.687, delta=.5)
                    self.assertEqual(result['stock']['failures'], 6)
                else:
                    self.assertEqual(result['stock']['status'], 'PASS')
