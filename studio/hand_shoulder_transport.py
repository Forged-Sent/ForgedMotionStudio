"""Transport a sealed arm surface through a shoulder-only rotation."""

import numpy as np
from scipy.optimize import minimize
from scipy.sparse.csgraph import dijkstra
from scipy.spatial.transform import Rotation

from athlete_curl_diagnostic import point, subtree
from athlete_shoulder_transition import ShoulderTransition, diffuse, rest_graph
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_fold import ElbowFoldRelaxation, MAX_ITERATIONS
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles
from hand_grip_transport import skin_groups


class ShoulderTransport:
    """Distribute the new rotation at the welded boundary to the fixed body."""

    def __init__(self, clip, skin, rig, axis_world, degrees):
        self.node = clip.by_name[f'upperarm01.{rig.side}']
        parent = clip.parent[self.node]
        ancestor = parent
        while ancestor is not None:
            if ancestor in clip.tracks:
                raise ValueError('Shoulder transport needs a fixed parent frame')
            ancestor = clip.parent.get(ancestor)
        world = clip.world(0.)
        self.rotation = Rotation.from_rotvec(np.deg2rad(degrees) * axis_world)
        parent_rotation = Rotation.from_matrix(np.asarray(world[parent])[:3, :3])
        self.local_turn = parent_rotation.inv() * self.rotation * parent_rotation
        self.pivot = point(world, self.node)
        self.turn = np.eye(4)
        self.turn[:3, :3] = self.rotation.as_matrix()
        self.turn[:3, 3] = self.pivot - self.rotation.apply(self.pivot)
        self.moving = subtree(clip, self.node)

        collar = ShoulderTransition(clip, skin, rig.side)
        self.rest, self.tri, self.weld = collar.rest, collar.triangles, collar.weld
        self.first = np.unique(self.weld, return_index=True)[1]
        attrs = skin['attributes']
        indices, weights = np.asarray(skin['joints'])[attrs['JOINTS_0']], attrs['WEIGHTS_0']
        affected = np.isin(indices, sorted(self.moving)) & (weights > 0.)
        fixed_faces, _, self.mixed_faces = skin_groups(self.tri, indices, weights, self.moving)
        self.fixed_faces = fixed_faces
        self.fixed = ~affected.any(axis=1)
        self.rigid = (affected | (weights == 0.)).all(axis=1)
        distal = subtree(clip, clip.by_name[rig.arm[1]])
        distal_rows = (np.isin(indices, sorted(distal)) & (weights > 0.)).any(axis=1)
        distal_welds = np.unique(self.weld[distal_rows])
        laplacian, graph, area = rest_graph(self.rest[self.first], self.weld[self.tri])

        # The shoulder seam includes a few shared spine weights across the
        # midline. Counteract their motion and pin the skin above the neck base.
        bind = np.linalg.inv(skin['ibm'].astype(float))
        opposite = 'L' if rig.side == 'R' else 'R'
        near, far, neck = (bind[skin['names'].index(name), :3, 3]
                           for name in (f'upperarm01.{rig.side}', f'upperarm01.{opposite}', 'neck01'))
        rest_welds = self.rest[self.first]
        other_side = (rest_welds - (near + far) / 2.) @ (near - far) <= 1e-8
        protected = other_side | (rest_welds[:, 1] >= neck[1])
        pinned_welds = np.intersect1d(np.flatnonzero(protected), self.weld[affected.any(axis=1)])
        self.pinned = np.isin(self.weld, pinned_welds)

        # Follow the entire moved/fixed boundary, including proximal mixed
        # skin outside the original corrective collar. Exclude distal welds
        # and the opposite body side and upper neck.
        seeds = np.unique(self.weld[self.tri[self.mixed_faces]])
        radius = .1 * collar.details['bind_segment_m']
        distance = dijkstra(graph, directed=False, indices=seeds, limit=radius, min_only=True)
        selected = np.flatnonzero((distance < radius) & (area > 0.))
        selected = np.union1d(selected, self.weld[collar.mobile])
        self.selected = np.setdiff1d(selected[~protected[selected]], distal_welds)
        if not len(self.selected):
            raise ValueError('Missing shoulder transport surface')
        self.mobile = np.isin(self.weld, self.selected)
        self.corrected = self.mobile | self.pinned
        self.rigid &= ~self.corrected
        self.fixed &= ~self.corrected
        self.rim = np.searchsorted(self.selected, self.weld[self.mobile])
        mass = np.sum(weights * affected, axis=1)
        gain = diffuse(laplacian, area, mass[self.first, None].astype(float), self.selected,
                       .24 * collar.details['bind_segment_m'])[:, 0]
        self.partial = Rotation.from_rotvec(np.deg2rad(degrees) * gain[:, None] * axis_world)
        affected = ~self.fixed
        self.incident_faces = np.flatnonzero(affected[self.tri].any(axis=1))
        self.collar_faces = np.union1d(np.flatnonzero(self.mobile[self.tri].any(axis=1)), self.mixed_faces)
        self.fixed_faces = np.setdiff1d(self.fixed_faces, self.collar_faces)
        self.strain = prepare_deformation(self.rest, self.tri[self.collar_faces], np.ones(len(self.rest), bool))
        self.solver = ElbowFoldRelaxation(self, self.rest)
        self.details = dict(radius_m=radius, welds=len(self.selected), position_rows=int(self.mobile.sum()),
                            pinned_mixed_rows=int(self.pinned.sum()))

    def world(self, world):
        """Describe the exact transform that the replaced shoulder track should produce."""
        return {node: self.turn @ matrix if node in self.moving else np.asarray(matrix)
                for node, matrix in world.items()}

    def fit(self, source, raw, uncorrected):
        """Distribute shoulder strain and retain both inherited fold references."""
        rows = self.first[self.selected]
        seed = raw.copy()
        seed[self.pinned] = source[self.pinned]
        carry = self.partial.apply(source[rows] - self.pivot) + self.pivot - raw[rows]
        seed[self.mobile] += carry[self.rim]
        solver = self.solver
        initial, limit = solver.coordinates(source, seed)
        _, original_limit = solver.coordinates(uncorrected, seed)
        result = minimize(solver.loss, np.zeros(3 * solver.mobile.sum()),
                          args=(initial, np.minimum(limit, original_limit)), jac=True, method='L-BFGS-B',
                          options=dict(maxiter=MAX_ITERATIONS, maxcor=12, ftol=1e-10, gtol=1e-7))
        solver.check_result(result)
        delta = np.zeros((len(self.first), 3))
        delta[solver.welds[solver.mobile]] = result.x.reshape(-1, 3) * solver.scale
        return seed + delta[self.weld], dict(iterations=int(result.nit), converged=bool(result.success))

    def measure(self, source, posed, uncorrected):
        """Read fold changes against the sealed and original shoulder surfaces."""
        pairs = self.solver.fold_pairs
        old, new, original = (fold_angles(points, self.tri, pairs) for points in (source, posed, uncorrected))
        added = new - old
        inherited = new - original
        strain = measure_deformation(posed, self.strain)
        return dict(strain=strain, sealed_added_deg=float(added.max()), sealed_faces=pairs[added.argmax()].tolist(),
                    original_added_deg=float(inherited.max()), original_faces=pairs[inherited.argmax()].tolist(),
                    passed=bool(strain['passed'] and max(added.max(), inherited.max()) <= MAX_FOLD_INCREASE_DEG))
