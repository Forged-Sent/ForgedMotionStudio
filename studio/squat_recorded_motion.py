"""Measure local camera motion where the projected skin enters or leaves a pixel."""
from collections import deque

import numpy as np

from squat_portable import MOTION_SCREEN


class LocalMotion:
    def __init__(self, masks):
        self.masks = masks
        self.span = MOTION_SCREEN['lookback_frames']
        self.recent = deque(maxlen=self.span)
        self.opening = []
        self.compared = 0
        self.below_resolution = 0
        self.failed = 0
        self.first_failure = None
        self.weakest = None

    def compare(self, before, after):
        j, previous = before
        i, current = after
        changed = np.flatnonzero(np.unpackbits(self.masks[i] ^ self.masks[j]))
        count = len(changed)
        if count < MOTION_SCREEN['minimum_changed_pixels']:
            self.below_resolution += 1
            return
        # A pixel newly covered by skin should brighten. One newly exposed to
        # the dark backdrop should dim. Sum only over those predicted pixels.
        entered = np.unpackbits(self.masks[i])[changed].view(bool)
        delta = current[changed].astype(np.int16) - previous[changed]
        signed = int(delta[entered].sum() - delta[~entered].sum())
        row = dict(from_frame=j, to_frame=i, changed_pixels=count, signed_red_change=signed)
        self.compared += 1
        if self.weakest is None or signed * self.weakest['changed_pixels'] < self.weakest['signed_red_change'] * count:
            self.weakest = row
        if signed <= count * MOTION_SCREEN['minimum_mean_red_change']:
            self.failed += 1
            if self.first_failure is None:
                self.first_failure = row

    def sample(self, index, frame):
        item = index, frame[:, :, 0].flatten()
        for previous in self.recent:
            self.compare(previous, item)
        self.recent.append(item)
        if index < self.span:
            self.opening.append(item)

    def finish(self):
        # The endpoint is omitted from these looping recordings. Include all
        # short intervals crossing the seam using the same decoded samples.
        count = len(self.masks)
        for before in self.recent:
            for after in self.opening:
                if before[0] > after[0] and count - before[0] + after[0] <= self.span:
                    self.compare(before, after)
        return dict(status='PASS' if self.compared and not self.failed else 'FAIL',
                    compared_pairs=self.compared, below_resolution_pairs=self.below_resolution,
                    failed_pairs=self.failed, first_failure=self.first_failure, weakest=self.weakest)
