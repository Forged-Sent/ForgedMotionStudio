"""Offline strain projection that preserves the direction of welded skin folds."""

import numpy as np

from hand_index_pad_corrective import unique_edges


def disjoint_batches(elements):
    """Group constraints that can update their vertices simultaneously."""
    batches = []
    remaining = list(range(len(elements)))
    while remaining:
        taken, batch, later = set(), [], []
        for index in remaining:
            vertices = elements[index].tolist()
            if taken.isdisjoint(vertices):
                batch.append(index)
                taken.update(vertices)
            else:
                later.append(index)
        batches.append(np.asarray(batch))
        remaining = later
    return batches


def unit_rows(vectors):
    length = np.linalg.norm(vectors, axis=1)
    if not np.isfinite(length).all() or np.any(length <= 1e-15):
        raise ValueError('Degenerate transported skin directions')
    return vectors / length[:, None], length


class OrientedPatch:
    """Preserve signed edge and face strain in a local skinned rest frame.

    The direction comes from the actual blended bind operators. An edge or
    triangle that has turned through its crease cannot pass by growing on the
    other side. The solver adds one displacement per weld, including seams.
    """

    def __init__(self, support, movable, *, edge_floor=.60, area_floor=.18):
        if (movable.shape != (len(support.rest),) or movable.dtype != bool or not movable.any()
                or not np.array_equal(movable, support.whole_welds(movable)[support.weld])
                or not .5 < edge_floor <= 1. or not .1 < area_floor <= 1.):
            raise ValueError('Expected complete movable welds and authoring margins')
        incident = support.tri[movable[support.tri].any(axis=1)]
        welds, index = np.unique(support.weld[incident], return_inverse=True)
        self.rows = support.first[welds]
        self.movable = movable[self.rows].astype(float)
        self.selected = np.flatnonzero(movable)
        self.remap = np.searchsorted(welds, support.weld[self.selected])
        faces = index.reshape(incident.shape)
        rest = support.rest[self.rows].astype(float)

        edges = unique_edges(faces)
        chords = rest[edges[:, 1]] - rest[edges[:, 0]]
        lengths = np.linalg.norm(chords, axis=1)
        keep = (lengths >= .0005) & (self.movable[edges].sum(axis=1) > 0)
        self.edges, self.chords, self.lengths = edges[keep], chords[keep], lengths[keep]
        self.edge_mobility = self.movable[self.edges]
        self.edge_denominator = self.edge_mobility.sum(axis=1)
        self.edge_batches = disjoint_batches(self.edges)

        points = rest[faces]
        first, second = points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]
        areas = np.linalg.norm(np.cross(first, second), axis=1)
        keep = areas > 2e-12
        self.faces = faces[keep]
        self.first, self.second, self.areas = first[keep], second[keep], areas[keep]
        self.face_mobility = self.movable[self.faces, None]
        self.face_batches = disjoint_batches(self.faces)
        self.edge_floor, self.area_floor = edge_floor, area_floor
        if not len(self.edges) or not len(self.faces):
            raise ValueError('No ordinary edges or nondegenerate faces in the skin patch')

    def project(self, posed, linear, *, iterations=160):
        """Return a bounded authoring candidate and the last projection movement."""
        point = posed[self.rows].copy()
        original = point.copy()
        linear = linear[self.rows]
        edge_map = linear[self.edges].mean(axis=1)
        directions, _ = unit_rows(np.einsum('eij,ej->ei', edge_map, self.chords))
        face_map = linear[self.faces].mean(axis=1)
        normals, _ = unit_rows(np.cross(np.einsum('fij,fj->fi', face_map, self.first),
                                        np.einsum('fij,fj->fi', face_map, self.second)))

        for iteration in range(iterations):
            worst = 0.
            for batch in self.edge_batches:
                a, b = self.edges[batch].T
                direction = directions[batch]
                chord = point[b] - point[a]
                signed = np.einsum('ei,ei->e', chord, direction)
                push = np.maximum(self.edge_floor * self.lengths[batch] - signed, 0.)
                extended = chord + push[:, None] * direction
                length = np.linalg.norm(extended, axis=1)
                pull = np.maximum(length - 1.85 * self.lengths[batch], 0.) / np.maximum(length, 1e-15)
                offset = (push[:, None] * direction - pull[:, None] * extended) / self.edge_denominator[batch, None]
                point[a] -= offset * self.edge_mobility[batch, :1]
                point[b] += offset * self.edge_mobility[batch, 1:]
                worst = max(worst, float(np.linalg.norm(offset, axis=1).max()))
            for batch in self.face_batches:
                x = point[self.faces[batch]]
                normal = normals[batch]
                signed = np.einsum('fi,fi->f', np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), normal)
                bad = signed < self.area_floor * self.areas[batch]
                if not bad.any():
                    continue
                faces = batch[bad]
                x = x[bad]
                opposite = x[:, [1, 2, 0]] - x[:, [2, 0, 1]]
                gradient = np.cross(opposite, normal[bad, None]) * self.face_mobility[faces]
                denominator = np.sum(gradient**2, axis=(1, 2))
                if np.any(denominator <= 1e-24):
                    raise ValueError('Skin fold has no usable movable area gradient')
                scale = (self.area_floor * self.areas[faces] - signed[bad]) / denominator
                offset = scale[:, None, None] * gradient
                point[self.faces[faces]] += offset
                worst = max(worst, float(np.linalg.norm(offset, axis=2).max()))
            if worst < 1e-8:
                break

        delta = point - original
        result = posed.copy()
        result[self.selected] += delta[self.remap]
        return result, dict(iterations=iteration + 1,
                            maximum_displacement_m=float(np.linalg.norm(delta, axis=1).max()),
                            remaining_projection_error_m=worst)
