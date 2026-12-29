"""Source-only transcript checks. No synthetic movie is trusted by the receiver."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import consumer_decode as decode
from squat_portable import digest, encoded


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.video = b'example'
        self.view = dict(width=4, height=2, frames=3)
        self.clock = dict(ticks_per_frame=512, time_base='1/15360')
        self.header = ('#format: frame checksums\n#version: 2\n#hash: SHA256\n#software: test\n'
                       '#tb 0: 1/15360\n#media_type 0: video\n#codec_id 0: rawvideo\n'
                       '#dimensions 0: 4x2\n#sar 0: 0/1\n#stream#, dts, pts, duration, size, hash\n')
        self.rows = [[512*i, 512, digest(bytes([i])*12)] for i in range(3)]
        self.lines = [f'0, {pts}, {pts}, {duration}, 12, {sha}\n' for pts, duration, sha in self.rows]
        self.output = (self.header + ''.join(self.lines)).encode()
        self.table = dict(schema='fms-decoded-timeline/1', video_sha256=digest(self.video), width=4,
                          height=2, pixel_format='yuv420p', time_base='1/15360', frames=self.rows)
        self.pin = digest(encoded(self.table))

    def verify(self, *, data=None, stderr=b'', audit=False):
        result = SimpleNamespace(stdout=data if data is not None else self.output, stderr=stderr)
        with patch.object(decode.subprocess, 'run', return_value=result) as call:
            receipt = decode.decoded_timeline(self.video, self.view, self.clock, audit=audit)
            self.assertIs(call.call_args.kwargs['input'], self.video)
            command, = call.call_args.args
            for key, value in [('-fps_mode', 'passthrough'), ('-enc_time_base', 'demux'),
                               ('-hash', 'sha256'), ('-pix_fmt', 'yuv420p')]:
                self.assertEqual(command[command.index(key) + 1], value)
            self.assertIn('-copyts', command)
            return receipt

    def test_reproduces_exact_table_and_rejects_retimed_or_swapped_pixels(self):
        with patch.dict(decode.TIMELINES, {digest(self.video): self.pin}):
            self.assertEqual(self.verify(), dict(sha256=self.pin, timeline=self.table, registered=True))
            for i in range(len(self.rows)):
                # Preserve a valid integer clock and a valid hash in every row.
                old, other = self.rows[i][2], self.rows[(i+1) % 3][2]
                for audit in (False, True):
                    with self.subTest(i=i, audit=audit), self.assertRaisesRegex(ValueError, 'registered timeline'):
                        self.verify(data=self.output.replace(old.encode(), other.encode()), audit=audit)
            with self.assertRaisesRegex(ValueError, 'full movie'):
                self.verify(stderr=b'corrupt packet')

    def test_unregistered_audit_cannot_change_a_pin_or_enable_playback(self):
        with patch.object(decode.subprocess, 'run', side_effect=AssertionError), \
                self.assertRaisesRegex(ValueError, 'Unregistered'):
            decode.decoded_timeline(self.video, self.view, self.clock)
        self.assertEqual(self.verify(audit=True), dict(sha256=self.pin, timeline=self.table, registered=False))
        self.assertNotIn(digest(self.video), decode.TIMELINES)

    def test_rejects_spurious_streams_partial_tables_and_ambiguous_headers(self):
        for old, new in [('#hash: SHA256', '#hash: MD5'), ('#format: frame checksums', ''),
                         ('#tb 0: 1/15360', '#tb 0: 1/15360\n#tb 0: 1/15360'),
                         ('1/15360', '1/30'), ('4x2', '2x4'), ('rawvideo', 'h264'),
                         (self.lines[0], ''), (self.lines[-1], ''), (self.lines[-1], self.lines[-1]*2),
                         (self.lines[1], self.lines[0]), (self.lines[2], '#tb 1: 1/15360\n'+self.lines[2])]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.verify(data=self.output.replace(old.encode(), new.encode()), audit=True)

    def test_no_rounding_wrong_dts_duration_size_index_or_hash(self):
        for column, wrong in enumerate(['1', '511', '512.0', '513', '11', 'z'*64]):
            changed = self.lines[1].strip().split(', ')
            changed[column] = wrong
            bad = self.output.replace(self.lines[1].encode(), (', '.join(changed)+'\n').encode())
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, 'frame 1'):
                self.verify(data=bad, audit=True)
