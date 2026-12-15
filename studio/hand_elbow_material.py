"""Offline MPFB elbow surface using material coordinates of the bent bind."""

import numpy as np
from scipy.sparse.csgraph import dijkstra
from scipy.spatial.transform import Rotation

from athlete_shoulder_transition import rest_graph
from hand_cycle_validate import prepare_deformation
from hand_deformation_lab import unit
from hand_grip_transport import skin_groups
from hand_influences import subtree


def ramp(value):
    value = np.clip(value, 0., 1.)
    return value**2 * (3. - 2. * value)


def arc_centres(proximal, axis, width, angle, fraction, extension):
    """A tangent circular centreline continued along its two bone rays."""
    radius = width / np.tan(.5 * angle)
    theta = fraction * angle
    frames = Rotation.from_rotvec(theta[:, None] * axis)
    centre = ((radius * np.sin(theta) - width)[:, None] * proximal
              + (2. * radius * np.sin(.5 * theta)**2)[:, None] * np.cross(axis, proximal)
              + extension[:, None] * frames.apply(proximal))
    return centre, frames


class ElbowMaterial:
    """Independent elbow reference with the original joint and weight arrays."""

    def __init__(self, clip, skin, chain, protected):
        self.tri = skin['tri']
        attributes = skin['attributes']
        rest = attributes['POSITION'].astype(float)
        _, self.first, self.weld = np.unique(np.round(rest, 7), axis=0, return_index=True, return_inverse=True)
        self.joint_slots = [skin['names'].index(name) for name in chain]
        self.joint_nodes = [skin['joints'][slot] for slot in self.joint_slots]
        if [clip.parent[node] for node in self.joint_nodes[1:]] != self.joint_nodes[:-1]:
            raise ValueError('Expected a direct proximal, elbow and forearm chain')
        self.binds = skin['ibm'][self.joint_slots].astype(float)
        upper, self.pivot, forearm = np.linalg.inv(self.binds)[:, :3, 3]
        self.proximal = unit(self.pivot - upper)
        forearm_length = np.linalg.norm(forearm - self.pivot)
        self.distal = unit(forearm - self.pivot)
        bend = np.cross(self.proximal, self.distal)
        self.rest_axis = unit(bend)
        self.rest_angle = float(np.arctan2(np.linalg.norm(bend), self.proximal @ self.distal))
        self.rest_swing = Rotation.from_rotvec(self.rest_axis * self.rest_angle)
        self.rest_inward = np.cross(self.rest_axis, self.proximal)
        self.width = float(.73 * forearm_length)
        self.rest_radius = self.width / np.tan(self.rest_angle / 2.)

        welded_rest = rest[self.first]
        raw = welded_rest - self.pivot
        from_centre = raw + self.width * self.proximal - self.rest_radius * self.rest_inward
        theta = np.arctan2(from_centre @ self.proximal, -from_centre @ self.rest_inward)
        fraction = np.clip(theta / self.rest_angle, 0., 1.)
        extension = np.where(fraction == 0., raw @ self.proximal + self.width,
                             np.where(fraction == 1., raw @ self.distal - self.width, 0.))
        fade = np.where(fraction == 0., .48, .25) * forearm_length
        weights = attributes['WEIGHTS_0']
        slots = attributes['JOINTS_0']
        pair_mass = (weights * np.isin(slots, self.joint_slots[:2])).sum(axis=1)
        blend = (1. - ramp(abs(extension) / fade)) * ramp((pair_mass[self.first] - .35) / .45)
        pinned = np.unique(self.weld[protected])
        if len(pinned):
            _, graph, _ = rest_graph(welded_rest, self.weld[self.tri])
            fade_distance = .22 * forearm_length
            distance = dijkstra(graph, directed=False, indices=pinned, limit=fade_distance, min_only=True)
            blend *= ramp(distance / fade_distance)
        self.selected = np.flatnonzero(blend > 0.)
        if not len(self.selected):
            raise ValueError('The protected collar leaves no welded elbow support')
        self.blend = blend
        self.mobile = (blend > 0.)[self.weld]
        self.surface_blend = blend[self.weld]
        self.incident_faces = np.flatnonzero(self.mobile[self.tri].any(axis=1))
        self.fraction, self.extension = (values[self.selected] for values in (fraction, extension))
        centre, frames = arc_centres(self.proximal, self.rest_axis, self.width, self.rest_angle,
                                     self.fraction, self.extension)
        cross_section = frames.inv().apply(raw[self.selected] - centre)
        self.radial = cross_section @ self.rest_inward
        self.lateral = cross_section @ self.rest_axis

        joints = np.asarray(skin['joints'])[slots]
        self.strain = {}
        for label, hinge in zip(('elbow', 'forearm'), self.joint_nodes[1:], strict=True):
            _, _, faces = skin_groups(self.tri, joints, weights, subtree(hinge, clip.parent))
            self.strain[label] = prepare_deformation(rest, self.tri[faces], np.ones(len(rest), bool))
        self.strain['elbow_support'] = prepare_deformation(
            rest, self.tri[self.incident_faces], np.ones(len(rest), bool))
        edges = np.unique(np.sort(self.weld[self.strain['elbow_support'][0]], axis=1), axis=0)
        self.lengths = np.linalg.norm(welded_rest[edges[:, 1]] - welded_rest[edges[:, 0]], axis=1)
        self.vertices, indices = np.unique(edges.ravel(), return_inverse=True)
        self.edges = indices.reshape(edges.shape)
        self.degree = np.bincount(indices)[:, None]
        self.mobility = blend[self.vertices]**2
        mass = self.mobility[self.edges]
        total = mass.sum(axis=1, keepdims=True)
        self.share = np.divide(mass, total, out=np.zeros_like(mass), where=total > 0.)

    def reference(self, world, before):
        """Move whole cross-sections to open the inner bend and distribute twist."""
        parent, lower = [world[joint] @ bind for joint, bind in zip(self.joint_nodes[:2], self.binds[:2], strict=True)]
        relative = np.linalg.solve(parent, lower)
        rotation = relative[:3, :3]
        if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-5, rtol=0.)
                or abs(np.linalg.det(rotation) - 1.) > 1e-5
                or np.linalg.norm(rotation @ self.pivot + relative[:3, 3] - self.pivot) > 1e-6):
            raise ValueError('Elbow material requires a rigid turn about its bound pivot')
        flexion = Rotation.from_matrix(rotation)
        aimed = flexion.apply(self.distal)
        bend = np.cross(self.proximal, aimed)
        angle = float(np.arctan2(np.linalg.norm(bend), self.proximal @ aimed))
        activation = float(ramp((angle - np.deg2rad(55.)) / np.deg2rad(20.)))
        if activation == 0.:
            return before, activation
        axis = unit(bend)
        swing = Rotation.from_rotvec(angle * axis)
        twist = (swing.inv() * flexion * self.rest_swing).as_rotvec() @ self.proximal
        radius = self.width / np.tan(angle / 2.)
        # The arc-length ratio at inward distance r is
        # (radius - r) * angle / ((rest_radius - r) * rest_angle).
        # Translate whole sections instead of collapsing their inward vertices.
        inside_limit = radius - .56 * (self.rest_radius - self.radial) * self.rest_angle / angle
        shift = np.clip(np.max(self.radial - inside_limit), 0., .052)
        radial = self.radial - shift * np.sin(np.pi * self.fraction)**.7
        section = radial[:, None] * self.rest_inward + self.lateral[:, None] * self.rest_axis
        section_twist = Rotation.from_rotvec((twist * ramp(self.fraction))[:, None] * self.proximal)
        centre, frames = arc_centres(self.proximal, axis, self.width, angle, self.fraction, self.extension)
        posed = self.pivot + centre + frames.apply(section_twist.apply(section))
        target = posed @ parent[:3, :3].T + parent[:3, 3]
        delta = np.zeros((len(self.first), 3))
        rows = self.selected
        delta[rows] = (target - before[self.first[rows]]) * (self.blend[rows] * activation)[:, None]
        return before + delta[self.weld], activation

    def relax(self, reference):
        """Distribute remaining edge compression over a welded, pinned neighborhood."""
        original = reference[self.first[self.vertices]]
        points = original.copy()
        a, b = self.edges.T
        for _ in range(700):
            vector = points[b] - points[a]
            length = np.linalg.norm(vector, axis=1)
            target = np.clip(length, .66 * self.lengths, 1.85 * self.lengths)
            error = np.divide(target - length, length, out=np.zeros_like(length), where=length > 1e-11)
            displacement = error[:, None] * vector
            change = points - original
            smooth = .065 * (change[b] - change[a])
            left = smooth - self.share[:, :1] * displacement
            right = -smooth + self.share[:, 1:] * displacement
            total = np.stack([np.bincount(a, left[:, axis], minlength=len(points))
                              + np.bincount(b, right[:, axis], minlength=len(points)) for axis in range(3)], axis=1)
            points += self.mobility[:, None] * total / self.degree
        delta = np.zeros((len(self.first), 3))
        delta[self.vertices] = points - original
        return reference + delta[self.weld]
