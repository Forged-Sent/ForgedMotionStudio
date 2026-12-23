"""Full stride, indexed skin and contact replay for the private Walk studies."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

import numpy as np

from animation_recipe import fingerprint, verify_file
from athlete_carry import checked_consumers, read
from athlete_carry_grip_holdout import lower_setup, lower_shape
from carry_geometry import FLOOR_BAND_M, TOLERANCE_M, clearance_lower_bound
from carry_grip_audit import contact_review, gait_review, grade_side, prior_contacts, prior_losses
from carry_grip_contacts import GripReadback, pad_scores
from carry_grip_stride import BLOCKS, SIDES, TOOL, clocks
from carry_leg_study import directory, open_export
import carry_upper_study as upper
from hand_capabilities_validate import Clip, posed_vertices, sha
from hand_equipment_grip import proper
from locomotion import StandingRig, point
from motion_clip_corrective import region
from motion_clip_crease import adjacent, dot, unit
from motion_clip_flank_audit import compare, incident
from motion_clip_intersections import differences, hits, summarize
from motion_clip_strain import norm
from motion_clips import write
from squat_portable import require


CONTACTS = {
    'standard': 'd92f03ac02a8dc095086c4dd80d08ca849801109525d980536d98c7afe5336d0',
    'short': '9da1e6ebdda9d68afd9b905d58a83fa6899567a406f06f2649b2076c56567ba1',
}

# Bind the exact inherited camera plan and CPU probe files, including their
# surface digests. A caller-supplied hash alone could bless empty probes.
HELD_STUDIES = {
    'standard': '38eaa1b912642fdf8c6e073c62dbe216ddeb074a8f6650abd48221afac6927d8',
    'short': '601369cbcbdbf0c72548afe2dfec93c8671c533e7d6d91da7efa107df0441f32',
}


def pinned_contacts(source, reader):
    """Authenticate both full hand inspections before proving their inputs invariant."""
    lane = source.context.lane
    verify_file(dict(path='contacts.json', sha256=CONTACTS[lane]), source.folder)
    report = read(source.folder / 'contacts.json')
    summary = contact_review(report, reader, lane, source.digest)
    require(summary['passed'], 'Failed parent contact inspection')
    return {row['time_s']: row['sides'] for row in report['samples']}


def retained_hand(reader, s, world, before, after, faces, original):
    """Recheck all finite pads. Preserve only predicates with identical inputs.

    Arms and hands, all transforms and the two tools are fixed. Bound every
    incident leg triangle against every solid on BOTH snapshots. If the bound
    could affect an earlier closest point, refuse reuse. The independent
    incident crossing test also checks the moved skin against the arms.
    """
    tool = reader.clip.by_name[TOOL[s]]
    pose = proper(world[tool])
    region = reader.regions[s]
    require(np.array_equal(before[region.arm_faces], after[region.arm_faces])
            and np.array_equal(before[reader.scope], after[reader.scope]), 'Changed hand or arm')
    pads = reader.wall.pads(after, region, pose)
    require(pad_scores(pads) == original['after'], 'Changed finite wall measurements')
    threshold = max(part['shaft_or_head_surface_gap_m'] for part in original['equipment'].values())
    for xyz in (before, after):
        local = (xyz - pose[:3, 3]) @ pose[:3, :3]
        triangles = local[faces]
        low, high = triangles.min(axis=1), triangles.max(axis=1)
        for part in reader.shaft.parts:
            solid = part['triangles']
            separation = np.maximum(low - solid.max(axis=(0, 1)), solid.min(axis=(0, 1)) - high)
            require((norm(np.maximum(separation, 0.)) > threshold).all(),
                    'Moving skin could change the equipment evidence')
    clearance = clearance_lower_bound(local[reader.leg_faces], reader.shaft.parts)
    return dict(original, after=pad_scores(pads), leg_clearance_m=clearance)


def turns(points, faces, links):
    a, b, c = points[faces].transpose(1, 0, 2)
    normals = unit(np.cross(b - a, c - a))
    cosine = dot(normals[links[:, 0]], normals[links[:, 1]])
    return np.rad2deg(np.arccos(np.clip(cosine, -1., 1.)))


def fold_stats(angles):
    return dict(maximum_deg=float(angles.max()), over60=int((angles > 60).sum()),
                over90=int((angles > 90).sum()))


class Readback:
    def __init__(self, source, clip, data, *, reuse=False):
        self.source, self.clip, self.data = source, clip, data
        context = source.context
        # The upper comparison starts at the leg derivative, but retains
        # the original grip verifier, gait witnesses and both lower masks.
        grip = getattr(source, 'grip', source)
        self.upper = grip is not source
        require(not (self.upper and reuse), 'Held correction requires fresh bilateral inspection')
        self.hand = GripReadback(grip.folder / 'carry.glb', context)
        self.contacts = pinned_contacts(grip, self.hand) if reuse else None
        _, self.original = prior_contacts(context)
        parent = context.parent
        base = deepcopy(parent.gltf)
        base.pop('animations')
        self.rig = StandingRig(Clip(base, parent.blob), context.fx.carry.data)
        # Keep the original thresholds and sets. Also test the candidate's
        # own mass masks so eligibility cannot be edited away by the solve.
        self.frozen = lower_setup(grip.skin)
        self.current = lower_setup(dict(data, attributes=dict(data['attributes'],
                                   POSITION=source.skin['attributes']['POSITION'])))
        def changed(prior, key):
            return (prior['attributes'][key] != data['attributes'][key]).any(axis=1)

        self.changed = changed(source.skin, 'WEIGHTS_0') | changed(source.data, 'POSITION')
        require(not self.changed[self.hand.scope].any(), 'Hand skin changed')
        for leg in self.rig.legs.values():
            require(not self.changed[leg.vertices].any(), 'Sole skin changed')
        self.prepared = incident(self.changed)
        self.weld, _ = region(source.skin)
        affected = self.changed.copy()
        if self.upper:
            require(not changed(source.skin, 'WEIGHTS_0').any(), 'Unexpected upper weight change')
            self.whole = incident(np.ones_like(affected))
            # Recheck the earlier leg triangles against the whole body too.
            affected |= changed(grip.skin, 'WEIGHTS_0')
        self.faces = np.flatnonzero(affected[data['tri']].any(axis=1))
        self.tri = data['tri'][self.faces]
        if self.upper:
            # Include creases along the rim with one stationary face.
            links = adjacent(self.weld[data['tri']])
            touching = links[np.isin(links, self.faces).any(axis=1)]
            ids = np.unique(touching)
            self.turn_tri = data['tri'][ids]
            self.links = np.searchsorted(ids, touching)
        else:
            self.turn_tri = self.tri
            self.links = adjacent(self.weld[self.tri])
        centers = source.skin['attributes']['POSITION'][self.tri].mean(axis=1)
        groups = [self.faces[side & (centers[:, 1] >= lo) & (centers[:, 1] < hi)]
                  for side in (centers[:, 0] < 0, centers[:, 0] >= 0)
                  for lo, hi in ((-1., .3), (.3, .7), (.7, 1.1), (1.1, 2.))]
        # A side with no edits (the left ankle here) has no incident
        # triangles. Require an exact partition of all affected face IDs.
        self.groups = [group for group in groups if len(group)]
        require(np.array_equal(np.sort(np.concatenate(groups)), self.faces), 'Uncovered leg faces')

    def sample(self, t):
        source, clip, data = self.source, self.clip, self.data
        context = source.context
        world = clip.world(t)
        require(world == source.clip.world(t), 'Joint or implement transform changed')
        before, after = (posed_vertices(d, world) for d in (source.data, data))
        delta = after - before
        require(not delta[~self.changed].any() and np.array_equal(delta, delta[self.weld]),
                'Unexpected change outside the patch or across a weld')
        for leg in self.rig.legs.values():
            require(not delta[leg.vertices].any(), 'Support witness moved')
        # The side reader uses the pinned wrist local and the *new* points,
        # including all moved triangles for solid entry and leg clearance.
        if self.contacts is None:
            old_world = context.parent.world(t)
            old = posed_vertices(context.fx.carry.data, old_world)
            changed = (old != after).any(axis=1)
            hands = {s: self.hand.side(s, t, old, after, world, old_world, changed) for s in SIDES}
        else:
            hands = {s: retained_hand(self.hand, s, world, before, after, self.tri, self.contacts[t][s])
                     for s in SIDES}
        left, right = (proper(world[clip.by_name[TOOL[s]]]) for s in SIDES)
        pair = np.linalg.solve(left, right)
        shaft = context.fx.shaft
        distance = clearance_lower_bound(shaft.faces @ pair[:3, :3].T + pair[:3, 3], shaft.parts)
        held = distance > 0 and all(grade_side(hands[s], self.hand.reference[s]) for s in SIDES)
        args = data['tri'], shaft.polygon, self.original
        loss = prior_losses(clip, world, after, *args)
        require(loss == prior_losses(source.clip, world, before, *args), 'Original face loss changed')
        idx = self.prepared[0]
        strain, _, _ = compare(before[idx], after[idx], self.prepared)
        old_hits, new_hits = [hits(x, data['tri'], self.weld[data['tri']], self.groups)
                              for x in (before, after)]
        if self.contacts is not None:
            require(not any(new_hits.values()), 'Cannot reuse contacts across a leg crossing')
        u, v = [turns(x, self.turn_tri, self.links) for x in (before, after)]
        extra = {}
        if self.upper:
            ids = self.whole[0]
            extra['whole'] = compare(before[ids], after[ids], self.whole)[0]
        return dict(time_s=float(t), before=lower_shape(before, self.frozen),
                    after=lower_shape(after, self.frozen), revised_mask=lower_shape(after, self.current),
                    incident=strain, changes=differences(old_hits, new_hits),
                    old_turns=fold_stats(u), turns=fold_stats(v), new_over60=int(((v > 60) & (u <= 60)).sum()),
                    max_m=float(norm(delta).max()), floor_m=float(after[:, 1].min()),
                    edited_floor_m=float(after[self.changed, 1].min()), hands=hands,
                    pair_clearance_m=distance, registered_pass=bool(held), prior_loss=loss, **extra)


def reopen(run, digest, fit, held):
    if held is None:
        return open_export(run, digest, fit)
    require(digest in HELD_STUDIES.values(), 'Unregistered upper study')
    leg, upper_fit = held
    source, clip, data = upper.open_export(run, digest, leg, fit, upper_fit)
    require(digest == HELD_STUDIES[source.context.lane], 'Wrong upper study lane')
    return source, clip, data


def batch(run, digest, fit, indices, reuse, held=None):
    reader = Readback(*reopen(run, digest, fit, held), reuse=reuse)
    times = np.concatenate(clocks(reader.clip))
    rows = []
    for i in indices:
        rows.append(reader.sample(times[i]))
        if len(rows) == 1 or len(rows) % 10 == 0:
            print(run, i, rows[-1]['registered_pass'], flush=True)
    return rows


def verdict(rows, times):
    require(len(times) and [s['time_s'] for s in rows] == list(times), 'Missing or reordered observations')
    crossing = summarize(rows)
    regional = {}
    for mask in ('before', 'after', 'revised_mask'):
        regional[mask] = {}
        for part in ('hip', 'knee', 'ankle'):
            values = [s[mask][part] for s in rows]
            regional[mask][part] = dict(failed=sum(not v['passed'] for v in values),
                                        minimum=min(v['minimum'] for v in values),
                                        maximum=max(v['maximum'] for v in values),
                                        collapsed=sum(v['triangles_below_tenth_area'] for v in values))
    regional_pass = not any(v['failed'] for mask in ('after', 'revised_mask') for v in regional[mask].values())
    incident_pass = not any(s['incident']['after'][k] for s in rows for k in ('edges', 'faces'))
    lost = [s['time_s'] for s in rows if any(ids for hand in s['prior_loss'].values() for ids in hand.values())]
    held = all(s['registered_pass'] for s in rows)
    return dict(samples=len(rows), lower=regional, lower_shape_pass=regional_pass and incident_pass,
                crossings=crossing, crossings_clear=not any(c['after'] for c in crossing.values()),
                maximum_displacement_m=max(s['max_m'] for s in rows), floor_m=min(s['floor_m'] for s in rows),
                edited_floor_m=min(s['edited_floor_m'] for s in rows),
                registered_pass=held, original_failure_times_s=lost, grip_transfer_pass=held and not lost)


def whole_verdict(rows):
    require(rows, 'No full-body observations')
    result = {}
    for phase in ('before', 'after'):
        scans = [r['whole'][phase] for r in rows]
        result[phase] = dict(failed=sum(bool(s['edges'] or s['faces']) for s in scans),
                             minimum=min(s['minimum'] for s in scans), maximum=max(s['maximum'] for s in scans),
                             edges=sum(s['edges'] for s in scans), faces=sum(s['faces'] for s in scans))
    return dict(whole=result, whole_strain_pass=result['after']['failed'] == 0,
                new_edge_events=sum(r['whole']['new_edges'] for r in rows),
                new_face_events=sum(r['whole']['new_faces'] for r in rows))


def shape_summary(result, rows):
    if 'whole_strain_pass' not in result:
        return f"shape {result['lower_shape_pass']}"
    lower = not any(v['failed'] for mask in ('after', 'revised_mask') for v in result['lower'][mask].values())
    incident_clear = not any(s['incident']['after'][k] for s in rows for k in ('edges', 'faces'))
    return f"lower {lower} upper incident {incident_clear} whole strain {result['whole_strain_pass']}"


def audit(run, digest, fit, workers, reuse=False, held=None):
    require(held is None or not reuse, 'Held correction requires fresh bilateral inspection')
    folder = directory(run) if held is None else upper.directory(run)
    output = folder / 'qualification.json'
    require(not output.exists() and 1 <= workers <= 8, 'Expected fresh audit with one to eight workers')
    source, clip, data = reopen(run, digest, fit, held)
    plan = read(folder / 'capture-plan.json')
    require(plan['equipment'] == {TOOL[s]: source.context.grips[s].rig.wrist for s in SIDES}
            and len(plan['cases']) == 1 and plan['cases'][0]['sha256'] == sha(folder / 'carry.glb'),
            'Wrong carry parity plan')
    times = np.concatenate(clocks(clip))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(batch, run, digest, fit, range(i, len(times), workers), reuse, held)
                for i in range(workers)]
        # Check both the old intervals and interleaved probes with their original
        # floor witnesses. Every sampled world and sole row is identical above.
        grip = source if held is None else source.grip
        gait = gait_review(grip.context, grip.clip, grip.data)
        rows = [None] * len(times)
        for i, job in enumerate(jobs):
            rows[i::workers] = job.result()
    result = verdict(rows, times)
    schema = 'fms-carry-leg-audit/1'
    if held is not None:
        result.update(whole_verdict(rows))
        schema = 'fms-carry-upper-audit/1'
    require(sorted(result['original_failure_times_s']) == gait['prior_retention']['failed_times_s'],
            'Unexpected change to grip veto')
    start, end = clip.world(0.), clip.world(clip.duration)
    root = clip.by_name['root']
    travel = point(end, root) - point(start, root)
    seam = float(norm(posed_vertices(data, end) - travel - posed_vertices(data, start)).max())
    support = (gait['support_pass'] and result['floor_m'] >= -FLOOR_BAND_M and seam < TOLERANCE_M
               and np.allclose(travel, [0., 0., source.context.stride.distance], atol=TOLERANCE_M, rtol=0))
    verify_file(dict(path='study.json', sha256=digest), folder)
    for file in read(folder / 'study.json')['files']:
        verify_file(file, folder)
    records = checked_consumers(folder, plan)
    write(output, dict(schema=schema, lane=source.context.lane, study_sha256=digest,
                       parent_contacts_sha256=CONTACTS[source.context.lane] if reuse else None,
                       verifier=fingerprint(Path(__file__)), consumers=[fingerprint(folder / p, folder)
                                                                        for p in records],
                       support_pass=bool(support), support=gait['support'], relative_seam_m=seam,
                       travel_m=travel.tolist(), rows=rows, **result, **BLOCKS))
    print(run, 'BLOCKED', shape_summary(result, rows), 'support', support,
          'crossings clear', result['crossings_clear'], 'registered', result['registered_pass'],
          'transfer', result['grip_transfer_pass'], 'qualification', sha(output))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--fit', required=True)
    parser.add_argument('--held', nargs=2, metavar=('LEG_RUN', 'UPPER_FIT'),
                        help='Check the held upper study against this leg export and the original grip')
    parser.add_argument('--workers', type=int, choices=range(1, 9), default=1)
    parser.add_argument('--reuse-fixed-arms', action='store_true',
                        help='Require pinned parent contacts and identical arms, remeasure pads and moving skin')
    args = parser.parse_args()
    audit(args.run, args.study_sha256, args.fit, args.workers, args.reuse_fixed_arms, args.held)
    raise SystemExit(2)
