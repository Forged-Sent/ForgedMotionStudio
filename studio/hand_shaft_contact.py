"""Sample welded pad patches against the finite, exposed triangles of a shaft."""

from dataclasses import dataclass

import numpy as np

from hand_contact_geometry import _point_triangle
from hand_equipment_grip import proper
from hand_index_feasibility import pad_witness
from hand_rigid_placement import connected_contact_faces, extrusion, triangle_normals
from hand_transverse_grip import CONTACT_BANDS


MINIMUM_PATCH_FACES = 3
MAXIMUM_NORMAL_DOT = -.5
DISTANCE_TIE_M = 1e-10


@dataclass(frozen=True)
class ShaftWall:
    """Original wall triangles and their IDs, with the two inner head planes."""

    faces: np.ndarray
    ids: np.ndarray
    normals: np.ndarray
    exposed_x_m: tuple[float, float]

    @classmethod
    def from_grip(cls, shaft):
        faces = shaft.faces[shaft.shaft_ids]
        normals, _ = triangle_normals(faces)
        if np.any(abs(normals[:, 0]) >= 1e-6) or np.any(np.sum(faces.mean(axis=1) * normals, axis=1) <= 0.):
            raise ValueError('The shaft must have outward-wound axial wall facets')
        negative, _, positive = map(extrusion, shaft.parts)
        return cls(faces, shaft.shaft_ids, normals, (negative['right'], positive['left']))

    def nearest(self, samples, pad_normals):
        """Return finite triangle projections, choosing an opposing normal only at ties."""
        points = samples.reshape(-1, 3)
        normals = np.repeat(pad_normals, samples.shape[1], axis=0)
        count = len(self.faces)
        projections, faces, gaps = [], [], []
        for start in range(0, len(points), 512):
            block = points[start:start + 512]
            paired = _point_triangle(np.repeat(block, count, axis=0), np.tile(self.faces, (len(block), 1, 1)))
            paired = paired.reshape(len(block), count, 3)
            distances = np.linalg.norm(block[:, None] - paired, axis=2)
            ties = distances <= distances.min(axis=1, keepdims=True) + DISTANCE_TIE_M
            dots = normals[start:start + len(block)] @ self.normals.T
            chosen = np.where(ties, dots, np.inf).argmin(axis=1)
            index = np.arange(len(block))
            projections.append(paired[index, chosen])
            faces.append(chosen)
            gaps.append(distances[index, chosen])
        return (np.concatenate(projections).reshape(samples.shape),
                np.concatenate(faces).reshape(samples.shape[:2]), np.concatenate(gaps).reshape(samples.shape[:2]))

    def patch(self, local, triangles, face_ids, weld, band):
        """Require three unique edge-connected faces with four qualifying samples each."""
        faces = triangles[face_ids]
        welded = np.sort(weld[faces], axis=1)
        _, unique = np.unique(welded, axis=0, return_index=True)
        distinct = welded[unique]
        keep = np.sort(unique[(np.diff(distinct, axis=1) > 0).all(axis=1)])
        if not len(keep):
            raise ValueError('The pad has no nondegenerate welded faces')
        faces, face_ids = faces[keep], face_ids[keep]
        tissue = local[faces]
        normals, areas = triangle_normals(tissue)
        samples = np.concatenate((tissue, tissue.mean(axis=1, keepdims=True)), axis=1)
        projected, facets, gap = self.nearest(samples, normals)
        dots = np.einsum('vi,vsi->vs', normals, self.normals[facets])
        low, high = self.exposed_x_m
        exposed = ((low < samples[..., 0]) & (samples[..., 0] < high) &
                   (low < projected[..., 0]) & (projected[..., 0] < high))
        qualifies = ((gap <= band) & (dots <= MAXIMUM_NORMAL_DOT) & exposed).all(axis=1)
        groups = connected_contact_faces(faces, weld, qualifies)
        largest = np.asarray(groups[0] if groups else [], dtype=int)

        def witness(values):
            i, sample = np.unravel_index(values.argmin(), values.shape)
            i = largest[i]
            j = facets[i, sample]
            return dict(hand_face_index=int(face_ids[i]), face_sample_index=int(sample),
                        equipment_face_index=int(self.ids[j]), hand_point=samples[i, sample].tolist(),
                        equipment_point=projected[i, sample].tolist(), hand_normal=normals[i].tolist(),
                        equipment_normal=self.normals[j].tolist(), normal_dot=float(dots[i, sample]),
                        gap_m=float(gap[i, sample]))

        return dict(passed=len(largest) >= MINIMUM_PATCH_FACES, band_m=band,
                    patch_faces=face_ids[largest].tolist(), patch_area_m2=float(areas[largest].sum()),
                    closest=pad_witness(local, triangles, face_ids[largest] if len(largest) else face_ids,
                                        self.faces, self.ids),
                    nearest_sample=witness(gap[largest]) if len(largest) else None,
                    farthest_sample=witness(-gap[largest]) if len(largest) else None,
                    least_opposed_sample=witness(-dots[largest]) if len(largest) else None)

    def pads(self, points, regions, world_from_equipment):
        """Use deformed skin geometry in the actual equipment's local frame."""
        pose = proper(world_from_equipment)
        local = (points - pose[:3, 3]) @ pose[:3, :3]
        return {name: self.patch(local, regions.tri, regions.pads[name], regions.weld, band)
                for name, band in CONTACT_BANDS.items()}
