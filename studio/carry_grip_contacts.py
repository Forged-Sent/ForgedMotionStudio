"""Measure registered hand contacts independently on the reopened moving carry GLB."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from athlete_carry_grip_holdout import compare_patches
from athlete_carry_grip_station import SIDES, TOOL
from athlete_grip_reference import decode_static
from carry_geometry import TOLERANCE_M, clearance_lower_bound
from carry_grip_stride import BLOCKS, clocks, reopen, source
from hand_capabilities_validate import posed_vertices, sha
from hand_equipment_grip import proper
from hand_grip_study import SkinRegions, write_json
from hand_shaft_contact import ShaftWall


def pad_scores(pads):
    return {name: dict(passed=pad['passed'], faces=pad['patch_faces'], gap_m=pad['closest']['gap_m'],
                       worst_gap_m=pad['farthest_sample']['gap_m'] if pad['passed'] else None,
                       worst_dot=pad['least_opposed_sample']['normal_dot'] if pad['passed'] else None)
            for name, pad in pads.items()}


class GripReadback:
    """Independent finite-facet and solid checks, including the two specific wrist parents."""

    def __init__(self, path, context):
        self.context = context
        self.clip, self.data = reopen(path, context)
        self.shaft = context.fx.shaft
        self.wall = ShaftWall.from_grip(self.shaft)
        self.regions = {}
        self.reference = {}
        self.anchor = {}
        _, world, points = decode_static(context.donor.gltf, context.donor.blob)
        for side, grip in context.grips.items():
            name = TOOL[side]
            self.shaft.check_mesh(self.clip, name)
            if self.clip.parent[self.clip.by_name[name]] != self.clip.by_name[grip.rig.wrist]:
                raise ValueError('Equipment is not mounted on the corresponding wrist')
            regions = self.regions[side] = SkinRegions(context.fx.skin, grip.rig)
            pose = proper(world[context.donor.by_name[name]])
            pads = self.wall.pads(points, regions, pose)
            if not all(pad['passed'] for pad in pads.values()):
                raise ValueError('Frozen grip fails the finite wall gate')
            self.reference[side] = pads
            scope = context.fx.support.sides[side].surface
            self.anchor[side] = (points[scope] - pose[:3, 3]) @ pose[:3, :3]
        attr = self.data['attributes']
        slots = [i for i, name in enumerate(self.data['names'])
                 if name.startswith(('upperleg', 'lowerleg', 'foot.', 'toe'))]
        legs = (attr['WEIGHTS_0'] * np.isin(attr['JOINTS_0'], slots)).sum(axis=1) > .5
        tri = self.data['tri']
        self.leg_faces = tri[legs[tri].any(axis=1)]
        self.scope = np.logical_or.reduce([context.fx.support.sides[s].surface for s in SIDES])

    def side(self, side, t, before, after, world, old_world, changed):
        grip = self.context.grips[side]
        rig, regions = grip.rig, self.regions[side]
        wrist = self.clip.by_name[rig.wrist]
        tool = self.clip.by_name[TOOL[side]]
        if world[wrist] != old_world[wrist]:
            raise ValueError('The wrist moved relative to the pinned parent')
        hand, pose = proper(world[wrist]), proper(world[tool])
        error = float(np.max(abs(np.linalg.solve(hand, pose) - grip.fit['wrist_from_equipment'])))
        neutral = float(np.rad2deg((rig.wrist_rest.inv() * Rotation.from_quat(
            self.clip.local(wrist, t)[1])).magnitude()))
        inward = float((hand[:3, :3] @ rig.frame['normal'])[0] * (-1 if side == 'L' else 1))
        local = (after - pose[:3, 3]) @ pose[:3, :3]
        clearance = clearance_lower_bound(local[self.leg_faces], self.shaft.parts)
        scope = self.context.fx.support.sides[side].surface
        drift = float(np.linalg.norm(local[scope] - self.anchor[side], axis=1).max())
        original = self.wall.pads(before, regions, old_world[tool])
        pads = self.wall.pads(after, regions, pose)
        lost = compare_patches(self.reference[side], pads)
        # Keep both tests. Finite wall witnesses do not check solid entry, body
        # crossings, old analytic face IDs, or shape against the unbent MPFB bind.
        measured = self.shaft.inspect(after, regions, pose, grip.fit['expected_patch_faces'], changed & scope)
        held = all(pad['passed'] for pad in pads.values()) and not any(lost.values())
        mounted = error < TOLERANCE_M and neutral < .001 and inward > .8 and clearance > 0.
        return dict(before=pad_scores(original), after=pad_scores(pads), lost=lost,
                    mount_error=error, neutral_deg=neutral, inward=inward, leg_clearance_m=clearance,
                    hand_drift_m=drift, deformation=measured['deformation'], checks=measured['checks'],
                    equipment=measured['equipment'], incident=measured['incident_body_crossings'],
                    lost_analytic=measured['lost_seed_contact_faces'],
                    passed=bool(held and mounted and drift < TOLERANCE_M and measured['contact_pass']))

    def sample(self, time):
        world = self.clip.world(time)
        old_world = self.context.parent.world(time)
        after = posed_vertices(self.data, world)
        before = posed_vertices(self.context.fx.carry.data, old_world)
        changed = np.any(before != after, axis=1)
        if np.any(changed & ~self.scope):
            raise ValueError('Non-hand skin changed during transport')
        support = self.context.fx.support
        delta = after - before
        seam = float(np.linalg.norm(delta - delta[support.first][support.weld], axis=1).max())
        left, right = (proper(world[self.clip.by_name[TOOL[s]]]) for s in SIDES)
        pair = np.linalg.solve(left, right)
        separation = clearance_lower_bound(self.shaft.faces @ pair[:3, :3].T + pair[:3, 3], self.shaft.parts)
        sides = {s: self.side(s, time, before, after, world, old_world, changed) for s in SIDES}
        return dict(time_s=float(time), sides=sides, pair_clearance_m=separation, seam_m=seam,
                    passed=bool(seam < TOLERANCE_M and separation > 0. and all(r['passed'] for r in sides.values())))


def _sample_batch(path, lane, indices):
    context = source(lane)
    reader = GripReadback(path, context)
    times = np.concatenate(clocks(reader.clip))
    result = []
    for i in indices:
        row = reader.sample(times[i])
        result.append(row)
        if len(result) == 1 or len(result) % 5 == 0:
            print(lane, i, row['passed'], flush=True)
    return result


def measure(folder, lane, workers):
    """Each process reopens the exact derivative. Preserve sample order in the combined report."""
    if not 1 <= workers <= 8:
        raise ValueError('Expected one to eight workers')
    path = folder / 'carry.glb'
    digest = sha(path)
    context = source(lane)
    clip, _ = reopen(path, context)
    times = np.concatenate(clocks(clip))
    batches = [list(range(i, len(times), workers)) for i in range(workers)]
    if workers == 1:
        rows = _sample_batch(path, lane, batches[0])
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            jobs = [pool.submit(_sample_batch, path, lane, batch) for batch in batches]
            rows = [None] * len(times)
            for index, job in enumerate(jobs):
                rows[index::workers] = job.result()
    if [row['time_s'] for row in rows] != times.tolist() or digest != sha(path):
        raise ValueError('Contact sampling lost a time or the asset changed')
    report = dict(schema='fms-carry-grip-contacts/1', lane=lane, glb_sha256=digest,
                  reader_sha256=sha(Path(__file__)), samples=rows,
                  finite_and_solid_pass=all(row['passed'] for row in rows), **BLOCKS)
    write_json(folder / 'contacts.json', report)
    return report
