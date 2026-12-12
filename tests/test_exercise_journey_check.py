from copy import deepcopy
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from exercise_journey_check import CARRY, ROOT, SQUAT, browser_result, catalog, decode, matrix, verify


class JourneyReadbackTests(unittest.TestCase):
    def test_whole_second_stride_round_trips_through_javascript_without_changing_the_receipt(self):
        review = dict(variation_id=CARRY, parameters=dict(duration_s=2.0), public_ready=False)
        browser = browser_result(review)
        self.assertIs(type(browser['parameters']['duration_s']), int)
        self.assertIs(type(review['parameters']['duration_s']), float)
        self.assertIs(browser['public_ready'], False)
        for other in (1.6, 2.000001, '2', True):
            original = dict(review, parameters=dict(duration_s=other))
            self.assertIs(browser_result(original), original)

    def test_partial_duplicate_and_stale_journeys_never_qualify_both_widths(self):
        progress = dict(count=4, total=10, label='Camera frames')
        runs = [dict(variation=variation, width=width, id=('%032x' % (width + i)),
                     submissions=1, playingSwitch=True, reopened='c'*64, returned='c'*64,
                     progressShown=progress, progress=[progress], denied='NOT VERIFIED. Wrong ZIP')
                for i, variation in enumerate((SQUAT, CARRY)) for width in (960, 320)]
        report = dict(status='PASS', errors=[], catalog=catalog(), runs=runs)
        self.assertEqual(matrix(report), runs)
        for change in (lambda r: r['runs'].pop(),
                       lambda r: r.update(status='NOT VERIFIED'),
                       lambda r: r.update(errors=['bad preview']),
                       lambda r: r['runs'][3].update(variation=SQUAT),
                       lambda r: r['runs'][0].update(id=runs[1]['id']),
                       lambda r: r['runs'][0].update(id='../work'),
                       lambda r: r['runs'][0].update(progress=[]),
                       lambda r: r['runs'][0].update(submissions=2),
                       lambda r: r['runs'][0].update(returned='d'*64),
                       lambda r: r['catalog']['variations'][2].update(action='generate')):
            edited = deepcopy(report)
            change(edited)
            with self.assertRaises(ValueError):
                matrix(edited)

    def test_decode_requires_the_expected_clock_and_every_presentation_time(self):
        first = '0,0,0,1,24,' + 'a'*64
        second = '0,1,1,1,24,' + 'b'*64
        with patch('exercise_journey_check.subprocess.check_output') as ffmpeg:
            ffmpeg.return_value = f'#tb 0: 1/30\n{first}\n{second}\n'.encode()
            self.assertEqual(decode('movie', 30, 2), ['a'*64, 'b'*64])
            with self.assertRaises(ValueError):
                decode('movie', 25, 2)
            for bad in ['', first, second.replace('0,1,1', '0,1,2'), second.replace('b', 'a')]:
                ffmpeg.return_value = f'#tb 0: 1/30\n{first}\n{bad}'.encode()
                with self.assertRaises(ValueError):
                    decode('movie', 30, 2)

    def test_a_failed_readback_cannot_publish_or_replace_a_report(self):
        root = Path(os.environ.get('FMS_EVIDENCE_ROOT', ROOT/'outputs'))
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=root) as folder:
            source = Path(folder)
            out = source/'readback'
            (source/'journey.json').write_text('{"status":"NOT VERIFIED"}')
            with self.assertRaises(ValueError):
                verify(source, out)
            self.assertFalse((out/'readback.json').exists())
            (out/'readback.json').write_bytes(b'prior')
            with self.assertRaises(FileExistsError):
                verify(source, out)
            self.assertEqual((out/'readback.json').read_bytes(), b'prior')
