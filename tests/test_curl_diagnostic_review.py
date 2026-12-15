from copy import deepcopy
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_curl_path import morph_weights
from athlete_curl_rep_review import check_digit_coverage, check_recording


class CurlDiagnosticReviewTests(unittest.TestCase):
    def test_shoulder_corrective_keeps_one_shape_for_the_standing_holds(self):
        opening, first_frame, hold_end, lifting, descending, last_frame, closing = morph_weights(
            np.array([0., 1. / 24., .125, .25, 1.75, 47. / 24., 2.]))
        for weights in (first_frame, hold_end, last_frame, closing):
            np.testing.assert_array_equal(weights, opening)
        self.assertEqual(np.count_nonzero(opening), 1)
        self.assertFalse(np.array_equal(opening, lifting))
        np.testing.assert_array_equal(lifting, descending)

    def test_rejected_recording_is_bound_to_the_geometry_and_watermark(self):
        video = dict(file='quick-peek.mp4', duration=2., fps=24, frames=48, pixels=320,
                     endpoint_images_equal=True, decoded_endpoints_equal=True, distinct_decoded_frames=31,
                     diagnostic_only=True, watermark='wrist-mounted · REJECTED ARM GEOMETRY · DIAGNOSTIC',
                     geometry_sha256='measured', recorder_sha256='recorder')
        check_recording(video, 'measured', 'recorder')
        for key, value in (('geometry_sha256', 'stale'), ('recorder_sha256', 'different'),
                           ('diagnostic_only', False), ('watermark', 'approved')):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'watermarked'):
                check_recording({**video, key: value}, 'measured', 'recorder')

    def test_coverage_rejects_constant_signals_and_missing_holdouts(self):
        motion = {'times_s': [0., 1., 2.]}
        geometry = {'samples': 6, 'measurements': [
            {'time_s': t, 'finger_signal': s} for t, s in
            ((0., 0.), (.125, .04375), (.5, .175), (1., .35), (1.5, .175), (2., 0.))
        ]}
        check_digit_coverage(motion, geometry)
        invalid = deepcopy(geometry)
        for row in invalid['measurements']:
            row['finger_signal'] = 0.
        with self.assertRaisesRegex(ValueError, 'trajectory'):
            check_digit_coverage(motion, invalid)
        invalid = {'samples': 5, 'measurements': [row for row in geometry['measurements'] if row['time_s'] != .125]}
        with self.assertRaisesRegex(ValueError, 'trajectory'):
            check_digit_coverage(motion, invalid)


if __name__ == '__main__':
    unittest.main()
