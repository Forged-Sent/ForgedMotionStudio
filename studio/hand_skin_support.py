"""Rig-local support for unloaded MPFB wrist, thumb and finger deformation."""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import masks, trs
from hand_deformation_lab import unit
from hand_grip_rig import HandRig
from hand_grip_study import SkinRegions
from hand_index_pad_corrective import unique_edges


SIDES = ('L', 'R')
COORDINATES = (
    'wrist-flexion', 'wrist-deviation', 'thumb-opposition', 'thumb-mcp', 'thumb-ip',
    *(f'{digit}-{joint}' for digit in ('index', 'middle', 'ring', 'little')
      for joint in ('mcp', 'pip', 'dip')),
)


def rotation_axes(rig):
    """Derive signed local axes separately on each side of the actual skin."""
    up, normal, across = (rig.frame[name] for name in ('up', 'normal', 'across'))
    axes = [(rig.wrist, unit(np.cross(up, normal))), (rig.wrist, unit(np.cross(up, across)))]
    for label, chain in rig.chains.items():
        for joint, dofs in zip(chain, rig.fingers[label]['dofs'], strict=True):
            axis = np.asarray(dofs[-1]['axis'])
            if label == 'thumb' and joint == chain[0]:
                axis = unit(axis + .30 * np.asarray(dofs[1]['axis']))
            axes.append((joint, rig.joints[joint]['wrist_from_joint'][:3, :3].T @ axis))
    return axes


def rotations(clip, axes, degrees, time):
    """Add the pose to the input's fixed unloaded wrist and finger rotations."""
    vectors = {}
    for (joint, axis), angle in zip(axes, degrees, strict=True):
        node = clip.by_name[joint]
        vectors[node] = vectors.get(node, np.zeros(3)) + axis * np.deg2rad(angle)
    result = {}
    for node, vector in vectors.items():
        neutral = clip.local(node, time)[1]
        result[node] = ((Rotation.from_quat(neutral) * Rotation.from_rotvec(vector)).as_quat()
                        if np.any(vector) else np.asarray(neutral))
    return result


def posed_world(clip, replacement, time):
    """Evaluate the common input hierarchy with explicitly replaced rotations."""
    world = {}

    def visit(node):
        if node not in world:
            t, q, s = clip.local(node, time)
            local = np.asarray(trs(t, replacement.get(node, q), s))
            parent = clip.parent.get(node)
            world[node] = local if parent is None else visit(parent) @ local
        return world[node]

    for node in range(len(clip.nodes)):
        visit(node)
    return world


@dataclass
class SideSupport:
    axes: list
    regions: dict
    surface: np.ndarray
    mass: np.ndarray
    joint_slots: np.ndarray
    blend: np.ndarray
    projection: np.ndarray
    distal: np.ndarray
    palm: np.ndarray


class HandSkinSupport:
    """Keep original topology, bind transforms and skin joint slots."""

    def __init__(self, clip, skin):
        self.rest = skin['attributes']['POSITION']
        self.tri = skin['tri']
        self.joints, self.weights = (skin['attributes'][k] for k in ('JOINTS_0', 'WEIGHTS_0'))
        _, self.first, self.weld = np.unique(np.round(self.rest, 7), axis=0,
                                           return_index=True, return_inverse=True)
        self.count = np.bincount(self.weld)
        self.edges = unique_edges(self.weld[self.tri])
        self.sides = {side: self.describe(clip, skin, side) for side in SIDES}

    def whole_welds(self, mask):
        return np.bincount(self.weld, weights=mask, minlength=len(self.count)) == self.count

    def describe(self, clip, skin, side):
        rig = HandRig.from_skin(clip, skin, side)
        regions = masks(skin, side)
        surface = regions['hand'] | regions['wrist_boundary']
        mass = np.column_stack(list(rig.joint_mass.values()))
        joint_slots = np.full(len(skin['names']), -1, dtype=int)
        for slot, joint in enumerate(rig.joint_mass):
            joint_slots[skin['names'].index(joint)] = slot
        mixed = regions['wrist_boundary'] | regions['thumb_web']
        for ray, (digit, chain) in enumerate(rig.chains.items()):
            parent = rig.wrist if digit == 'thumb' else rig.metacarpals[ray-1]
            p, a, b, c = [rig.joint_mass[name] for name in (parent, *chain)]
            mixed |= (((p > .015) & (a+b+c > .015)) |
                      ((a > .015) & (b+c > .015)) | ((b > .015) & (c > .015)))

        patches = SkinRegions(skin, rig).pads
        palm = np.unique(self.tri[patches['palm']])
        pad_faces = np.concatenate([faces for name, faces in patches.items() if name != 'palm'])
        terminal_mass = sum(rig.joint_mass[chain[-1]] for chain in rig.chains.values())
        distal = np.union1d(self.tri[pad_faces], np.flatnonzero(terminal_mass > .955))
        blend = surface & mixed & (mass.sum(axis=1) > .999998)
        blend[np.r_[palm, distal]] = False

        # Two rings around existing mixed weights give the web room to move
        # while the actual distal pads and the end skin stay pinned.
        projection = surface & np.any((mass > .002) & (mass < .998), axis=1)
        for _ in range(2):
            projection[np.unique(self.tri[projection[self.tri].any(axis=1)])] = True
        projection &= surface
        projection[distal] = False
        projection &= self.whole_welds(projection)[self.weld]
        return SideSupport(rotation_axes(rig), regions, surface, mass, joint_slots, blend,
                           projection, distal, palm)

    def smoothed_weights(self):
        """Relax blend gradients on the rest mesh without adding an influence."""
        weights = self.weights.copy()
        report = {}
        for side, support in self.sides.items():
            mass = support.mass
            matching = np.max(abs(mass - mass[self.first][self.weld]), axis=1) < 1e-7
            owned = self.whole_welds(support.surface & matching & (mass.sum(axis=1) > .999998))
            a, b = self.edges[owned[self.edges].all(axis=1)].T
            d = np.linalg.norm(self.rest[self.first[a]] - self.rest[self.first[b]], axis=1)
            graph = coo_matrix((np.tile(1 / np.maximum(d, .0005), 2), (np.r_[a, b], np.r_[b, a])),
                               shape=(len(owned), len(owned))).tocsr()
            degree = np.asarray(graph.sum(axis=1)).ravel()
            groups = np.flatnonzero(owned & self.whole_welds(support.blend) & (degree > 0))
            if not len(groups):
                raise ValueError(f'Empty MPFB blend support on {side}')
            initial = mass[self.first].astype(float)
            field = initial.copy()
            base = initial[groups]
            active = base > 0
            total = base.sum(axis=1)[:, None]
            lower, upper = np.maximum(.001 * base, base - .16), base + .16
            for _ in range(8):
                average = (graph @ field)[groups] / degree[groups, None] * active
                average *= total / average.sum(axis=1)[:, None]
                update = np.clip(.35 * field[groups] + .65 * average, lower, upper) * active
                field[groups] = update * (total / update.sum(axis=1)[:, None])
            rows = np.flatnonzero(np.isin(self.weld, groups))
            slots = support.joint_slots[self.joints[rows]]
            if np.any((self.weights[rows] > 0) & (slots < 0)):
                raise ValueError('Cannot smooth a cross-hand or unrelated joint influence')
            weights[rows] = np.where(self.weights[rows] > 0, field[self.weld[rows, None], slots], 0.)
            delta = abs(weights[rows] - self.weights[rows])
            report[side] = dict(welds=len(groups), changed_rows=int(np.count_nonzero(delta.any(axis=1))),
                                maximum_weight_delta=float(delta.max()))
            if report[side]['maximum_weight_delta'] > .21:
                raise ValueError(f'Excessive weight change on {side}')
        if (not np.array_equal(weights > 0, self.weights > 0) or
                not np.isfinite(weights).all() or np.max(abs(weights.sum(axis=1) - 1.)) > 2e-7):
            raise ValueError('Weight support or normalization changed')
        return weights, report
