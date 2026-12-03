"""Decode the rounded-knuckle control and pose only its existing thumb chain."""
import json

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import masks, sha, trs
from hand_cycle import blend, multiply
from hand_cycle_validate import prepare_deformation
from hand_mcp_web import run_folder
from hand_pad_seating import repaired_state, source_clip
from hand_palm_closure import PalmDiagnostics


SOURCE_RUN = 'deform-knuckle-redistribution-02'
SOURCE_MANIFEST = '2ca535c5ee1177ab846272677ca84b6e221b2481f1fb994f6aa6c03a9e48267c'
OPPOSITION_FOLDER = run_folder('deform-opposition-close-cycle-02')
OPPOSITION_MANIFEST_SHA = '69433ea8055f70cade4d9b4c69f2e8647f9af62d65e600395b16427f785250cd'
OPPOSITION_GLB_SHA = '2942b3d395bce596edfc784894841725c5ce7301017f3d43619122631537ce31'
OPPOSITION_DENSE_SHA = '64360fea793c19d34180eb7ca00184b017eaf5714b5c4af1d17119b6592b4b79'
THUMB = ('finger1-1.L', 'finger1-2.L', 'finger1-3.L')
REVIEW_TIMES = (0., 1.318872329579295, 1.6, 1.881127670420705, 3.)


def unit(vector):
    length = np.linalg.norm(vector)
    if not np.isfinite(length) or length < 1e-10:
        raise ValueError('Degenerate thumb reference direction')
    return vector / length


def source():
    folder = run_folder(SOURCE_RUN)
    manifest = folder/'manifest.json'
    if sha(manifest) != SOURCE_MANIFEST:
        raise ValueError('Unexpected rounded-knuckle source manifest')
    rows = {row['id']: row for row in json.loads(manifest.read_bytes())['cases']}
    reviewed = json.loads((folder/'lab-validation.json').read_bytes())
    if reviewed['manifest_sha256'] != SOURCE_MANIFEST:
        raise ValueError('Stale rounded-knuckle validation')
    status = {row['id']: row for row in reviewed['cases']}
    for name in ('cycle-native', 'pip-native', 'pipdip-native'):
        if not status[name]['technical_pass'] or status[name]['sha256'] != rows[name]['sha256']:
            raise ValueError(f'Expected passing source case: {name}')
    return folder, rows, source_clip(folder, rows['cycle-native'])


def opposition_checkpoint():
    folder = OPPOSITION_FOLDER
    paths = {folder/'manifest.json': OPPOSITION_MANIFEST_SHA, folder/'cycle-native.glb': OPPOSITION_GLB_SHA,
             folder/'opposition-dense.json': OPPOSITION_DENSE_SHA}
    if any(sha(path) != digest for path, digest in paths.items()):
        raise ValueError('The MPFB checkpoint must match the reviewed identities')
    manifest = json.loads((folder/'manifest.json').read_bytes())
    rows = {row['id']: row for row in manifest['cases']}
    dense = json.loads((folder/'opposition-dense.json').read_bytes())
    if (rows['cycle-native']['sha256'] != OPPOSITION_GLB_SHA or dense['candidate_sha256'] != OPPOSITION_GLB_SHA
            or dense['manifest_sha256'] != OPPOSITION_MANIFEST_SHA or not dense['passed'] or dense['samples'] != 5761):
        raise ValueError('The MPFB checkpoint requires its passing dense comparison result')
    return rows, dense


def thumb_amount(time):
    """Keep early finger curl clear, then bring the thumb across on closure."""
    u = np.clip((blend(time) - .22) / .78, 0., 1.)
    return float(np.clip(u**3 * (10. + u * (-15. + 6. * u)), 0., 1.))


def world_array(clip, time):
    world = clip.world(time)
    return np.asarray([world[node] for node in range(len(clip.nodes))])


class ThumbRig:
    def __init__(self, clip, row):
        self.clip = clip
        self.nodes = [clip.clip.by_name[name] for name in THUMB]
        wrist = clip.clip.by_name['wrist.L']
        if [clip.clip.parent[node] for node in self.nodes] != [wrist, *self.nodes[:2]]:
            raise ValueError('Unexpected thumb hierarchy')
        if any(set(clip.g['nodes'][node].get('children', [])) != set(self.nodes[i+1:i+2]) for i, node in enumerate(self.nodes)):
            raise ValueError('Unexpected descendants of the thumb chain')
        self.skin_joints = [clip.data['names'].index(name) for name in THUMB]
        self.wrist = wrist
        self.axis_frame = np.array([row['handFrame'][axis] for axis in ('across', 'longitudinal', 'normal')])
        self.data = clip.data
        self.attrs = clip.data['attributes']
        self.rest = self.attrs['POSITION']
        self.tri = clip.data['tri']
        self.regions = masks(clip.data, 'L')
        self.diagnostic = PalmDiagnostics(repaired_state()[0])
        np.testing.assert_array_equal(self.diagnostic.rest, self.rest)
        np.testing.assert_array_equal(self.diagnostic.tri, self.tri)
        self.weld = self.diagnostic.weld
        joint_ids = self.attrs['JOINTS_0']
        weights = self.attrs['WEIGHTS_0']
        self.mass = np.array([np.sum(weights * (joint_ids == j), axis=1) for j in self.skin_joints]).T
        self.affected = self.mass.sum(axis=1) > 0.
        self.ids = np.flatnonzero(self.affected)
        self.web = self.regions['thumb_web']
        self.outside = ~self.regions['hand']
        self.web_prepared = prepare_deformation(self.rest, self.tri, self.web)
        self.edge_prepared = self.diagnostic.prepared
        self.faces = self.diagnostic.faces
        self.bind = self.data['ibm'][self.skin_joints]
        self.local = [clip.clip.local(node, 0.) for node in self.nodes]
        world = world_array(clip.clip, 0.)
        self.origin = world[wrist, :3, 3]
        self.world = world[self.nodes]
        self.neutral = clip.posed(0.)
        self.axes, self.pad, self.tip, self.pad_normal = self.describe_thumb()

    def describe_thumb(self):
        positions = self.world[:, :3, 3]
        lengths = np.diff(positions, axis=0)
        root_span, proximal_span = [unit(v) for v in lengths]
        owned_ids = np.flatnonzero(self.mass[:, 2] > .95)
        _, keep = np.unique(self.weld[owned_ids], return_index=True)
        owned_ids = owned_ids[keep]
        distal_span = unit(np.mean(self.neutral[owned_ids], axis=0) - positions[2])
        # The exposed inner thumb surface is a proxy for the pad, in the
        # radial/volar pocket opposite the nail on the open control.
        volar, inward = self.axis_frame[2], -self.axis_frame[0]
        pad_hint = unit(.70*volar + inward)
        pad_hint = unit(pad_hint - distal_span * np.dot(pad_hint, distal_span))
        normals, _ = self.diagnostic.normals(self.neutral)
        along = (self.neutral[owned_ids] - positions[2]) @ distal_span
        tip = owned_ids[along >= np.quantile(along, .90)]
        pad = owned_ids[(along >= np.quantile(along, .30)) & (along <= np.quantile(along, .85)) & (normals[owned_ids] @ pad_hint > .60)]
        if len(pad) < 10 or len(tip) < 10:
            raise ValueError('Missing distal thumb surface samples')
        pad_normal = unit(normals[pad].mean(axis=0))

        lift = unit(np.cross(root_span, volar))
        sweep = unit(np.cross(root_span, lift))
        if np.dot(np.cross(sweep, root_span), inward) < 0.:
            sweep = -sweep
        proximal_hinge = unit(np.cross(proximal_span, pad_normal))
        distal_hinge = unit(np.cross(distal_span, pad_normal))
        axes = (self.world[0, :3, :3].T @ np.column_stack((sweep, lift, root_span)),
                self.world[1, :3, :3].T @ proximal_hinge,
                self.world[2, :3, :3].T @ distal_hinge)
        return axes, pad, tip, pad_normal

    def rotations(self, degrees, amount):
        """Return local xyzw channels with fixed translations and segment lengths."""
        degrees = np.asarray(degrees, dtype=float)
        if degrees.shape != (5,) or not np.isfinite(degrees).all() or not 0. <= amount <= 1.:
            raise ValueError('Expected five finite thumb angles and a unit closure amount')
        if amount == 0.:
            return [np.asarray(rotation) for _, rotation, _ in self.local]
        angles = amount * np.deg2rad(degrees)
        root, mcp, ip = self.axes
        vectors = [root @ angles[:3], mcp * angles[3], ip * angles[4]]
        increments = Rotation.from_rotvec(vectors).as_quat()
        return [unit(multiply(base, increment)) for (_, base, _), increment in zip(self.local, increments)]

    def frame(self, time):
        return ThumbFrame(self, time)

    def in_hand_frame(self, xyz):
        return (np.asarray(xyz) - self.origin) @ self.axis_frame.T * 1000.


class ThumbFrame:
    """Evaluate sampled thumb skin deltas without recomputing the unaffected body."""
    def __init__(self, rig, time):
        self.rig = rig
        self.before = rig.clip.posed(time)
        self.world = world_array(rig.clip.clip, time)
        weights = [np.interp(time, rig.clip.times, track) for track in rig.clip.values.T]
        xyz = rig.rest[rig.ids].astype(float)
        for strength, delta in zip(weights, rig.clip.targets):
            if strength:
                xyz += strength * delta[rig.ids]
        self.homogeneous = np.c_[xyz, np.ones(len(xyz))]
        self.initial = self.skin(self.world[rig.nodes])

    def skin(self, thumb_transforms):
        rig = self.rig
        matrices = (thumb_transforms @ rig.bind)[:, :3]
        return np.einsum('vg,gij,vj->vi', rig.mass[rig.ids], matrices, self.homogeneous, optimize=True)

    def matrices(self, degrees, amount):
        rig = self.rig
        parent = self.world[rig.wrist]
        world = []
        for (translation, _, scale), rotation in zip(rig.local, rig.rotations(degrees, amount)):
            parent = parent @ trs(translation, rotation, scale)
            world.append(parent)
        return np.array(world)

    def posed(self, degrees, amount):
        result = self.before.copy()
        if amount:
            result[self.rig.ids] += self.skin(self.matrices(degrees, amount)) - self.initial
        return result
