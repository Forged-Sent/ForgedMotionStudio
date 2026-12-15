"""Check the actual decoded hand surface and the retained control tracks."""
import numpy as np

from hand_capabilities_validate import POSITION_TOLERANCE_M, preservation
from hand_collision_candidates import grouped_pairs
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_lab_validate import self_crossings
from hand_palm_closure import distribution
from hand_thumb_export import channel_key, matrix_at, weights_at
from hand_thumb_opposition import REVIEW_TIMES, thumb_amount
from head_support_validate import point_triangle_distances
from heatsy_gltf import accessor


def verify_tracks(control, raw, candidate, rig):
    """Only replace thumb rotation samplers and append seambound skin-space shapes."""
    preservation(raw.data, control.data)
    kept = preservation(candidate.data, control.data)
    if not raw.b.startswith(control.b) and not raw.b.startswith(rig.clip.b):
        raise ValueError('The original binary was not carried into the raw export')
    if not candidate.b.startswith(raw.b):
        raise ValueError('The skeletal derivative binary was not carried into the correction')
    for entry in (raw, candidate):
        if entry.g['nodes'] != control.g['nodes']:
            raise ValueError('Node definitions changed')
        np.testing.assert_array_equal(entry.times, control.times)
        np.testing.assert_array_equal(entry.values[:, :control.values.shape[1]], control.values)
    moving = {(node, 'rotation') for node in rig.nodes}
    source_anim, raw_anim, candidate_anim = [clip.g['animations'][0] for clip in (control, raw, candidate)]
    if source_anim['channels'] != raw_anim['channels'] or raw_anim['channels'] != candidate_anim['channels']:
        raise ValueError('The animation channel routing changed')
    maximum_quaternion_step = 0.
    for channel in raw_anim['channels']:
        key = channel_key(channel)
        index = channel['sampler']
        old, new, final = [anim['samplers'][index] for anim in (source_anim, raw_anim, candidate_anim)]
        if key not in moving:
            if (old != new and not same_accessor(control, raw, old, new) or key[1] != 'weights' and new != final):
                raise ValueError(f'Unrelated sampler changed: {key}')
            continue
        if new != final:
            raise ValueError('Correction changed a thumb rotation')
        rotations = accessor(raw.g, raw.b, new['output']).astype(float)
        lengths = np.linalg.norm(rotations, axis=1)
        if not np.isfinite(lengths).all() or np.max(np.abs(lengths-1.)) > 1e-6:
            raise ValueError('Invalid exported thumb quaternion')
        directions = rotations / lengths[:, None]
        steps = np.einsum('ij,ij->i', directions[1:], directions[:-1])
        if np.any(steps <= 0.) or not np.array_equal(rotations[0], rotations[-1]):
            raise ValueError('Discontinuous or nonclosing thumb rotation')
        maximum_quaternion_step = max(maximum_quaternion_step, float(np.rad2deg(2*np.max(np.arccos(np.clip(steps, -1., 1.))))))
    return dict(**kept, nonthumb_tracks_exact=True, original_morph_coefficients_exact=True,
                maximum_thumb_key_step_degrees=maximum_quaternion_step)


def same_accessor(control, raw, old, new):
    """Static trials retain identical data even if their accessors were appended separately."""
    return all(np.array_equal(accessor(control.g, control.b, old[key]), accessor(raw.g, raw.b, new[key]))
               for key in ('input', 'output')) and old.get('interpolation', 'LINEAR') == new.get('interpolation', 'LINEAR')


class OppositionChecks:
    def __init__(self, rig, wrist_vertices):
        self.rig = rig
        movable = rig.affected.copy()
        movable[wrist_vertices] = True
        self.frozen = ~movable
        self.pads = np.concatenate(list(rig.diagnostic.pads.values()) + list(rig.diagnostic.tips.values()))
        groups, first, count = np.unique(rig.weld, return_index=True, return_counts=True)
        split_groups = np.intersect1d(groups[count > 1], np.unique(rig.weld[movable]))
        self.seam_copies = np.flatnonzero(np.isin(rig.weld, split_groups))
        self.seam_anchors = first[rig.weld[self.seam_copies]]
        self.wrist_prepared = prepare_deformation(rig.rest, rig.tri, rig.regions['wrist_boundary'])
        self.thumb_normal_ids = np.unique(np.r_[rig.pad, rig.tip, np.flatnonzero(rig.web), wrist_vertices])
        self.clearance = {}
        for digit in (2, 3, 4, 5):
            chain = [i for i, name in enumerate(rig.data['names']) if name.startswith(f'finger{digit}-') and name.endswith('.L')]
            owned = np.sum(rig.attrs['WEIGHTS_0'] * np.isin(rig.attrs['JOINTS_0'], chain), axis=1) > .95
            self.clearance[str(digit)] = np.flatnonzero(np.all(owned[rig.tri], axis=1))
        palm = rig.diagnostic.palm_faces
        self.clearance['palm'] = palm[~np.any(rig.regions['thumb'][rig.tri[palm]], axis=1)]

    def geometry(self, before, after, collision, *, original_collision=False):
        rig = self.rig
        hand = measure_deformation(after, rig.edge_prepared)
        web = measure_deformation(after, rig.web_prepared)
        wrist = measure_deformation(after, self.wrist_prepared)
        delta = after - before
        outside_error = float(np.abs(delta[rig.outside]).max())
        frozen_exact = bool(np.array_equal(before[self.frozen], after[self.frozen]))
        pads_exact = bool(np.array_equal(before[self.pads], after[self.pads]))
        seam = float(np.abs(delta[self.seam_copies] - delta[self.seam_anchors]).max(initial=0.))
        cross = None
        if collision:
            cross = self_crossings(after, rig.faces, rig.weld, broad_phase=grouped_pairs)
            if original_collision:
                old = self_crossings(after, rig.faces, rig.weld)
                if (cross['proper'], cross['margin']) != (old['proper'], old['margin']):
                    raise ValueError('Grouped and original proper-intersection counts differ')
        passed = bool(hand['passed'] and web['passed'] and wrist['passed'] and frozen_exact and pads_exact
                      and outside_error < POSITION_TOLERANCE_M and seam < POSITION_TOLERANCE_M
                      and (cross is None or not cross['proper'] and not cross['margin']))
        return dict(hand=hand, web=web, wrist=wrist, crossings=cross, outside_m=outside_error,
                    frozen_exact=frozen_exact, pads_exact=pads_exact, max_added_seam_m=seam, passed=passed)

    def contacts(self, points):
        rig = self.rig
        normals, face_normals = rig.diagnostic.normals(points)
        metrics = {}
        for name, triangle_ids in self.clearance.items():
            triangles = points[rig.tri[triangle_ids]]
            distances = point_triangle_distances(points[rig.pad], triangles)
            nearest = distances.argmin(axis=1)
            close_faces = face_normals[triangle_ids[nearest]]
            metrics[name] = dict(pad_gap_mm=distribution(distances[np.arange(len(rig.pad)), nearest]*1000.),
                                 normal_dot=distribution(np.einsum('ij,ij->i', normals[rig.pad], close_faces)))
        return dict(thumb=metrics, fingertip_palm=rig.diagnostic.contact(points),
                    thumb_pad_mm=rig.in_hand_frame(points[rig.pad].mean(axis=0)).tolist(),
                    thumb_tip_mm=rig.in_hand_frame(points[rig.tip].mean(axis=0)).tolist())

    def normals(self, clip, points, time):
        rig = self.rig
        ids = self.thumb_normal_ids
        n = clip.data['attributes']['NORMAL'][ids].astype(float)
        mesh_node = next(node for node in clip.g['nodes'] if 'skin' in node)
        primitive = clip.g['meshes'][mesh_node['mesh']]['primitives'][0]
        for amount, target in zip(weights_at(clip, time), primitive['targets']):
            if amount and 'NORMAL' in target:
                n += amount*accessor(clip.g, clip.b, target['NORMAL'])[ids]
        transported = np.einsum('nij,nj->ni', matrix_at(clip, ids, time), n)
        length = np.linalg.norm(transported, axis=1)
        if not np.isfinite(length).all() or np.any(length < 1e-12):
            raise ValueError('Invalid transported thumb normal')
        geometric, _ = rig.diagnostic.normals(points)
        dot = np.einsum('ij,ij->i', transported/length[:, None], geometric[ids])
        return dict(time=time, minimum_geometric_dot=float(dot.min()), fifth_percentile=float(np.quantile(dot, .05)),
                    reversed_vertices=ids[dot <= 0.].tolist(), compared=len(ids))


def screen(control, candidate, checks, isolated, *, dense_times=None):
    if dense_times is not None:
        times = dense_times
    elif isolated:
        times = [0., 3., 6.]
    else:
        times = np.linspace(0., 6., 361)
    failures, count, proper, margin = [], 0, 0, 0
    minimum, maximum = 1., 1.
    min_web, max_web = 1., 1.
    outside, seam = 0., 0.
    for index, value in enumerate(times):
        time = float(value)
        collisions = dense_times is not None or isolated or index % 3 == 0
        old_collision = dense_times is not None and (index % 120 == 0 or index == len(times)-1)
        report = checks.geometry(control.posed(time), candidate.posed(time), collisions, original_collision=old_collision)
        minimum = min(minimum, report['hand']['minimum'])
        maximum = max(maximum, report['hand']['maximum'])
        min_web = min(min_web, report['web']['minimum'])
        max_web = max(max_web, report['web']['maximum'])
        outside = max(outside, report['outside_m'])
        seam = max(seam, report['max_added_seam_m'])
        if collisions:
            count += 1
            proper += report['crossings']['proper']
            margin += report['crossings']['margin']
        if not report['passed']:
            failures.append(dict(time=time, **report))
        if dense_times is not None and (index % 360 == 0 or index == len(times)-1):
            print(f'{index+1}/{len(times)} phases, {len(failures)} failures', flush=True)
    loop_exact = bool(np.array_equal(candidate.posed(0.), candidate.posed(6.)))
    return dict(samples=len(times), collision_samples=count, minimum_edge=minimum, maximum_edge=maximum,
                web_minimum_edge=min_web, web_maximum_edge=max_web, maximum_outside_m=outside,
                maximum_added_seam_m=seam, proper_crossings=proper, margin_crossings=margin,
                failures=failures, exact_loop=loop_exact, passed=bool(not failures and loop_exact))


def compare_reference(raw, rig, degrees, isolated):
    times = [0., 3., 6.] if isolated else [*REVIEW_TIMES, 3.648, 4.3, 6.]
    error = 0.
    for time in times:
        old_time = 0. if isolated else time
        amount = 1. if isolated else thumb_amount(time)
        expected = rig.frame(old_time).posed(degrees, amount)
        error = max(error, float(np.max(np.linalg.norm(raw.posed(time) - expected, axis=1))))
    return dict(phases=times, maximum_error_m=error, passed=error < POSITION_TOLERANCE_M)
