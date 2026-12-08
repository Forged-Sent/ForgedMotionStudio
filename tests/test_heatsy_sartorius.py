"""An aggregate pair count cannot override an independently reconstructed rigid tip."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from heatsy_sartorius_measure import check_fixed_cap_pairs


class FixedTipTests(unittest.TestCase):
    def test_check_both_pair_sets_by_face_identity(self):
        metrics = ('proper', 'margin_0_1mm')
        standing = {'difference': {key: {'incoming': {'count': 1}} for key in metrics}}
        pairs = {key: {'incoming': [[10, 20, 95, 103]]} for key in metrics}
        proof = {key: {'incoming': [{'faces': [10, 20]}]} for key in metrics}
        check_fixed_cap_pairs(standing, pairs, proof)
        for key in metrics:
            with self.subTest(metric=key), self.assertRaisesRegex(ValueError, 'pair identities'):
                replaced = {**pairs, key: {'incoming': [[10, 21, 95, 103]]}}
                check_fixed_cap_pairs(standing, replaced, proof)
