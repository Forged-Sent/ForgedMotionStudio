"""Independent floor witnesses on the original and decoded retargeted skin."""

import numpy as np

from carry_geometry import FLOOR_BAND_M
from locomotion import SIDES
from motion_clip_support import region
from motion_clips import CONTACTS


def runs(mask):
    """Inclusive sample indices. The crossing is between adjacent ticks."""
    edges = np.flatnonzero(np.diff(mask, prepend=False, append=False))
    return [[int(a), int(b - 1)] for a, b in edges.reshape(-1, 2)]


def phase_audit(policy, gaps, samples, source=None, scale=1.):
    """Reconstruct actual phases without letting an expected phase hide a miss.

    Penetration isn't a landing. In particular, an in-band vertex above a
    penetrated minimum doesn't establish support. A stationary patch has no
    permission to lift, even when the original patch is above the floor.
    """
    if (isinstance(scale, bool) or not isinstance(scale, (float, int, np.floating))
            or not np.isfinite(scale) or scale <= 0):
        raise ValueError('Invalid source scale')
    names = CONTACTS[policy]

    def values(record):
        if not isinstance(record, dict) or set(record) != set(names):
            raise ValueError('Missing dense floor patch')
        if any(type(v) not in (float, int) for k in names for v in record[k]):
            raise ValueError('Invalid dense floor value')
        raw = np.asarray([record[k] for k in names])
        if (raw.shape != (len(names), samples) or samples < 2 or raw.dtype.kind not in 'if'
                or not np.isfinite(raw).all()):
            raise ValueError('Invalid dense floor samples')
        return raw

    y = values(gaps)
    reference = y if source is None else values(source)
    grounded = np.abs(y) <= FLOOR_BAND_M
    below = y < -FLOOR_BAND_M
    clear = y > FLOOR_BAND_M
    joint = grounded.all(axis=0)
    airborne = clear.all(axis=0)
    split = clear.any(axis=0) & ~airborne
    jump = policy == 'stance-flight'
    expected = (reference > FLOOR_BAND_M) if jump else np.zeros_like(clear)
    mismatch = (expected != clear).any(axis=0)
    # Same scaled bilateral clearance target as the full-body probes.
    lift = reference.min(axis=0) * scale
    height_error = (np.abs(y - lift) > FLOOR_BAND_M).any(axis=0) & expected.all(axis=0)
    flights = runs(airborne)
    contacts = runs(joint)
    if jump:
        sequence = (len(flights) == 2 and len(contacts) == 3 and joint[0] and joint[-1]
                    and flights[0][1] < contacts[1][0] <= contacts[1][1] < flights[1][0])
    else:
        sequence = joint.all()
    patches = {}
    for i, name in enumerate(names):
        patches[name] = dict(grounded_ticks=runs(grounded[i]), penetration_ticks=runs(below[i]),
                             clear_ticks=runs(clear[i]), lowest_m=float(y[i].min()),
                             highest_m=float(y[i].max()), minimum_tick=int(y[i].argmin()),
                             maximum_tick=int(y[i].argmax()))
    return dict(patches=patches, supported_ticks=contacts, airborne_ticks=flights,
                split_ticks=runs(split), phase_mismatch_ticks=runs(mismatch),
                clearance_error_ticks=runs(height_error), sequence_pass=bool(sequence),
                passed=bool(sequence and not (below.any() or split.any() or mismatch.any() or height_error.any())))


def footprint(xyz, triangles):
    """Sum projections of whole in-band triangles, excluding seams and lines.

    This is a geometric witness. The sum is neither pressure nor union area.
    """
    points = xyz[triangles]
    active = points[(abs(points[:, :, 1]) <= FLOOR_BAND_M).all(axis=1)]
    a, b, c = active.transpose(1, 0, 2)
    projected = abs(np.cross(b - a, c - a)[:, 1]) * .5
    return dict(triangles=int((projected > 0).sum()), projected_m2=float(projected.sum()))


class FloorAudit:
    """Observe the rest of the body and the extent of stationary support."""

    def __init__(self, skin, areas, policy, source):
        if set(areas) != set(CONTACTS[policy]):
            raise ValueError('Incomplete floor regions')
        n = len(skin['attributes']['POSITION'])
        allowed = np.zeros(n, dtype=bool)
        self.faces, self.metacarpals = {}, {}
        for name, ids in areas.items():
            allowed[ids] = True
            if policy == 'palm-toe-support':
                mask = np.zeros(n, dtype=bool)
                mask[ids] = True
                faces = skin['tri'][mask[skin['tri']].all(axis=1)]
                if not len(faces):
                    raise ValueError('No support triangles for ' + name)
                self.faces[name] = faces
        if self.faces:
            # Fingers may touch the floor but can't stand in for a palm.
            attr = skin['attributes']
            prefixes = (('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_') if source else
                        ('wrist.', 'metacarpal', 'finger'))
            hand = np.array([name.startswith(prefixes) for name in skin['names']])
            allowed |= (attr['WEIGHTS_0'] * hand[attr['JOINTS_0']]).sum(axis=1) > .5
            if not source:
                for side in SIDES:
                    for digit in range(1, 5):
                        prefix = f'metacarpal{digit}.'
                        self.metacarpals[prefix + side] = np.flatnonzero(region(skin, side, prefix))
        self.other = np.flatnonzero(~allowed)
        if not len(self.other):
            raise ValueError('No independent body floor witnesses')

    def measure(self, xyz):
        witness = self.other[xyz[self.other, 1].argmin()]
        return dict(other_min_m=float(xyz[witness, 1]), other_vertex=int(witness),
                    footprints={k: footprint(xyz, tri) for k, tri in self.faces.items()},
                    metacarpal_min_m={k: float(xyz[ids, 1].min()) for k, ids in self.metacarpals.items()})


def floor_summary(rows, policy):
    nearest = min(rows, key=lambda r: r['floor']['other_min_m'])
    checks = [r['floor'] for r in rows]
    counts = {}
    for name in CONTACTS[policy] if policy == 'palm-toe-support' else ():
        areas = [r['footprints'][name]['projected_m2'] for r in checks]
        counts[name] = dict(min_projected_m2=min(areas), max_projected_m2=max(areas),
                            missing_samples=sum(a <= 0 for a in areas))
    gaps = {k: max(abs(r['metacarpal_min_m'][k]) for r in checks) for k in checks[0]['metacarpal_min_m']}
    other = sum(r['other_min_m'] <= FLOOR_BAND_M for r in checks)
    return dict(samples=len(rows), other_contact_samples=other, other_time_s=nearest['time_s'],
                other_min_m=nearest['floor']['other_min_m'], other_vertex=nearest['floor']['other_vertex'],
                footprints=counts, max_abs_metacarpal_gap_m=gaps,
                passed=not other and all(c['missing_samples'] == 0 for c in counts.values()))
